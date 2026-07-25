import yaml
import pandas as pd
import numpy as np


def load_screener_config(path: str = "config/screener_config.yaml") -> dict:
    """Load screener configuration from YAML file."""
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)["presets"]


def compute_composite_score(df: pd.DataFrame) -> pd.DataFrame:
    """
    Compute composite quality score and rank within sector.
    35% Profitability (ROE 15% + ROCE 10% + NPM 10%)
    30% Cash Quality (FCF CAGR 15% + CFO/PAT ratio 10% + FCF positive flag 5%)
    20% Growth (Revenue CAGR 10% + PAT CAGR 10%)
    15% Leverage (D/E score 10% + ICR score 5%)
    """
    df = df.copy()

    def winsorize_and_scale(series, invert=False):
        # P10/P90 winsorization
        p10 = series.quantile(0.10)
        p90 = series.quantile(0.90)
        clipped = series.clip(lower=p10, upper=p90)

        # Scale to 0-100
        min_val = clipped.min()
        max_val = clipped.max()

        if max_val == min_val:
            return pd.Series(50.0, index=series.index)

        scaled = (clipped - min_val) / (max_val - min_val) * 100

        if invert:
            scaled = 100 - scaled

        return scaled

    # Ensure required columns exist
    cols_to_fill = [
        "return_on_equity_pct",
        "roce_pct",
        "net_profit_margin_pct",
        "fcf_conversion_rate_pct",
        "cfo_pat_ratio",
        "free_cash_flow_cr",
        "revenue_cagr_5yr",
        "pat_cagr_5yr",
        "debt_to_equity",
        "interest_coverage",
    ]
    for c in cols_to_fill:
        if c not in df.columns:
            df[c] = np.nan

    # 35% Profitability
    roe_score = winsorize_and_scale(df["return_on_equity_pct"].fillna(0))
    roce_score = winsorize_and_scale(df["roce_pct"].fillna(0))
    npm_score = winsorize_and_scale(df["net_profit_margin_pct"].fillna(0))
    profitability = (roe_score * 0.15) + (roce_score * 0.10) + (npm_score * 0.10)
    profitability = profitability / 0.35  # scale to 100 internally for this component

    # 30% Cash Quality
    # Note: Using fcf_conversion_rate_pct as proxy for FCF CAGR if not explicitly available,
    # assuming they meant conversion rate or we can use it.
    fcf_cagr_score = winsorize_and_scale(df["fcf_conversion_rate_pct"].fillna(0))
    cfo_pat_score = winsorize_and_scale(df["cfo_pat_ratio"].fillna(0))
    fcf_pos_score = (df["free_cash_flow_cr"].fillna(0) > 0).astype(float) * 100
    cash_quality = (
        (fcf_cagr_score * 0.15) + (cfo_pat_score * 0.10) + (fcf_pos_score * 0.05)
    )
    cash_quality = cash_quality / 0.30

    # 20% Growth
    rev_cagr_score = winsorize_and_scale(df["revenue_cagr_5yr"].fillna(0))
    pat_cagr_score = winsorize_and_scale(df["pat_cagr_5yr"].fillna(0))
    growth = (rev_cagr_score * 0.10) + (pat_cagr_score * 0.10)
    growth = growth / 0.20

    # 15% Leverage
    de_score = winsorize_and_scale(
        df["debt_to_equity"].fillna(df["debt_to_equity"].max()), invert=True
    )

    # ICR - handle Debt Free as infinity
    icr_series = df["interest_coverage"].copy()
    icr_series = np.where(df.get("icr_label") == "Debt Free", 9999, icr_series)
    icr_series = pd.Series(icr_series, index=df.index).fillna(0)
    icr_score = winsorize_and_scale(icr_series)

    leverage = (de_score * 0.10) + (icr_score * 0.05)
    leverage = leverage / 0.15

    # Composite Score
    raw_composite = (
        (profitability * 0.35)
        + (cash_quality * 0.30)
        + (growth * 0.20)
        + (leverage * 0.15)
    )
    df["raw_composite_score"] = raw_composite

    # Sector-relative normalization
    if "broad_sector" in df.columns:
        df["composite_quality_score"] = df.groupby("broad_sector")[
            "raw_composite_score"
        ].transform(
            lambda x: (
                (x - x.min()) / (x.max() - x.min()) * 100
                if len(x.dropna()) > 1 and x.max() != x.min()
                else x
            )
        )
        # Fallback for groups with identical scores
        df["composite_quality_score"] = df["composite_quality_score"].fillna(
            df["raw_composite_score"]
        )
    else:
        df["composite_quality_score"] = raw_composite

    return df


def apply_filters(df: pd.DataFrame, filters: dict) -> pd.DataFrame:
    """Apply screeners based on config dictionary."""
    mask = pd.Series(True, index=df.index)

    # Mapping filter keys to column names
    col_map = {
        "return_on_equity_pct_min": ("return_on_equity_pct", "min"),
        "debt_to_equity_max": ("debt_to_equity", "max"),
        "free_cash_flow_cr_min": ("free_cash_flow_cr", "min"),
        "revenue_cagr_5yr_min": ("revenue_cagr_5yr", "min"),
        "pat_cagr_5yr_min": ("pat_cagr_5yr", "min"),
        "opm_min": ("operating_profit_margin_pct", "min"),
        "pe_ratio_max": ("pe_ratio", "max"),
        "pb_ratio_max": ("pb_ratio", "max"),
        "dividend_yield_pct_min": ("dividend_yield_pct", "min"),
        "icr_min": ("interest_coverage", "min"),
        "market_cap_min": ("market_cap_crore", "min"),
        "net_profit_min": ("net_profit", "min"),
        "eps_cagr_min": ("eps_cagr_5yr", "min"),
        "asset_turnover_min": ("asset_turnover", "min"),
        "sales_min": ("sales", "min"),
        "dividend_payout_ratio_pct_max": ("dividend_payout_ratio_pct", "max"),
        "revenue_cagr_3yr_min": ("revenue_cagr_3yr", "min"),
    }

    for f_key, val in filters.items():
        if f_key in col_map:
            col, op = col_map[f_key]
            if col not in df.columns:
                continue

            series = df[col]

            # Special handling for ICR
            if col == "interest_coverage":
                is_debt_free = df.get("icr_label") == "Debt Free"
                if op == "min":
                    mask &= (series >= val) | is_debt_free
            # Special handling for D/E
            elif col == "debt_to_equity" and op == "max":
                is_financial = df.get("broad_sector") == "Financials"
                mask &= (series <= val) | is_financial | series.isna()
            else:
                if op == "min":
                    mask &= series >= val
                elif op == "max":
                    mask &= series <= val
        elif f_key == "de_declining" and val:
            # Requires de_trend column computed beforehand
            if "de_declining" in df.columns:
                mask &= df["de_declining"]

    return df[mask].sort_values(by="composite_quality_score", ascending=False)
