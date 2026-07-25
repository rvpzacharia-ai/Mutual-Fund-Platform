"""
src/analytics/screener.py
==========================
Sprint 2 — Day 14
Quick screener: ROE > 15% AND D/E < 1
Outputs output/screener_preview.csv with matching companies.

Run from project root:
    .venv\\Scripts\\python.exe src\\analytics\\screener.py
"""

import csv
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

DB_PATH = "db/nifty100.db"
OUTPUT_PATH = Path("output/screener_preview.csv")


def run_screener(db_path: str = DB_PATH) -> int:
    """
    Filter companies with most recent year ROE > 15% AND D/E < 1.
    Returns the count of matching companies.
    """
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    # Get the most recent year's ratios per company using a subquery
    cur.execute("""
        SELECT
            fr.company_id,
            c.company_name,
            s.broad_sector,
            s.sub_sector,
            fr.year,
            fr.return_on_equity_pct,
            fr.debt_to_equity,
            fr.net_profit_margin_pct,
            fr.return_on_assets_pct,
            fr.roce_pct,
            fr.composite_quality_score
        FROM financial_ratios fr
        JOIN companies c ON c.id = fr.company_id
        LEFT JOIN sectors s ON s.company_id = fr.company_id
        INNER JOIN (
            SELECT company_id, MAX(year) AS max_year
            FROM financial_ratios
            WHERE year != 'TTM'
            GROUP BY company_id
        ) latest ON latest.company_id = fr.company_id AND latest.max_year = fr.year
        WHERE fr.return_on_equity_pct IS NOT NULL
          AND fr.debt_to_equity IS NOT NULL
          AND fr.return_on_equity_pct > 15
          AND fr.debt_to_equity < 1
        ORDER BY fr.return_on_equity_pct DESC
    """)

    rows = cur.fetchall()
    conn.close()

    # Results are already deduplicated by the INNER JOIN subquery
    results = [dict(row) for row in rows]

    count = len(results)
    print("\nScreener: ROE > 15% AND D/E < 1")
    print(f"Matching companies: {count}")
    print(
        f"Exit criteria: 15-50 companies -> {'PASS' if 15 <= count <= 50 else 'REVIEW'}"
    )
    print()

    print(f"{'Company':<20} {'Sector':<25} {'ROE%':>8} {'D/E':>7} {'NPM%':>8}")
    print("-" * 72)
    for r in results:
        print(
            f"{r['company_id']:<20} "
            f"{(r['broad_sector'] or ''):<25} "
            f"{(r['return_on_equity_pct'] or 0):8.2f} "
            f"{(r['debt_to_equity'] or 0):7.2f} "
            f"{(r['net_profit_margin_pct'] or 0):8.2f}"
        )

    # Write CSV
    Path("output").mkdir(exist_ok=True)
    if results:
        fieldnames = list(results[0].keys())
        with open(OUTPUT_PATH, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(results)
        print(f"\nWritten to {OUTPUT_PATH}")

    return count


if __name__ == "__main__":
    run_screener()
