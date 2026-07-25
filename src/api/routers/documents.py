import numpy as np
from fastapi import APIRouter
import sqlite3
import pandas as pd

router = APIRouter()
DB_PATH = "db/nifty100.db"


def get_df(query, params=()):
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query(query, conn, params=params)
    conn.close()
    return df.replace({np.nan: None})


@router.get("/companies/{ticker}/documents")
def get_documents(ticker: str):
    query = """
    SELECT *
    FROM documents
    WHERE company_id = ?
    """
    df = get_df(query, (ticker,))
    return df.to_dict(orient="records")
