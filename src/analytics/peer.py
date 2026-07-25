import pandas as pd


def compute_peer_percentiles(
    df: pd.DataFrame, peer_groups: pd.DataFrame
) -> pd.DataFrame:
    """
    Compute PERCENT_RANK for 10 metrics within each peer group.
    df: DataFrame containing financial ratios for the latest year.
    peer_groups: DataFrame containing company_id, peer_group_name, is_benchmark.
    Returns a DataFrame with columns: company_id, peer_group_name, metric, value, percentile_rank, year
    """
    metrics = {
        "return_on_equity_pct": "ROE",
        "roce_pct": "ROCE",
        "net_profit_margin_pct": "Net Profit Margin",
        "debt_to_equity": "D/E",
        "free_cash_flow_cr": "FCF",
        "pat_cagr_5yr": "PAT CAGR 5yr",
        "revenue_cagr_5yr": "Revenue CAGR 5yr",
        "eps_cagr_5yr": "EPS CAGR 5yr",
        "interest_coverage": "Interest Coverage",
        "asset_turnover": "Asset Turnover",
    }

    # Merge df with peer_groups
    if "peer_group_name" not in df.columns:
        merged = df.merge(
            peer_groups[["company_id", "peer_group_name"]], on="company_id", how="left"
        )
    else:
        merged = df.copy()

    records = []

    # Identify companies without peer group
    no_peer = merged[merged["peer_group_name"].isna()]["company_id"].tolist()
    if no_peer:
        # Just logging for context, no error raised
        print(f"No peer group assigned for {len(no_peer)} companies.")

    # Drop companies without peer group for calculation
    calc_df = merged.dropna(subset=["peer_group_name"]).copy()

    for peer_group, group_df in calc_df.groupby("peer_group_name"):
        for col, metric_name in metrics.items():
            if col not in group_df.columns:
                continue

            # Drop NaN values for accurate ranking
            valid_df = group_df.dropna(subset=[col]).copy()
            if valid_df.empty:
                continue

            # Using standard PERCENT_RANK formula: (rank - 1) / (N - 1)
            # If N=1, rank is 1.0 (or 0, let's say 1.0 as convention for single company)
            N = len(valid_df)
            if N > 1:
                ranks = valid_df[col].rank(method="min")
                pct_rank = (ranks - 1) / (N - 1)
            else:
                pct_rank = pd.Series(1.0, index=valid_df.index)

            if col == "debt_to_equity":
                # Invert percentile for D/E
                pct_rank = 1.0 - pct_rank

            for idx, row in valid_df.iterrows():
                records.append(
                    {
                        "company_id": row["company_id"],
                        "peer_group_name": peer_group,
                        "metric": metric_name,
                        "value": row[col],
                        "percentile_rank": pct_rank.loc[idx],
                        "year": row["year"] if "year" in row else "TTM",
                    }
                )

    return pd.DataFrame(records)
