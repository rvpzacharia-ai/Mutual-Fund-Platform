import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../../..")))
import streamlit as st
import pandas as pd
from src.dashboard.utils import db

st.set_page_config(page_title="Screener - Nifty 100 Analytics", layout="wide")

st.sidebar.warning("**Note: Market Cap and Stock Price datasets are SIMULATED.**")
st.title("Financial Screener")

# Presets mapping
presets = {
    "Quality": {
        "roe": 15.0,
        "de": 1.0,
        "fcf": 0.0,
        "rev_cagr": 10.0,
        "pat_cagr": 0.0,
        "opm": 0.0,
        "pe": 1000.0,
        "pb": 100.0,
        "div": 0.0,
        "icr": 0.0,
    },
    "Value": {
        "roe": 0.0,
        "de": 2.0,
        "fcf": -100000.0,
        "rev_cagr": 0.0,
        "pat_cagr": 0.0,
        "opm": 0.0,
        "pe": 20.0,
        "pb": 3.0,
        "div": 1.0,
        "icr": 0.0,
    },
    "Growth": {
        "roe": 0.0,
        "de": 2.0,
        "fcf": -100000.0,
        "rev_cagr": 15.0,
        "pat_cagr": 20.0,
        "opm": 0.0,
        "pe": 1000.0,
        "pb": 100.0,
        "div": 0.0,
        "icr": 0.0,
    },
    "Dividend": {
        "roe": 0.0,
        "de": 100.0,
        "fcf": 0.0,
        "rev_cagr": 0.0,
        "pat_cagr": 0.0,
        "opm": 0.0,
        "pe": 1000.0,
        "pb": 100.0,
        "div": 2.0,
        "icr": 0.0,
    },
    "Debt-Free": {
        "roe": 12.0,
        "de": 0.0,
        "fcf": -100000.0,
        "rev_cagr": 0.0,
        "pat_cagr": 0.0,
        "opm": 0.0,
        "pe": 1000.0,
        "pb": 100.0,
        "div": 0.0,
        "icr": 0.0,
    },
    "Turnaround": {
        "roe": 0.0,
        "de": 100.0,
        "fcf": 0.0,
        "rev_cagr": 0.0,
        "pat_cagr": 0.0,
        "opm": 0.0,
        "pe": 1000.0,
        "pb": 100.0,
        "div": 0.0,
        "icr": 0.0,
    },  # basic mapping
}


def apply_preset(p):
    vals = presets[p]
    for k, v in vals.items():
        st.session_state[f"scr_{k}"] = v


st.subheader("Presets")
cols = st.columns(6)
for idx, p in enumerate(presets.keys()):
    if cols[idx].button(p):
        apply_preset(p)

st.sidebar.header("Screener Filters")

# Initialize session state if not set
default_vals = {
    "roe": 0.0,
    "de": 100.0,
    "fcf": -100000.0,
    "rev_cagr": -100.0,
    "pat_cagr": -100.0,
    "opm": -100.0,
    "pe": 1000.0,
    "pb": 100.0,
    "div": 0.0,
    "icr": 0.0,
}
for k, v in default_vals.items():
    if f"scr_{k}" not in st.session_state:
        st.session_state[f"scr_{k}"] = v

roe_min = st.sidebar.slider(
    "ROE Min (%)", min_value=-50.0, max_value=100.0, key="scr_roe"
)
de_max = st.sidebar.slider("D/E Max", min_value=0.0, max_value=100.0, key="scr_de")
fcf_min = st.sidebar.slider(
    "FCF Min (Cr)", min_value=-100000.0, max_value=100000.0, step=100.0, key="scr_fcf"
)
rev_cagr_min = st.sidebar.slider(
    "Revenue CAGR 5yr Min (%)", min_value=-100.0, max_value=100.0, key="scr_rev_cagr"
)
pat_cagr_min = st.sidebar.slider(
    "PAT CAGR 5yr Min (%)", min_value=-100.0, max_value=100.0, key="scr_pat_cagr"
)
opm_min = st.sidebar.slider(
    "OPM Min (%)", min_value=-100.0, max_value=100.0, key="scr_opm"
)
pe_max = st.sidebar.slider("P/E Max", min_value=0.0, max_value=1000.0, key="scr_pe")
pb_max = st.sidebar.slider("P/B Max", min_value=0.0, max_value=100.0, key="scr_pb")
div_min = st.sidebar.slider(
    "Dividend Yield Min (%)", min_value=0.0, max_value=20.0, key="scr_div"
)
icr_min = st.sidebar.slider("ICR Min", min_value=-10.0, max_value=100.0, key="scr_icr")


# Load and prepare data
@st.cache_data(ttl=60)
def load_screener_data():
    comp = db.get_companies()
    sec = db.get_sectors()

    # Get latest ratios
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
        rat.drop(columns=["id"], errors="ignore"), on="company_id", how="left"
    )
    df = df.merge(mc.drop(columns=["id"], errors="ignore"), on="company_id", how="left")
    return df


df = load_screener_data()

# Apply filters
mask = pd.Series(True, index=df.index)


def safe_ge(series, val):
    return series.fillna(-999999) >= val


def safe_le(series, val):
    return series.fillna(999999) <= val


mask &= safe_ge(df["return_on_equity_pct"], roe_min)

is_financial = df["broad_sector"] == "Financials"
mask &= safe_le(df["debt_to_equity"], de_max) | is_financial

mask &= safe_ge(df["free_cash_flow_cr"], fcf_min)
mask &= safe_ge(df["revenue_cagr_5yr"], rev_cagr_min)
mask &= safe_ge(df["pat_cagr_5yr"], pat_cagr_min)
mask &= safe_ge(df["operating_profit_margin_pct"], opm_min)
mask &= safe_le(df["pe_ratio"], pe_max)
mask &= safe_le(df["pb_ratio"], pb_max)
mask &= safe_ge(df["dividend_yield_pct"], div_min)

is_debt_free = df.get("icr_label") == "Debt Free"
mask &= safe_ge(df["interest_coverage"], icr_min) | is_debt_free

res = df[mask].copy()

cols_to_show = [
    "id",
    "company_name",
    "broad_sector",
    "composite_quality_score",
    "return_on_equity_pct",
    "debt_to_equity",
    "free_cash_flow_cr",
    "revenue_cagr_5yr",
    "pat_cagr_5yr",
    "operating_profit_margin_pct",
    "pe_ratio",
    "pb_ratio",
    "dividend_yield_pct",
    "interest_coverage",
]

existing_cols = [c for c in cols_to_show if c in res.columns]
res = res[existing_cols]

st.markdown(f"**{len(res)} companies match your filters**")

st.dataframe(res, use_container_width=True)

csv = res.to_csv(index=False)
st.download_button(
    label="Download CSV", data=csv, file_name="screener_results.csv", mime="text/csv"
)
