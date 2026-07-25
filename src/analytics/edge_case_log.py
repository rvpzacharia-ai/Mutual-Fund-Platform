"""
src/analytics/edge_case_log.py
================================
Sprint 2 — Day 13
Cross-checks computed ratios against source values in companies.xlsx
and logs anomalies to output/ratio_edge_cases.log.

Anomaly categories
------------------
  data_source_issue    — source data appears erroneous (e.g. TCS ROE = 0.52)
  version_difference   — likely a timing/year difference between sources
  formula_discrepancy  — computed formula differs from source methodology
"""

import logging
import math
import sqlite3
from pathlib import Path
from typing import Optional

LOG_PATH = Path("output/ratio_edge_cases.log")
ROCE_THRESHOLD = 5.0  # % — log if diff > 5 ppt
ROE_THRESHOLD = 5.0  # % — log if diff > 5 ppt


def _setup_logger() -> logging.Logger:
    """Configure and return the edge-case file logger."""
    Path("output").mkdir(exist_ok=True)
    lg = logging.getLogger("edge_case_log")
    lg.setLevel(logging.INFO)
    lg.handlers.clear()
    fh = logging.FileHandler(str(LOG_PATH), mode="w", encoding="utf-8")
    fh.setFormatter(
        logging.Formatter(
            "%(asctime)s | %(levelname)s | %(message)s", datefmt="%Y-%m-%d %H:%M:%S"
        )
    )
    lg.addHandler(fh)
    # Also log to console
    ch = logging.StreamHandler()
    ch.setFormatter(logging.Formatter("%(levelname)s | %(message)s"))
    lg.addHandler(ch)
    return lg


def _safe(v) -> Optional[float]:
    if v is None:
        return None
    try:
        f = float(v)
        return None if math.isnan(f) else f
    except (TypeError, ValueError):
        return None


def _categorise_anomaly(
    company_id: str,
    metric: str,
    computed: float,
    source: float,
    diff: float,
) -> str:
    """
    Heuristically categorise the anomaly type.
    Returns one of: data_source_issue / version_difference / formula_discrepancy
    """
    # Known anomalous source values
    known_bad = {
        ("TCS", "roe"): "data_source_issue",  # source shows 0.52 (likely %)
    }
    key = (company_id.upper(), metric.lower())
    if key in known_bad:
        return known_bad[key]

    # If source is suspiciously small (< 1) but computed is % scale, flag source
    if source is not None and abs(source) < 1 and abs(computed) > 1:
        return "data_source_issue"

    # Large diff (> 20 ppt) suggests formula or definition difference
    if diff > 20:
        return "formula_discrepancy"

    # Otherwise assume version/timing difference
    return "version_difference"


def run_edge_case_checks(db_path: str = "db/nifty100.db") -> int:
    """
    Run all cross-checks and write anomalies to ratio_edge_cases.log.
    Returns number of anomalies logged.
    """
    lg = _setup_logger()
    lg.info("=" * 72)
    lg.info("Sprint 2 — Ratio Edge Case Log")
    lg.info("=" * 72)

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    anomaly_count = 0

    # ── ROCE cross-check ─────────────────────────────────────────────────────
    # companies table has a single roce_percentage (latest snapshot).
    # financial_ratios has computed roce_pct per year.
    # We compare the most recent year's computed ROCE vs the source.
    lg.info("")
    lg.info("--- ROCE Cross-Check (threshold: diff > %.1f ppt) ---", ROCE_THRESHOLD)

    cur.execute("""
        SELECT
            c.id            AS company_id,
            c.company_name,
            c.roce_percentage AS source_roce,
            fr.roce_pct       AS computed_roce,
            fr.year
        FROM companies c
        JOIN financial_ratios fr ON fr.company_id = c.id
        WHERE fr.roce_pct IS NOT NULL
          AND c.roce_percentage IS NOT NULL
        ORDER BY c.id, fr.year DESC
    """)

    seen_roce = set()
    for row in cur.fetchall():
        cid = row["company_id"]
        if cid in seen_roce:
            continue  # only check most recent year (first row per company)
        seen_roce.add(cid)

        src = _safe(row["source_roce"])
        cmp = _safe(row["computed_roce"])
        if src is None or cmp is None:
            continue

        diff = abs(cmp - src)
        if diff > ROCE_THRESHOLD:
            category = _categorise_anomaly(cid, "roce", cmp, src, diff)
            anomaly_count += 1
            lg.warning(
                "ROCE | %s (%s) | year=%s | computed=%.2f%% | source=%.2f%% | "
                "diff=%.2f ppt | category=%s",
                cid,
                row["company_name"],
                row["year"],
                cmp,
                src,
                diff,
                category,
            )

    # ── ROE cross-check ──────────────────────────────────────────────────────
    lg.info("")
    lg.info("--- ROE Cross-Check (threshold: diff > %.1f ppt) ---", ROE_THRESHOLD)
    lg.info(
        "NOTE: Use ratio engine value for analytics, source value for display only."
    )

    cur.execute("""
        SELECT
            c.id            AS company_id,
            c.company_name,
            c.roe_percentage  AS source_roe,
            fr.return_on_equity_pct AS computed_roe,
            fr.year
        FROM companies c
        JOIN financial_ratios fr ON fr.company_id = c.id
        WHERE fr.return_on_equity_pct IS NOT NULL
          AND c.roe_percentage IS NOT NULL
        ORDER BY c.id, fr.year DESC
    """)

    seen_roe = set()
    for row in cur.fetchall():
        cid = row["company_id"]
        if cid in seen_roe:
            continue
        seen_roe.add(cid)

        src = _safe(row["source_roe"])
        cmp = _safe(row["computed_roe"])
        if src is None or cmp is None:
            continue

        diff = abs(cmp - src)
        if diff > ROE_THRESHOLD:
            category = _categorise_anomaly(cid, "roe", cmp, src, diff)
            anomaly_count += 1
            lg.warning(
                "ROE  | %s (%s) | year=%s | computed=%.2f%% | source=%.2f%% | "
                "diff=%.2f ppt | category=%s",
                cid,
                row["company_name"],
                row["year"],
                cmp,
                src,
                diff,
                category,
            )

    # ── Bank carve-out note ──────────────────────────────────────────────────
    lg.info("")
    lg.info("--- Financials Sector Carve-Out Notes ---")
    cur.execute("""
        SELECT c.id, c.company_name, s.sub_sector
        FROM companies c
        JOIN sectors s ON s.company_id = c.id
        WHERE s.broad_sector = 'Financials'
        ORDER BY c.id
    """)
    for row in cur.fetchall():
        lg.info(
            "BANK_CARVEOUT | %s (%s) | sub_sector=%s | "
            "high_leverage_flag SUPPRESSED (structurally normal leverage for Financials)",
            row["id"],
            row["company_name"],
            row["sub_sector"],
        )

    conn.close()

    lg.info("")
    lg.info("=" * 72)
    lg.info("Total anomalies logged: %d", anomaly_count)
    lg.info("Log written to: %s", LOG_PATH.resolve())

    return anomaly_count


if __name__ == "__main__":
    n = run_edge_case_checks()
    print(f"\nEdge case check complete. {n} anomalies logged to {LOG_PATH}")
