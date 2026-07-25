import numpy as np
from fastapi import APIRouter
import sqlite3
import pandas as pd
import os

router = APIRouter()
DB_PATH = "db/nifty100.db"


def get_df(query, params=()):
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query(query, conn, params=params)
    conn.close()
    return df.replace({np.nan: None})


@router.get("/portfolio/stats")
def get_portfolio_stats():
    # Read from output/portfolio_stats.csv if it exists
    path = "output/portfolio_stats.csv"
    if os.path.exists(path):
        df = pd.read_csv(path)
        return df.replace({np.nan: None}).to_dict(orient="records")
    return []
