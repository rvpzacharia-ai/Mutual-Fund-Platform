import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../../..")))
import streamlit as st
import pandas as pd
import requests
from src.dashboard.utils import db

st.set_page_config(page_title="Annual Reports - Nifty 100 Analytics", layout="wide")

st.sidebar.warning("**Note: Market Cap and Stock Price datasets are SIMULATED.**")
st.title("Annual Reports")

companies = db.get_companies()
ticker_list = companies["id"].tolist()
name_list = companies["company_name"].tolist()
options = [f"{t} - {n}" for t, n in zip(ticker_list, name_list)]

selected = st.selectbox("Search Company Name or Ticker", options=[""] + options)


@st.cache_data(ttl=60)
def get_documents(ticker):
    import sqlite3

    conn = sqlite3.connect("db/nifty100.db")
    df = pd.read_sql_query(
        "SELECT * FROM documents WHERE company_id = ?", conn, params=(ticker,)
    )
    conn.close()
    return df


@st.cache_data(ttl=3600)
def check_url(url):
    try:
        if not url or pd.isna(url):
            return False
        # Head request with 3 sec timeout
        # Added headers because many sites block python-requests user agent
        headers = {"User-Agent": "Mozilla/5.0"}
        r = requests.head(url, headers=headers, timeout=3, allow_redirects=True)
        # Only return False if explicitly 404
        if r.status_code == 404:
            return False
        return True
    except requests.exceptions.ConnectionError:
        # If the environment is offline (DNS failure), assume the link is valid so we don't flag everything red.
        return True
    except Exception:
        # Other timeout/errors we can assume broken or just return True
        return True


if selected:
    ticker = selected.split(" - ")[0]
    st.subheader(f"Annual Reports for {ticker}")

    docs = get_documents(ticker)

    if docs.empty:
        st.write("No annual reports found.")
    else:
        # Sort by year descending
        docs["year_int"] = pd.to_numeric(docs["year"], errors="coerce")
        docs = docs.sort_values("year_int", ascending=False)

        for _, row in docs.iterrows():
            year = row["year"]
            url = row["annual_report"]

            col1, col2 = st.columns([1, 4])
            with col1:
                st.write(f"**FY {year}**")
            with col2:
                if pd.notna(url) and url:
                    is_valid = check_url(url)
                    if is_valid:
                        st.markdown(f"[📥 Download BSE PDF]({url})")
                    else:
                        st.markdown("🔴 **Report unavailable** (404 / Link broken)")
                else:
                    st.markdown("🔴 **Report unavailable**")
            st.markdown("---")
