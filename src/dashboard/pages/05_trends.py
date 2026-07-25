import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../../..")))
import streamlit as st
import plotly.graph_objects as go
import pandas as pd
from src.dashboard.utils import db

st.set_page_config(page_title="Trends - Nifty 100 Analytics", layout="wide")

st.sidebar.warning("**Note: Market Cap and Stock Price datasets are SIMULATED.**")
st.title("Trend Analysis")

comp_df = db.get_companies()
options = comp_df["id"].tolist()
selected_ticker = st.selectbox("Select Company", options=options)

metric_options = {
    "Sales": ("pl", "sales"),
    "Net Profit": ("pl", "net_profit"),
    "Operating Profit": ("pl", "operating_profit"),
    "ROE (%)": ("ratios", "return_on_equity_pct"),
    "D/E": ("ratios", "debt_to_equity"),
    "FCF (Cr)": ("ratios", "free_cash_flow_cr"),
}

selected_metrics = st.multiselect(
    "Select up to 3 metrics to overlay",
    options=list(metric_options.keys()),
    max_selections=3,
    default=["Sales"],
)

if selected_ticker and selected_metrics:
    pl = db.get_pl(ticker=selected_ticker)
    ratios = db.get_ratios(ticker=selected_ticker)

    pl["year_int"] = pd.to_numeric(pl["year"], errors="coerce")
    ratios["year_int"] = pd.to_numeric(ratios["year"], errors="coerce")

    pl = pl.sort_values("year_int").dropna(subset=["year_int"])
    ratios = ratios.sort_values("year_int").dropna(subset=["year_int"])

    fig = go.Figure()

    for idx, m in enumerate(selected_metrics):
        source, col = metric_options[m]
        df = pl if source == "pl" else ratios

        if col in df.columns:
            # Calculate YoY change
            yoy = df[col].pct_change() * 100

            # Create text annotations
            text = [f"{v:.1f}%" if pd.notna(v) else "" for v in yoy]

            # yaxis assignment
            yaxis = "y" if idx == 0 else f"y{idx+1}"

            fig.add_trace(
                go.Scatter(
                    x=df["year"],
                    y=df[col],
                    mode="lines+markers+text",
                    name=m,
                    text=text,
                    textposition="top center",
                    yaxis=yaxis,
                )
            )

    # Update layout for multiple axes
    layout = dict(
        title=f"10-Year Trend Analysis for {selected_ticker}",
        xaxis=dict(title="Year"),
        yaxis=dict(title=selected_metrics[0] if len(selected_metrics) > 0 else ""),
    )

    if len(selected_metrics) > 1:
        layout["yaxis2"] = dict(title=selected_metrics[1], overlaying="y", side="right")
    if len(selected_metrics) > 2:
        # offset 3rd axis
        layout["yaxis3"] = dict(
            title=selected_metrics[2], overlaying="y", side="right", position=0.95
        )
        layout["xaxis"] = dict(domain=[0, 0.9])

    fig.update_layout(**layout)
    st.plotly_chart(fig, use_container_width=True)
