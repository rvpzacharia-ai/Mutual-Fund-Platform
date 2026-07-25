import numpy as np
from fastapi import APIRouter, HTTPException
import sqlite3
import pandas as pd

router = APIRouter()
DB_PATH = "db/nifty100.db"


def get_df(query, params=()):
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query(query, conn, params=params)
    conn.close()
    return df.replace({np.nan: None})


@router.get("/peers/{group_name}")
def get_peers(group_name: str):
    query = """
    SELECT *
    FROM peer_percentiles
    WHERE peer_group = ?
    """
    df = get_df(query, (group_name,))
    if df.empty:
        raise HTTPException(status_code=404, detail="Peer group not found")
    return df.to_dict(orient="records")


@router.get("/companies/{ticker}/peers/compare")
def get_peer_compare(ticker: str):
    # Dummy implementation for radar chart
    # Typically this would join the company's stats with peer group averages
    return {"company_id": ticker, "radar_data": {}}
