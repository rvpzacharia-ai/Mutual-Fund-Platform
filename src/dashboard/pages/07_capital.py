import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../../..")))
import streamlit as st
import plotly.express as px
import pandas as pd
from src.dashboard.utils import db

st.set_page_config(page_title="Capital Allocation - Nifty 100 Analytics", layout="wide")

st.sidebar.warning("**Note: Market Cap and Stock Price datasets are SIMULATED.**")
st.title("Capital Allocation Map")


@st.cache_data(ttl=60)
def load_capital_data():
    comp = db.get_companies()
    sec = db.get_sectors()
    rat = db.get_ratios()
    rat["year_int"] = pd.to_numeric(rat["year"], errors="coerce")
    rat = rat.sort_values("year_int").drop_duplicates("company_id", keep="last")

    mc = db.get_market_cap()
    mc["year_int"] = pd.to_numeric(mc["year"], errors="coerce")
    mc = mc.sort_values("year_int").drop_duplicates("company_id", keep="last")

    df = comp[["id", "company_name"]].merge(
        sec[["company_id", "broad_sector"]],
        left_on="id",
        right_on="company_id",
        how="left",
    )
    df = df.merge(
        rat[["company_id", "capex_category", "fcf_conversion_rate_pct"]],
        on="company_id",
        how="left",
    )
    df = df.merge(mc[["company_id", "market_cap_crore"]], on="company_id", how="left")

    # Fill NA for category
    df["capex_category"] = df["capex_category"].fillna("Unknown")
    # For treemap size, we need positive values. We can use market cap or equal weight (1)
    df["count"] = 1
    return df


df = load_capital_data()

st.write("Treemap of all 92 companies grouped by their Capital Allocation Pattern.")

fig = px.treemap(
    df,
    path=[
        px.Constant("All Companies"),
        "capex_category",
        "broad_sector",
        "company_name",
    ],
    values="market_cap_crore",
    color="capex_category",
    hover_data=["company_id"],
    labels={"market_cap_crore": "Market Cap (Cr)"},
)
fig.update_traces(root_color="lightgrey")
fig.update_layout(margin=dict(t=50, l=25, r=25, b=25))

st.plotly_chart(fig, use_container_width=True)

st.markdown("---")
st.subheader("Companies by Pattern")

categories = df["capex_category"].unique().tolist()
selected_cat = st.selectbox("Select a Pattern to view companies", options=categories)

if selected_cat:
    cat_df = df[df["capex_category"] == selected_cat][
        [
            "company_id",
            "company_name",
            "broad_sector",
            "market_cap_crore",
            "fcf_conversion_rate_pct",
        ]
    ]
    st.dataframe(cat_df, use_container_width=True, hide_index=True)
