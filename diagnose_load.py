"""Diagnostic: run load and capture the real error."""
import sqlite3
from pathlib import Path
import pandas as pd
from src.etl.loader import load_all

DB_PATH = "db/nifty100.db"
LOAD_ORDER = [
    "companies", "sectors", "peer_groups", "analysis",
    "balancesheet", "cashflow", "profitandloss", "financial_ratios",
    "market_cap", "documents", "prosandcons", "stock_prices",
]

tables = load_all()
conn = sqlite3.connect(DB_PATH)
conn.execute("PRAGMA foreign_keys = ON")

for table in LOAD_ORDER:
    if table not in tables:
        print(f"MISSING from excel: {table}")
        continue
    df = tables[table]
    print(f"\n--- {table} ---")
    print(f"  Shape: {df.shape}  Cols: {list(df.columns)}")
    try:
        df.to_sql(table, conn, if_exists="append", index=False)
        print(f"  OK: {len(df)} rows loaded")
    except Exception as e:
        print(f"  ERROR: {e}")
        # Show first row
        print(f"  First row: {df.iloc[0].to_dict() if len(df) > 0 else 'empty'}")

conn.close()
