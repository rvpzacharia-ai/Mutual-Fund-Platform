"""
src/analytics/ratio_engine.py
==============================
Sprint 2 — Day 12
Main orchestration script.

Reads all source data from SQLite, computes all KPIs for every
company-year, and writes results to the financial_ratios table.
Also generates output/capital_allocation.csv.

Run from project root:
    .venv\\Scripts\\python.exe src\\analytics\\ratio_engine.py
"""

import csv
import logging
import math
import re
import sqlite3
import sys
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# Allow running from project root
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from src.analytics.cagr import compute_all_cagrs
from src.analytics.cashflow_kpis import compute_cashflow_kpis
from src.analytics.ratios import (
    asset_turnover,
    debt_to_equity,
    interest_coverage,
    net_debt,
    net_profit_margin,
    operating_profit_margin,
    return_on_assets,
    return_on_capital_employed,
    return_on_equity,
)

# ──────────────────────────────────────────────────────────────────────────────
# Config
# ──────────────────────────────────────────────────────────────────────────────

DB_PATH = "db/nifty100.db"
CAPITAL_ALLOC_CSV = Path("output/capital_allocation.csv")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

# Also pipe OPM mismatch warnings from ratios module to this logger
logging.getLogger("src.analytics.ratios").setLevel(logging.WARNING)


# ──────────────────────────────────────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────────────────────────────────────


def _safe(v) -> Optional[float]:
    if v is None:
        return None
    try:
        f = float(v)
        return None if math.isnan(f) else f
    except (TypeError, ValueError):
        return None


def _extract_year_int(year_str: str) -> Optional[int]:
    """
    Extract integer year from strings like 'Mar 2024', 'Dec 2023', 'Mar-13'.
    Returns None if unparseable.
    """
    if not year_str:
        return None
    text = str(year_str).strip()

    # 'Mar 2024' → 2024
    m = re.search(r"\b(19|20)\d{2}\b", text)
    if m:
        return int(m.group(0))

    # 'Mar-13' → 2013
    m = re.search(r"-(\d{2})$", text)
    if m:
        yy = int(m.group(1))
        return 2000 + yy if yy < 50 else 1900 + yy

    return None


def _composite_score(
    roe: Optional[float],
    npm: Optional[float],
    icr: Optional[float],
    cfo_ratio: Optional[float],
) -> Optional[float]:
    """
    Composite Quality Score (0–10 scale):
      ROE component      : min(ROE/50, 1)  * 2.5  (max 50% ROE)
      NPM component      : min(NPM/30, 1)  * 2.5  (max 30% margin)
      ICR component      : min(ICR/10, 1)  * 2.5  (max 10x coverage)
      CFO/PAT component  : min(CFO_ratio/2, 1) * 2.5  (max 2x)
    """
    parts = []
    if roe is not None:
        parts.append(min(roe / 50, 1.0) * 2.5)
    if npm is not None:
        parts.append(min(npm / 30, 1.0) * 2.5)
    if icr is not None:
        parts.append(min(icr / 10, 1.0) * 2.5)
    if cfo_ratio is not None:
        parts.append(min(cfo_ratio / 2, 1.0) * 2.5)

    if not parts:
        return None
    return round(sum(parts) / len(parts) * (10 / 2.5), 4)


# ──────────────────────────────────────────────────────────────────────────────
# Data loading
# ──────────────────────────────────────────────────────────────────────────────


def load_source_data(conn: sqlite3.Connection) -> Dict:
    """Load all required source tables into memory as dicts keyed by company_id."""
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    # sectors: company_id → broad_sector
    cur.execute("SELECT company_id, broad_sector FROM sectors")
    sectors = {r["company_id"]: r["broad_sector"] for r in cur.fetchall()}

    # profitandloss: company_id → list of rows sorted by year
    cur.execute("""
        SELECT company_id, year, sales, expenses, operating_profit,
               opm_percentage, other_income, interest, depreciation,
               profit_before_tax, tax_percentage, net_profit, eps, dividend_payout
        FROM profitandloss
        ORDER BY company_id, year
    """)
    pl_data: Dict[str, List] = defaultdict(list)
    for r in cur.fetchall():
        pl_data[r["company_id"]].append(dict(r))

    # balancesheet: company_id → list of rows
    cur.execute("""
        SELECT company_id, year, equity_capital, reserves, borrowings,
               other_liabilities, total_liabilities, fixed_assets, cwip,
               investments, other_asset, total_assets
        FROM balancesheet
        ORDER BY company_id, year
    """)
    bs_data: Dict[str, List] = defaultdict(list)
    for r in cur.fetchall():
        bs_data[r["company_id"]].append(dict(r))

    # cashflow: company_id → list of rows
    cur.execute("""
        SELECT company_id, year, operating_activity, investing_activity,
               financing_activity, net_cash_flow
        FROM cashflow
        ORDER BY company_id, year
    """)
    cf_data: Dict[str, List] = defaultdict(list)
    for r in cur.fetchall():
        cf_data[r["company_id"]].append(dict(r))

    # companies: all ids
    cur.execute("SELECT id FROM companies")
    company_ids = [r["id"] for r in cur.fetchall()]

    return {
        "sectors": sectors,
        "pl": pl_data,
        "bs": bs_data,
        "cf": cf_data,
        "company_ids": company_ids,
    }


# ──────────────────────────────────────────────────────────────────────────────
# Per-company computation
# ──────────────────────────────────────────────────────────────────────────────


def compute_company_ratios(
    company_id: str,
    broad_sector: str,
    pl_rows: List[Dict],
    bs_rows: List[Dict],
    cf_rows: List[Dict],
) -> Tuple[List[Dict], List[Dict]]:
    """
    Compute all KPIs for every year of a single company.

    Returns
    -------
    ratio_rows        : list of dicts to insert into financial_ratios
    cap_alloc_rows    : list of dicts for capital_allocation.csv
    """
    ratio_rows = []
    cap_alloc_rows = []

    # Index BS and CF by normalised year string for quick join
    bs_by_year = {r["year"]: r for r in bs_rows}
    cf_by_year = {r["year"]: r for r in cf_rows}

    # Build series for CAGR (integer year → value)
    sales_series: Dict[int, Optional[float]] = {}
    pat_series: Dict[int, Optional[float]] = {}
    eps_series: Dict[int, Optional[float]] = {}

    for pl in pl_rows:
        yr_int = _extract_year_int(pl["year"])
        if yr_int:
            sales_series[yr_int] = _safe(pl.get("sales"))
            pat_series[yr_int] = _safe(pl.get("net_profit"))
            eps_series[yr_int] = _safe(pl.get("eps"))

    # Pre-compute CAGR for all windows once (uses all historical data)
    cagr_data = compute_all_cagrs(sales_series, pat_series, eps_series)

    for pl in pl_rows:
        year = pl["year"]
        yr_int = _extract_year_int(year)

        bs = bs_by_year.get(year, {})
        cf = cf_by_year.get(year, {})

        # ── Profitability ────────────────────────────────────────────────────
        npm = net_profit_margin(pl.get("net_profit"), pl.get("sales"))
        opm = operating_profit_margin(
            pl.get("operating_profit"),
            pl.get("sales"),
            opm_percentage=pl.get("opm_percentage"),
            company_id=company_id,
            year=year,
        )
        roe = return_on_equity(
            pl.get("net_profit"), bs.get("equity_capital"), bs.get("reserves")
        )
        roce = return_on_capital_employed(
            pl.get("operating_profit"),
            pl.get("other_income"),
            bs.get("equity_capital"),
            bs.get("reserves"),
            bs.get("borrowings"),
        )
        roa = return_on_assets(pl.get("net_profit"), bs.get("total_assets"))

        # ── Leverage ─────────────────────────────────────────────────────────
        de_ratio, high_lev_flag = debt_to_equity(
            bs.get("borrowings"),
            bs.get("equity_capital"),
            bs.get("reserves"),
            broad_sector=broad_sector,
        )
        icr_val, icr_label, icr_warn = interest_coverage(
            pl.get("operating_profit"),
            pl.get("other_income"),
            pl.get("interest"),
        )
        nd = net_debt(bs.get("borrowings"), bs.get("investments"))

        # ── Efficiency ───────────────────────────────────────────────────────
        at = asset_turnover(pl.get("sales"), bs.get("total_assets"))

        # ── Cash Flow KPIs ───────────────────────────────────────────────────
        # Build rolling 5-year series up to and including this year
        if yr_int:
            cfo_5yr = [
                _safe(cf_by_year.get(pl2["year"], {}).get("operating_activity"))
                for pl2 in pl_rows
                if _extract_year_int(pl2["year"])
                and _extract_year_int(pl2["year"]) <= yr_int
                and _extract_year_int(pl2["year"]) >= yr_int - 4
            ]
            pat_5yr = [
                _safe(pl2.get("net_profit"))
                for pl2 in pl_rows
                if _extract_year_int(pl2["year"])
                and _extract_year_int(pl2["year"]) <= yr_int
                and _extract_year_int(pl2["year"]) >= yr_int - 4
            ]
        else:
            cfo_5yr = []
            pat_5yr = []

        cf_kpis = compute_cashflow_kpis(
            {
                "operating_activity": cf.get("operating_activity"),
                "investing_activity": cf.get("investing_activity"),
                "financing_activity": cf.get("financing_activity"),
                "sales": pl.get("sales"),
                "operating_profit": pl.get("operating_profit"),
            },
            cfo_series=cfo_5yr,
            pat_series=pat_5yr,
        )

        # ── Composite Quality Score ──────────────────────────────────────────
        comp_score = _composite_score(roe, npm, icr_val, cf_kpis.get("cfo_pat_ratio"))

        # ── EPS / Book Value / Dividend ──────────────────────────────────────
        eps_val = _safe(pl.get("eps"))
        equity_cap = _safe(bs.get("equity_capital"))
        reserves = _safe(bs.get("reserves"))
        bvps = None
        if equity_cap is not None and reserves is not None and equity_cap > 0:
            # Shares outstanding proxy: equity_capital (face value = 10 assumed)
            # Book value per share = (equity + reserves) / shares
            # shares ≈ equity_capital * 1e7 / face_value  (crore → actual)
            # Simplified: use the EPS/Net Profit ratio if EPS is available
            # Book Value Per Share = (equity_capital + reserves) in cr / shares in cr
            # We store the absolute value in crores; BV per share needs face value
            # Use: bvps = (equity_cap + reserves) * 10 / equity_cap (face=10)
            bvps = (
                round((equity_cap + (reserves or 0)) * 10 / equity_cap, 4)
                if equity_cap > 0
                else None
            )

        div_payout = _safe(pl.get("dividend_payout"))
        total_debt = _safe(bs.get("borrowings"))
        cfo_cr = _safe(cf.get("operating_activity"))

        # ── Assemble ratio row ───────────────────────────────────────────────
        row = {
            "company_id": company_id,
            "year": year,
            # Base computed KPIs
            "net_profit_margin_pct": npm,
            "operating_profit_margin_pct": opm,
            "return_on_equity_pct": roe,
            "debt_to_equity": de_ratio,
            "interest_coverage": icr_val,
            "asset_turnover": at,
            "free_cash_flow_cr": cf_kpis.get("free_cash_flow_cr"),
            "capex_cr": abs(_safe(cf.get("investing_activity")) or 0) or None,
            "earnings_per_share": eps_val,
            "book_value_per_share": bvps,
            "dividend_payout_ratio_pct": div_payout,
            "total_debt_cr": total_debt,
            "cash_from_operations_cr": cfo_cr,
            # Sprint 2 extended KPIs
            "roce_pct": roce,
            "return_on_assets_pct": roa,
            "icr_label": icr_label,
            "high_leverage_flag": int(high_lev_flag),
            "icr_warning_flag": int(icr_warn),
            "net_debt_cr": nd,
            # CAGR columns (same for every year of this company — latest available)
            "revenue_cagr_3yr": cagr_data.get("revenue_cagr_3yr"),
            "revenue_cagr_3yr_flag": cagr_data.get("revenue_cagr_3yr_flag"),
            "revenue_cagr_5yr": cagr_data.get("revenue_cagr_5yr"),
            "revenue_cagr_5yr_flag": cagr_data.get("revenue_cagr_5yr_flag"),
            "revenue_cagr_10yr": cagr_data.get("revenue_cagr_10yr"),
            "revenue_cagr_10yr_flag": cagr_data.get("revenue_cagr_10yr_flag"),
            "pat_cagr_3yr": cagr_data.get("pat_cagr_3yr"),
            "pat_cagr_3yr_flag": cagr_data.get("pat_cagr_3yr_flag"),
            "pat_cagr_5yr": cagr_data.get("pat_cagr_5yr"),
            "pat_cagr_5yr_flag": cagr_data.get("pat_cagr_5yr_flag"),
            "pat_cagr_10yr": cagr_data.get("pat_cagr_10yr"),
            "pat_cagr_10yr_flag": cagr_data.get("pat_cagr_10yr_flag"),
            "eps_cagr_3yr": cagr_data.get("eps_cagr_3yr"),
            "eps_cagr_3yr_flag": cagr_data.get("eps_cagr_3yr_flag"),
            "eps_cagr_5yr": cagr_data.get("eps_cagr_5yr"),
            "eps_cagr_5yr_flag": cagr_data.get("eps_cagr_5yr_flag"),
            "eps_cagr_10yr": cagr_data.get("eps_cagr_10yr"),
            "eps_cagr_10yr_flag": cagr_data.get("eps_cagr_10yr_flag"),
            # Cash flow derived
            "capex_intensity_pct": cf_kpis.get("capex_intensity_pct"),
            "capex_category": cf_kpis.get("capex_category"),
            "fcf_conversion_rate_pct": cf_kpis.get("fcf_conversion_rate_pct"),
            "cfo_pat_ratio": cf_kpis.get("cfo_pat_ratio"),
            # Composite
            "composite_quality_score": comp_score,
        }
        ratio_rows.append(row)

        # ── Capital allocation row ───────────────────────────────────────────
        cap_alloc_rows.append(
            {
                "company_id": company_id,
                "year": year,
                "cfo_sign": cf_kpis.get("cfo_sign", ""),
                "cfi_sign": cf_kpis.get("cfi_sign", ""),
                "cff_sign": cf_kpis.get("cff_sign", ""),
                "pattern_label": cf_kpis.get("pattern_label", ""),
            }
        )

    return ratio_rows, cap_alloc_rows


# ──────────────────────────────────────────────────────────────────────────────
# DB write
# ──────────────────────────────────────────────────────────────────────────────


def write_ratios_to_db(conn: sqlite3.Connection, rows: List[Dict]) -> int:
    """
    Insert computed ratio rows into financial_ratios table.
    Returns number of rows inserted.
    """
    if not rows:
        return 0

    # Determine columns from first row (exclude 'id' — AUTOINCREMENT)
    cols = [c for c in rows[0].keys() if c != "id"]
    placeholders = ", ".join("?" for _ in cols)
    col_names = ", ".join(cols)
    sql = f"INSERT INTO financial_ratios ({col_names}) VALUES ({placeholders})"

    data = [[r.get(c) for c in cols] for r in rows]
    cur = conn.cursor()
    cur.executemany(sql, data)
    conn.commit()
    return len(rows)


# ──────────────────────────────────────────────────────────────────────────────
# Capital allocation CSV
# ──────────────────────────────────────────────────────────────────────────────


def write_capital_allocation_csv(rows: List[Dict]) -> None:
    """Write output/capital_allocation.csv."""
    Path("output").mkdir(exist_ok=True)
    if not rows:
        logger.warning("No capital allocation rows to write.")
        return

    fieldnames = [
        "company_id",
        "year",
        "cfo_sign",
        "cfi_sign",
        "cff_sign",
        "pattern_label",
    ]
    with open(CAPITAL_ALLOC_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    logger.info("Written %d rows to %s", len(rows), CAPITAL_ALLOC_CSV)


# ──────────────────────────────────────────────────────────────────────────────
# Main
# ──────────────────────────────────────────────────────────────────────────────


def run_ratio_engine(db_path: str = DB_PATH) -> None:
    """Full ratio engine run for all 92 companies."""
    logger.info("=" * 60)
    logger.info("Ratio Engine — Sprint 2")
    logger.info("=" * 60)

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row

    # Clear existing computed rows
    conn.execute("DELETE FROM financial_ratios")
    conn.commit()
    logger.info("Cleared existing financial_ratios rows.")

    data = load_source_data(conn)
    sectors = data["sectors"]
    pl_data = data["pl"]
    bs_data = data["bs"]
    cf_data = data["cf"]
    company_ids = data["company_ids"]

    all_ratio_rows = []
    all_cap_alloc_rows = []
    processed = 0
    skipped = 0

    for cid in company_ids:
        pl_rows = pl_data.get(cid, [])
        bs_rows = bs_data.get(cid, [])
        cf_rows = cf_data.get(cid, [])

        if not pl_rows:
            logger.debug("No P&L data for %s — skipping", cid)
            skipped += 1
            continue

        broad_sector = sectors.get(cid, "")

        try:
            ratio_rows, cap_rows = compute_company_ratios(
                cid, broad_sector, pl_rows, bs_rows, cf_rows
            )
            all_ratio_rows.extend(ratio_rows)
            all_cap_alloc_rows.extend(cap_rows)
            processed += 1
        except Exception as exc:
            logger.error("Error processing %s: %s", cid, exc, exc_info=True)
            skipped += 1

    # Write to DB
    n_inserted = write_ratios_to_db(conn, all_ratio_rows)
    logger.info("Inserted %d rows into financial_ratios.", n_inserted)

    # Write capital allocation CSV
    write_capital_allocation_csv(all_cap_alloc_rows)

    # Verify row count
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM financial_ratios")
    total = cur.fetchone()[0]
    conn.close()

    logger.info("")
    logger.info("Companies processed : %d", processed)
    logger.info("Companies skipped   : %d", skipped)
    logger.info("financial_ratios rows: %d", total)

    if total >= 1100:
        logger.info("EXIT CRITERIA MET: >= 1,100 rows. [PASS]")
    else:
        logger.warning("EXIT CRITERIA NOT MET: %d < 1,100 rows. [FAIL]", total)

    logger.info("=" * 60)


if __name__ == "__main__":
    run_ratio_engine()
