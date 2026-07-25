import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../../..")))
import streamlit as st
import plotly.graph_objects as go
import pandas as pd
from src.dashboard.utils import db

st.set_page_config(page_title="Peers - Nifty 100 Analytics", layout="wide")

st.sidebar.warning("**Note: Market Cap and Stock Price datasets are SIMULATED.**")
st.title("Peer Comparison")

peer_groups = db.get_peers()
group_names = peer_groups["peer_group_name"].dropna().unique().tolist()
group_names.sort()

selected_group = st.selectbox("Select Peer Group", options=group_names)

if selected_group:
    group_df = peer_groups[peer_groups["peer_group_name"] == selected_group]
    tickers = group_df["company_id"].tolist()

    comp_df = db.get_companies()

    selected_ticker = st.selectbox("Select Company for Radar Chart", options=tickers)

    # Radar Chart
    ratios = db.get_ratios()
    ratios["year_int"] = pd.to_numeric(ratios["year"], errors="coerce")
    latest_ratios = ratios.sort_values("year_int").drop_duplicates(
        "company_id", keep="last"
    )

    # Merge for radar
    df = latest_ratios[latest_ratios["company_id"].isin(tickers)].copy()

    axes_cols = [
        "return_on_equity_pct",
        "roce_pct",
        "net_profit_margin_pct",
        "debt_to_equity",
        "fcf_conversion_rate_pct",
        "pat_cagr_5yr",
        "revenue_cagr_5yr",
        "composite_quality_score",
    ]
    labels = [
        "ROE",
        "ROCE",
        "NPM",
        "D/E (Inv)",
        "FCF",
        "PAT CAGR",
        "Rev CAGR",
        "Composite",
    ]

    if not df.empty:
        # Normalize
        norm_df = df[["company_id"]].copy()
        for col in axes_cols:
            if col not in df.columns:
                df[col] = 0
            series = df[col].fillna(0)
            p10 = series.quantile(0.10) if len(series) > 1 else series.min()
            p90 = series.quantile(0.90) if len(series) > 1 else series.max()
            clipped = series.clip(lower=p10, upper=p90)

            min_v = clipped.min()
            max_v = clipped.max()

            if max_v == min_v:
                scaled = pd.Series(50.0, index=series.index)
            else:
                scaled = (clipped - min_v) / (max_v - min_v) * 100

            if col == "debt_to_equity":
                scaled = 100 - scaled

            norm_df[col] = scaled

        avg_vals = norm_df[axes_cols].mean().tolist()

        comp_norm = norm_df[norm_df["company_id"] == selected_ticker]
        if not comp_norm.empty:
            vals = comp_norm.iloc[0][axes_cols].fillna(0).tolist()

            fig = go.Figure()
            fig.add_trace(
                go.Scatterpolar(
                    r=avg_vals + [avg_vals[0]],
                    theta=labels + [labels[0]],
                    fill=None,
                    mode="lines",
                    line=dict(color="gray", dash="dash"),
                    name="Group Average",
                )
            )
            fig.add_trace(
                go.Scatterpolar(
                    r=vals + [vals[0]],
                    theta=labels + [labels[0]],
                    fill="toself",
                    name=selected_ticker,
                )
            )
            fig.update_layout(
                polar=dict(radialaxis=dict(visible=True, range=[0, 100])),
                showlegend=True,
                title=f"{selected_ticker} vs {selected_group} Average",
            )
            st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")
    st.subheader(f"{selected_group} KPI Table")

    # Merge with peer groups to get is_benchmark
    table_df = df.merge(
        group_df[["company_id", "is_benchmark"]], on="company_id", how="left"
    )

    kpi_cols = [
        "company_id",
        "is_benchmark",
        "return_on_equity_pct",
        "debt_to_equity",
        "free_cash_flow_cr",
        "revenue_cagr_5yr",
        "pat_cagr_5yr",
        "operating_profit_margin_pct",
        "interest_coverage",
    ]

    table_df = table_df[[c for c in kpi_cols if c in table_df.columns]]

    def highlight_benchmark(row):
        if row.get("is_benchmark", 0) == 1:
            return ["background-color: #FFF2CC"] * len(row)
        return [""] * len(row)

    styled = table_df.style.apply(highlight_benchmark, axis=1).format(precision=2)
    st.dataframe(styled, use_container_width=True, hide_index=True)
