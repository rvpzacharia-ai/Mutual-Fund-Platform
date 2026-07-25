import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../../..")))
import streamlit as st
import plotly.express as px
import pandas as pd
from src.dashboard.utils import db

st.set_page_config(page_title="Sectors - Nifty 100 Analytics", layout="wide")

st.sidebar.warning("**Note: Market Cap and Stock Price datasets are SIMULATED.**")
st.title("Sector Analysis")

sectors = db.get_sectors()
broad_sectors = sectors["broad_sector"].dropna().unique().tolist()
broad_sectors.sort()

selected_sector = st.selectbox("Select Sector", options=["All"] + broad_sectors)


@st.cache_data(ttl=60)
def load_sector_data():
    comp = db.get_companies()
    sec = db.get_sectors()
    rat = db.get_ratios()
    rat["year_int"] = pd.to_numeric(rat["year"], errors="coerce")
    rat = rat.sort_values("year_int").drop_duplicates("company_id", keep="last")

    pl = db.get_pl()
    pl["year_int"] = pd.to_numeric(pl["year"], errors="coerce")
    pl = pl.sort_values("year_int").drop_duplicates("company_id", keep="last")

    mc = db.get_market_cap()
    mc["year_int"] = pd.to_numeric(mc["year"], errors="coerce")
    mc = mc.sort_values("year_int").drop_duplicates("company_id", keep="last")

    df = comp[["id", "company_name"]].merge(
        sec, left_on="id", right_on="company_id", how="left"
    )
    df = df.merge(
        rat[
            [
                "company_id",
                "return_on_equity_pct",
                "roce_pct",
                "net_profit_margin_pct",
                "debt_to_equity",
            ]
        ],
        on="company_id",
        how="left",
    )
    df = df.merge(pl[["company_id", "sales"]], on="company_id", how="left")
    df = df.merge(mc[["company_id", "market_cap_crore"]], on="company_id", how="left")

    return df


df = load_sector_data()

if selected_sector != "All":
    df = df[df["broad_sector"] == selected_sector]

st.subheader("Revenue vs ROE")
# Bubble chart
df_plot = df.dropna(
    subset=["sales", "return_on_equity_pct", "market_cap_crore", "sub_sector"]
).copy()

if not df_plot.empty:
    fig1 = px.scatter(
        df_plot,
        x="sales",
        y="return_on_equity_pct",
        size="market_cap_crore",
        color="sub_sector",
        hover_name="company_name",
        labels={
            "sales": "Revenue (Cr)",
            "return_on_equity_pct": "ROE (%)",
            "market_cap_crore": "Market Cap (Cr)",
        },
        size_max=60,
    )
    st.plotly_chart(fig1, use_container_width=True)
else:
    st.warning("Not enough data to plot the bubble chart.")

st.markdown("---")
st.subheader("Sector Median KPIs")

if selected_sector != "All":
    # Bar chart of medians for sub-sectors
    medians = (
        df.groupby("sub_sector")[
            ["return_on_equity_pct", "roce_pct", "net_profit_margin_pct"]
        ]
        .median()
        .reset_index()
    )

    fig2 = px.bar(
        medians,
        x="sub_sector",
        y=["return_on_equity_pct", "roce_pct", "net_profit_margin_pct"],
        barmode="group",
        labels={"value": "Percentage (%)", "variable": "KPI"},
    )
    st.plotly_chart(fig2, use_container_width=True)
else:
    # Bar chart of medians for broad sectors
    medians = (
        df.groupby("broad_sector")[
            ["return_on_equity_pct", "roce_pct", "net_profit_margin_pct"]
        ]
        .median()
        .reset_index()
    )

    fig2 = px.bar(
        medians,
        x="broad_sector",
        y=["return_on_equity_pct", "roce_pct", "net_profit_margin_pct"],
        barmode="group",
        labels={"value": "Percentage (%)", "variable": "KPI"},
    )
    st.plotly_chart(fig2, use_container_width=True)
