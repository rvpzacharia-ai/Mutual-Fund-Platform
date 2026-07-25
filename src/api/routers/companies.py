import numpy as np
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
import sqlite3
import pandas as pd
from typing import Optional
import os

router = APIRouter()
DB_PATH = "db/nifty100.db"


def get_df(query, params=()):
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query(query, conn, params=params)
    conn.close()
    return df.replace({np.nan: None})


@router.get("/companies")
def get_companies(
    sector: Optional[str] = None,
    market_cap_category: Optional[str] = None,
    search: Optional[str] = None,
):
    query = """
    SELECT c.id, c.company_name, s.broad_sector, s.sub_sector, 
           r.return_on_equity_pct as roe_pct, r.roce_pct
    FROM companies c
    LEFT JOIN sectors s ON c.id = s.company_id
    LEFT JOIN (
        SELECT company_id, return_on_equity_pct, roce_pct,
               ROW_NUMBER() OVER (PARTITION BY company_id ORDER BY year DESC) as rn
        FROM financial_ratios
    ) r ON c.id = r.company_id AND r.rn = 1
    WHERE 1=1
    """
    params = []

    if sector:
        query += " AND s.broad_sector = ?"
        params.append(sector)
    if search:
        query += " AND (c.company_name LIKE ? OR c.id LIKE ?)"
        params.append(f"%{search}%")
        params.append(f"%{search}%")

    df = get_df(query, tuple(params))
    return df.to_dict(orient="records")


@router.get("/companies/{ticker}")
def get_company(ticker: str):
    df = get_df("SELECT * FROM companies WHERE id = ?", (ticker,))
    if df.empty:
        raise HTTPException(status_code=404, detail="Company not found")

    sec = get_df("SELECT * FROM sectors WHERE company_id = ?", (ticker,))
    rat = get_df(
        "SELECT * FROM financial_ratios WHERE company_id = ? ORDER BY year DESC LIMIT 1",
        (ticker,),
    )

    comp_dict = df.iloc[0].to_dict()
    if not sec.empty:
        comp_dict["sector"] = sec.iloc[0].to_dict()
    if not rat.empty:
        comp_dict["latest_kpis"] = rat.iloc[0].to_dict()

    return comp_dict


@router.get("/companies/{ticker}/pl")
def get_company_pl(
    ticker: str, from_year: Optional[str] = None, to_year: Optional[str] = None
):
    query = "SELECT * FROM profitandloss WHERE company_id = ?"
    params = [ticker]
    df = get_df(query, tuple(params))
    return df.to_dict(orient="records")


@router.get("/companies/{ticker}/bs")
def get_company_bs(
    ticker: str, from_year: Optional[str] = None, to_year: Optional[str] = None
):
    query = "SELECT * FROM balancesheet WHERE company_id = ?"
    df = get_df(query, (ticker,))
    return df.to_dict(orient="records")


@router.get("/companies/{ticker}/cashflow")
def get_company_cf(
    ticker: str, from_year: Optional[str] = None, to_year: Optional[str] = None
):
    query = "SELECT * FROM cashflow WHERE company_id = ?"
    df = get_df(query, (ticker,))
    return df.to_dict(orient="records")


@router.get("/companies/{ticker}/ratios")
def get_company_ratios(ticker: str, year: Optional[str] = None):
    query = "SELECT * FROM financial_ratios WHERE company_id = ?"
    params = [ticker]
    if year:
        query += " AND year = ?"
        params.append(year)
    df = get_df(query, tuple(params))
    return df.to_dict(orient="records")


@router.get("/companies/{ticker}/tearsheet")
def get_tearsheet(ticker: str):
    file_path = f"reports/tearsheets/{ticker}_tearsheet.pdf"
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Tearsheet not found")
    return FileResponse(
        file_path, media_type="application/pdf", filename=f"{ticker}_tearsheet.pdf"
    )
