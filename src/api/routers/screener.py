import numpy as np
from fastapi import APIRouter, HTTPException
import sqlite3
import pandas as pd
from typing import Optional

router = APIRouter()
DB_PATH = "db/nifty100.db"


def get_df(query, params=()):
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query(query, conn, params=params)
    conn.close()
    return df.replace({np.nan: None})


@router.get("/screener")
def get_screener(
    min_roe: Optional[float] = None,
    max_de: Optional[float] = None,
    min_fcf: Optional[float] = None,
    sector: Optional[str] = None,
    min_rev_cagr_5yr: Optional[float] = None,
    min_pat_cagr_5yr: Optional[float] = None,
    max_pe: Optional[float] = None,
):
    if min_roe is not None and (min_roe < -100 or min_roe > 1000):
        raise HTTPException(status_code=400, detail="Invalid min_roe")

    query = """
    SELECT c.id as company_id, c.company_name, s.broad_sector, r.*
    FROM companies c
    LEFT JOIN sectors s ON c.id = s.company_id
    LEFT JOIN (
        SELECT *
        FROM financial_ratios
        WHERE year = 'Mar 2024' OR year = 'Dec 2023'
    ) r ON c.id = r.company_id
    WHERE 1=1
    """
    params = []

    if min_roe is not None:
        query += " AND CAST(r.return_on_equity_pct AS FLOAT) >= ?"
        params.append(min_roe)
    if max_de is not None:
        query += " AND CAST(r.debt_to_equity AS FLOAT) <= ?"
        params.append(max_de)
    if min_fcf is not None:
        query += " AND CAST(r.free_cash_flow_cr AS FLOAT) >= ?"
        params.append(min_fcf)
    if sector is not None:
        query += " AND s.broad_sector = ?"
        params.append(sector)
    if min_rev_cagr_5yr is not None:
        query += " AND CAST(r.revenue_cagr_5yr AS FLOAT) >= ?"
        params.append(min_rev_cagr_5yr)
    if min_pat_cagr_5yr is not None:
        query += " AND CAST(r.pat_cagr_5yr AS FLOAT) >= ?"
        params.append(min_pat_cagr_5yr)

    df = get_df(query, tuple(params))
    df = df.drop_duplicates("company_id", keep="first")

    if "return_on_equity_pct" in df.columns:
        df["return_on_equity_pct"] = pd.to_numeric(
            df["return_on_equity_pct"], errors="coerce"
        )
        df = df.sort_values("return_on_equity_pct", ascending=False)

    return df.replace({np.nan: None}).to_dict(orient="records")
