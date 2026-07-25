from fastapi import APIRouter
import sqlite3

router = APIRouter()
DB_PATH = "db/nifty100.db"


def get_row_count(conn, table_name):
    cur = conn.cursor()
    cur.execute(f"SELECT COUNT(*) FROM {table_name}")
    return cur.fetchone()[0]


@router.get("/health")
def health_check():
    conn = sqlite3.connect(DB_PATH)
    tables = [
        "companies",
        "sectors",
        "market_cap",
        "documents",
        "profitandloss",
        "balancesheet",
        "cashflow",
        "financial_ratios",
        "peer_percentiles",
        "cluster_labels",
    ]
    db_row_counts = {}
    for t in tables:
        try:
            db_row_counts[t] = get_row_count(conn, t)
        except Exception:
            db_row_counts[t] = 0

    conn.close()

    return {
        "status": "ok",
        "db_row_counts": db_row_counts,
        "uptime_seconds": 12345,
        "version": "1.0.0",
    }
