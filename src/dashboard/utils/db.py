import sqlite3
import pandas as pd
import streamlit as st
import os

DB_PATH = "db/nifty100.db"


@st.cache_data(ttl=600)
def _query(sql: str, params=()) -> pd.DataFrame:
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query(sql, conn, params=params)
    conn.close()
    return df


@st.cache_data(ttl=600)
def get_companies() -> pd.DataFrame:
    return _query("SELECT * FROM companies")


@st.cache_data(ttl=600)
def get_ratios(ticker: str = None, year: str = None) -> pd.DataFrame:
    sql = "SELECT * FROM financial_ratios WHERE 1=1"
    params = []
    if ticker:
        sql += " AND company_id = ?"
        params.append(ticker)
    if year:
        sql += " AND year = ?"
        params.append(year)
    return _query(sql, tuple(params))


@st.cache_data(ttl=600)
def get_pl(ticker: str = None) -> pd.DataFrame:
    sql = "SELECT * FROM profitandloss"
    params = []
    if ticker:
        sql += " WHERE company_id = ?"
        params.append(ticker)
    return _query(sql, tuple(params))


@st.cache_data(ttl=600)
def get_bs(ticker: str = None) -> pd.DataFrame:
    sql = "SELECT * FROM balancesheet"
    params = []
    if ticker:
        sql += " WHERE company_id = ?"
        params.append(ticker)
    return _query(sql, tuple(params))


@st.cache_data(ttl=600)
def get_cf(ticker: str = None) -> pd.DataFrame:
    sql = "SELECT * FROM cashflow"
    params = []
    if ticker:
        sql += " WHERE company_id = ?"
        params.append(ticker)
    return _query(sql, tuple(params))


@st.cache_data(ttl=600)
def get_sectors() -> pd.DataFrame:
    return _query("SELECT * FROM sectors")


@st.cache_data(ttl=600)
def get_peers(group_name: str = None) -> pd.DataFrame:
    sql = "SELECT * FROM peer_groups"
    params = []
    if group_name:
        sql += " WHERE peer_group_name = ?"
        params.append(group_name)
    return _query(sql, tuple(params))


@st.cache_data(ttl=600)
def get_peer_percentiles(company_id: str = None) -> pd.DataFrame:
    sql = "SELECT * FROM peer_percentiles"
    params = []
    if company_id:
        sql += " WHERE company_id = ?"
        params.append(company_id)
    return _query(sql, tuple(params))


@st.cache_data(ttl=600)
def get_valuation(ticker: str = None) -> pd.DataFrame:
    try:
        sql = "SELECT * FROM valuation_summary"
        params = []
        if ticker:
            sql += " WHERE company_id = ?"
            params.append(ticker)
        return _query(sql, tuple(params))
    except Exception:
        path = "output/valuation_summary.xlsx"
        if os.path.exists(path):
            df = pd.read_excel(path)
            if ticker:
                df = df[df["company_id"] == ticker]
            return df
        return pd.DataFrame()


@st.cache_data(ttl=600)
def get_market_cap(ticker: str = None) -> pd.DataFrame:
    sql = "SELECT * FROM market_cap"
    params = []
    if ticker:
        sql += " WHERE company_id = ?"
        params.append(ticker)
    return _query(sql, tuple(params))


@st.cache_data(ttl=600)
def get_prosandcons(ticker: str = None) -> pd.DataFrame:
    sql = "SELECT * FROM prosandcons"
    params = []
    if ticker:
        sql += " WHERE company_id = ?"
        params.append(ticker)
    return _query(sql, tuple(params))
