import sqlite3
from pathlib import Path
import pandas as pd

from src.etl.loader import load_all

DB_PATH = "db/nifty100.db"

LOAD_ORDER = [
    "companies",
    "sectors",
    "peer_groups",
    "analysis",
    "balancesheet",
    "cashflow",
    "profitandloss",
    "financial_ratios",
    "market_cap",
    "documents",
    "prosandcons",
    "stock_prices"
]


def load_database():

    tables = load_all()

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")

    audit = []

    for table in LOAD_ORDER:

        if table not in tables:
            continue

        df = tables[table]

        print(f"Loading {table}...")

        try:

            df.to_sql(
                table,
                conn,
                if_exists="append",
                index=False
            )

            audit.append(
                {
                    "table": table,
                    "rows_loaded": len(df),
                    "status": "SUCCESS"
                }
            )

        except Exception as e:

            print(e)

            audit.append(
                {
                    "table": table,
                    "rows_loaded": 0,
                    "status": str(e)
                }
            )

    conn.commit()
    conn.close()

    Path("output").mkdir(exist_ok=True)

    pd.DataFrame(audit).to_csv(
        "output/load_audit.csv",
        index=False
    )

    print("Database loading completed.")


if __name__ == "__main__":
    load_database()