import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../../..")))
import streamlit as st
import plotly.graph_objects as go
import pandas as pd
from src.dashboard.utils import db

st.set_page_config(page_title="Profile - Nifty 100 Analytics", layout="wide")

st.sidebar.warning("**Note: Market Cap and Stock Price datasets are SIMULATED.**")

st.title("Company Profile")

companies = db.get_companies()
ticker_list = companies["id"].tolist()
name_list = companies["company_name"].tolist()
options = [f"{t} - {n}" for t, n in zip(ticker_list, name_list)]

selected = st.selectbox("Search Company Name or Ticker", options=[""] + options)

if selected:
    ticker = selected.split(" - ")[0]

    comp_df = companies[companies["id"] == ticker]
    if comp_df.empty:
        st.error("Ticker not found — please try another")
        st.stop()

    comp = comp_df.iloc[0]

    sectors = db.get_sectors()
    sector_info = sectors[sectors["company_id"] == ticker]

    st.subheader(f"{comp['company_name']} ({comp['id']})")

    sec = sector_info["broad_sector"].iloc[0] if not sector_info.empty else "N/A"
    subsec = sector_info["sub_sector"].iloc[0] if not sector_info.empty else "N/A"

    st.markdown(f"**Sector:** {sec} | **Sub-sector:** {subsec}")
    st.write(
        comp["about_company"]
        if pd.notna(comp.get("about_company"))
        else "No description available."
    )

    # Get KPIs (latest year)
    ratios = db.get_ratios(ticker=ticker)
    if not ratios.empty:
        ratios["year_int"] = pd.to_numeric(ratios["year"], errors="coerce")
        latest_ratio = ratios.sort_values("year_int", ascending=False).iloc[0]

        c1, c2, c3, c4, c5, c6 = st.columns(6)
        c1.metric(
            "ROE",
            (
                f"{latest_ratio.get('return_on_equity_pct', 'N/A'):.2f}%"
                if pd.notna(latest_ratio.get("return_on_equity_pct"))
                else "N/A"
            ),
        )
        c2.metric(
            "ROCE",
            (
                f"{latest_ratio.get('roce_pct', 'N/A'):.2f}%"
                if pd.notna(latest_ratio.get("roce_pct"))
                else "N/A"
            ),
        )
        c3.metric(
            "Net Profit Margin",
            (
                f"{latest_ratio.get('net_profit_margin_pct', 'N/A'):.2f}%"
                if pd.notna(latest_ratio.get("net_profit_margin_pct"))
                else "N/A"
            ),
        )
        c4.metric(
            "D/E",
            (
                f"{latest_ratio.get('debt_to_equity', 'N/A'):.2f}"
                if pd.notna(latest_ratio.get("debt_to_equity"))
                else "N/A"
            ),
        )
        c5.metric(
            "Rev CAGR 5yr",
            (
                f"{latest_ratio.get('revenue_cagr_5yr', 'N/A'):.2f}%"
                if pd.notna(latest_ratio.get("revenue_cagr_5yr"))
                else "N/A"
            ),
        )
        c6.metric(
            "FCF",
            (
                f"{latest_ratio.get('free_cash_flow_cr', 'N/A'):.2f}"
                if pd.notna(latest_ratio.get("free_cash_flow_cr"))
                else "N/A"
            ),
        )

    st.markdown("---")

    # Charts
    col_chart1, col_chart2 = st.columns(2)

    pl = db.get_pl(ticker=ticker)
    if not pl.empty:
        pl["year_int"] = pd.to_numeric(pl["year"], errors="coerce")
        pl = pl.sort_values("year_int")

        with col_chart1:
            fig1 = go.Figure()
            fig1.add_trace(go.Bar(x=pl["year"], y=pl["sales"], name="Revenue"))
            fig1.add_trace(go.Bar(x=pl["year"], y=pl["net_profit"], name="Net Profit"))
            fig1.update_layout(
                title="Revenue and Net Profit (10 Years)", barmode="group"
            )
            st.plotly_chart(fig1, use_container_width=True)

    if not ratios.empty:
        plot_df = ratios.dropna(subset=["year_int"]).sort_values("year_int")

        with col_chart2:
            fig2 = go.Figure()
            fig2.add_trace(
                go.Scatter(
                    x=plot_df["year"],
                    y=plot_df["return_on_equity_pct"],
                    name="ROE",
                    mode="lines+markers",
                )
            )
            fig2.add_trace(
                go.Scatter(
                    x=plot_df["year"],
                    y=plot_df["roce_pct"],
                    name="ROCE",
                    mode="lines+markers",
                    yaxis="y2",
                )
            )
            fig2.update_layout(
                title="ROE & ROCE",
                yaxis=dict(title="ROE (%)", side="left"),
                yaxis2=dict(title="ROCE (%)", side="right", overlaying="y"),
            )
            st.plotly_chart(fig2, use_container_width=True)

    st.markdown("---")
    st.subheader("Pros & Cons")
    procon = db.get_prosandcons(ticker=ticker)
    if not procon.empty:
        pc = procon.iloc[0]
        c_pro, c_con = st.columns(2)
        with c_pro:
            st.markdown("#### ✅ Pros")
            for p in str(pc.get("pros", "")).split("|"):
                if p.strip():
                    st.write(f"- {p.strip()}")
        with c_con:
            st.markdown("#### ❌ Cons")
            for c in str(pc.get("cons", "")).split("|"):
                if c.strip():
                    st.write(f"- {c.strip()}")
    else:
        st.write("No Pros & Cons available.")
