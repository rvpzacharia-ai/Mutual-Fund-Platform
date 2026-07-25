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


@router.get("/sectors")
def get_sectors():
    query = """
    SELECT s.broad_sector, COUNT(s.company_id) as company_count,
           AVG(r.return_on_equity_pct) as median_roe,
           NULL as median_pe,
           AVG(r.debt_to_equity) as median_de
    FROM sectors s
    LEFT JOIN financial_ratios r ON s.company_id = r.company_id AND (r.year = 'Mar 2024' OR r.year = 'Dec 2023')
    GROUP BY s.broad_sector
    """
    df = get_df(query)
    return df.to_dict(orient="records")


@router.get("/sectors/{sector}/companies")
def get_sector_companies(sector: str):
    query = """
    SELECT c.id, c.company_name, r.*
    FROM companies c
    JOIN sectors s ON c.id = s.company_id
    LEFT JOIN financial_ratios r ON c.id = r.company_id AND (r.year = 'Mar 2024' OR r.year = 'Dec 2023')
    WHERE s.broad_sector = ?
    """
    df = get_df(query, (sector,))
    if df.empty:
        raise HTTPException(status_code=404, detail="Sector not found")
    return df.to_dict(orient="records")
