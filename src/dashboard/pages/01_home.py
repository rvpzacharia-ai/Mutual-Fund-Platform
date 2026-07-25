import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../../..")))
import streamlit as st
import plotly.express as px
import pandas as pd
from src.dashboard.utils import db

st.set_page_config(page_title="Home - Nifty 100 Analytics", layout="wide")

st.sidebar.warning("**Note: Market Cap and Stock Price datasets are SIMULATED.**")

st.title("Home")

st.sidebar.header("Filters")
selected_year = st.sidebar.selectbox(
    "Select Year", options=[str(y) for y in range(2024, 2018, -1)]
)

# Load Data
companies = db.get_companies()
sectors = db.get_sectors()
ratios = db.get_ratios(year=selected_year)
market_cap = db.get_market_cap()

# Since market_cap has years too, let's filter it by year if available
# Assuming market_cap has a 'year' column
if "year" in market_cap.columns:
    market_cap_yr = market_cap[market_cap["year"] == selected_year]
else:
    market_cap_yr = market_cap

# Merge needed data
df = companies.merge(
    sectors.drop(columns=["id"], errors="ignore"),
    left_on="id",
    right_on="company_id",
    how="left",
)
df = df.merge(ratios.drop(columns=["id"], errors="ignore"), on="company_id", how="left")
df = df.merge(
    market_cap_yr.drop(columns=["id"], errors="ignore"), on="company_id", how="left"
)

# Calculate KPIs
total_companies = len(companies)
avg_roe = df["return_on_equity_pct"].mean()
median_pe = df["pe_ratio"].median()
median_de = df["debt_to_equity"].median()
median_rev_cagr = (
    df["revenue_cagr_5yr"].median() if "revenue_cagr_5yr" in df.columns else None
)
debt_free_count = (
    (df["icr_label"] == "Debt Free").sum() if "icr_label" in df.columns else 0
)

# Layout KPIs
col1, col2, col3 = st.columns(3)
col1.metric("Total Companies", f"{total_companies}")
col2.metric("Average ROE", f"{avg_roe:.2f}%" if pd.notna(avg_roe) else "N/A")
col3.metric("Median P/E", f"{median_pe:.2f}" if pd.notna(median_pe) else "N/A")

col4, col5, col6 = st.columns(3)
col4.metric("Median D/E", f"{median_de:.2f}" if pd.notna(median_de) else "N/A")
col5.metric(
    "Median Rev CAGR 5yr",
    f"{median_rev_cagr:.2f}%" if pd.notna(median_rev_cagr) else "N/A",
)
col6.metric("Debt-Free Companies", f"{debt_free_count}")

st.markdown("---")

col_left, col_right = st.columns(2)

with col_left:
    st.subheader("Sector Breakdown")
    sector_counts = df["broad_sector"].value_counts().reset_index()
    sector_counts.columns = ["Sector", "Count"]
    fig = px.pie(sector_counts, names="Sector", values="Count", hole=0.5)
    st.plotly_chart(fig, use_container_width=True)

with col_right:
    st.subheader("Top 5 Companies by Quality Score")
    if "composite_quality_score" in df.columns:
        df["composite_quality_score"] = pd.to_numeric(
            df["composite_quality_score"], errors="coerce"
        )
        top5 = df.nlargest(5, "composite_quality_score")[
            ["company_name", "broad_sector", "composite_quality_score"]
        ]
        st.dataframe(top5, hide_index=True, use_container_width=True)
    else:
        st.info("Composite Quality Score data not available for this year.")
