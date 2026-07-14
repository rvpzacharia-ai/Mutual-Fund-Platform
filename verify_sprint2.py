"""Sprint 2 exit criteria verification script."""
import os
import sqlite3

conn = sqlite3.connect("db/nifty100.db")
cur = conn.cursor()

print("=== SPRINT 2 EXIT CRITERIA VERIFICATION ===\n")

# 1. Row count
cur.execute("SELECT COUNT(*) FROM financial_ratios")
total = cur.fetchone()[0]
status = "PASS" if total >= 1100 else "FAIL"
print(f"[1] financial_ratios rows: {total}  [{status}] (need >= 1100)\n")

# 2. Column non-null checks
cols = [
    "net_profit_margin_pct", "operating_profit_margin_pct", "return_on_equity_pct",
    "debt_to_equity", "interest_coverage", "asset_turnover", "free_cash_flow_cr",
    "capex_cr", "earnings_per_share", "book_value_per_share", "dividend_payout_ratio_pct",
    "total_debt_cr", "cash_from_operations_cr", "revenue_cagr_5yr", "pat_cagr_5yr",
    "eps_cagr_5yr", "composite_quality_score",
]
print("[2] KPI column non-null counts:")
all_ok = True
for c in cols:
    try:
        cur.execute(f"SELECT COUNT(*) FROM financial_ratios WHERE [{c}] IS NOT NULL")
        cnt = cur.fetchone()[0]
        ok = cnt > 0
        all_ok = all_ok and ok
        s = "OK" if ok else "FAIL"
        print(f"    {c:<40}: {cnt:>5} [{s}]")
    except Exception as e:
        print(f"    {c}: ERROR - {e}")
        all_ok = False
s = "PASS" if all_ok else "FAIL"
print(f"    All columns populated [{s}]\n")

# 3. Spot check
print("[3] Spot-check (latest year ROE + Rev5yr CAGR):")
for cid in ["TCS", "HDFCBANK", "INFY"]:
    cur.execute(
        "SELECT year, return_on_equity_pct, revenue_cagr_5yr "
        "FROM financial_ratios WHERE company_id=? ORDER BY year DESC LIMIT 1", (cid,)
    )
    row = cur.fetchone()
    if row:
        roe = row[1] or 0
        cagr = row[2]
        print(f"    {cid}: year={row[0]}, ROE={roe:.4f}%, Rev5CAGR={cagr}")
    else:
        print(f"    {cid}: NO DATA")

# 4. Output files
log_ok = os.path.exists("output/ratio_edge_cases.log")
csv_ok = os.path.exists("output/capital_allocation.csv")
scr_ok = os.path.exists("output/screener_preview.csv")
print()
s1 = "PASS" if log_ok else "FAIL"
s2 = "PASS" if csv_ok else "FAIL"
s3 = "PASS" if scr_ok else "FAIL"
print(f"[4] ratio_edge_cases.log exists    [{s1}]")
print(f"[5] capital_allocation.csv exists  [{s2}]")
print(f"[6] screener_preview.csv exists    [{s3}]")

conn.close()
