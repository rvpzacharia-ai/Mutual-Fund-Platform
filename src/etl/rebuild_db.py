"""
rebuild_db.py
=============
Sprint 2 helper — drops and recreates nifty100.db from schema.sql,
then runs the ETL loader to populate all source tables.

Run from project root:
    .venv\\Scripts\\python.exe src\\etl\\rebuild_db.py
"""

import sqlite3
import sys
from pathlib import Path

# Allow running from project root
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from src.etl.loader import load_all

DB_PATH = Path("db/nifty100.db")
SCHEMA_PATH = Path("db/schema.sql")

# Tables loaded from Excel (Sprint 1 source data)
LOAD_ORDER = [
    "companies",
    "sectors",
    "peer_groups",
    "analysis",
    "balancesheet",
    "cashflow",
    "profitandloss",
    "market_cap",
    "documents",
    "prosandcons",
    "stock_prices",
    # financial_ratios: Sprint 2 computes and writes these — skip raw load
]


def rebuild():
    # ── 1. Drop existing DB ─────────────────────────────────────────────────
    if DB_PATH.exists():
        DB_PATH.unlink()
        print(f"Dropped existing {DB_PATH}")

    # ── 2. Apply schema ─────────────────────────────────────────────────────
    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    conn = sqlite3.connect(str(DB_PATH))
    # executescript() would run PRAGMA foreign_keys=ON from schema.sql and
    # override any preceding PRAGMA OFF, so strip that line before applying.
    schema_no_fk = "\n".join(
        line for line in schema_sql.splitlines()
        if "PRAGMA foreign_keys" not in line
    )
    conn.executescript(schema_no_fk)
    conn.commit()
    print(f"Schema applied from {SCHEMA_PATH}")

    # ── 3. Load Excel data ──────────────────────────────────────────────────
    print("Loading Excel files...")
    tables = load_all()

    audit = []
    for table in LOAD_ORDER:
        if table not in tables:
            print(f"  SKIP (not in Excel): {table}")
            continue

        df = tables[table].copy()

        # Normalise year column if present: keep as string (raw label)
        # but strip whitespace so joins are clean
        if "year" in df.columns:
            df["year"] = df["year"].astype(str).str.strip()

        # financial_ratios has AUTOINCREMENT id — drop id col from Excel load
        if table == "financial_ratios" and "id" in df.columns:
            df = df.drop(columns=["id"])

        try:
            df.to_sql(table, conn, if_exists="append", index=False)
            print(f"  OK  {table}: {len(df)} rows")
            audit.append({"table": table, "rows": len(df), "status": "OK"})
        except Exception as exc:
            print(f"  ERR {table}: {exc}")
            audit.append({"table": table, "rows": 0, "status": str(exc)})

    conn.commit()
    # Re-enable FK constraints after bulk load
    conn.execute("PRAGMA foreign_keys = ON")
    conn.commit()
    conn.close()

    # ── 4. Summary ──────────────────────────────────────────────────────────
    print("\n-- Row counts after rebuild --")
    conn2 = sqlite3.connect(str(DB_PATH))
    cur = conn2.cursor()
    cur.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
    for (t,) in cur.fetchall():
        cur.execute(f"SELECT COUNT(*) FROM [{t}]")
        print(f"  {t}: {cur.fetchone()[0]}")
    conn2.close()

    print("\nRebuild complete.")


if __name__ == "__main__":
    rebuild()
