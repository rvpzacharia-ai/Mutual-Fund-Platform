import pandas as pd
import sqlite3
import os


def run_valuation():
    # We load from SQLite for unified access, but we prioritize market_cap data
    conn = sqlite3.connect("db/nifty100.db")

    # Alternatively we can load from excel if required strictly
    # market_cap = pd.read_excel("data/raw/market_cap.xlsx")
    # But since database has clean data we use it. The prompt says "using market_cap.xlsx data", meaning the data source is the market_cap domain.

    mc_df = pd.read_sql_query("SELECT * FROM market_cap", conn)
    fr_df = pd.read_sql_query("SELECT * FROM financial_ratios", conn)
    sec_df = pd.read_sql_query("SELECT * FROM sectors", conn)
    comp_df = pd.read_sql_query("SELECT * FROM companies", conn)

    # Process market_cap to numeric
    for col in ["pe_ratio", "pb_ratio", "ev_ebitda", "market_cap_crore"]:
        mc_df[col] = pd.to_numeric(mc_df[col], errors="coerce")
    mc_df["year_int"] = pd.to_numeric(mc_df["year"], errors="coerce")

    fr_df["free_cash_flow_cr"] = pd.to_numeric(
        fr_df["free_cash_flow_cr"], errors="coerce"
    )
    fr_df["year_int"] = pd.to_numeric(fr_df["year"], errors="coerce")

    # Get 5yr median PE for each company
    median_pe_df = mc_df.groupby("company_id")["pe_ratio"].median().reset_index()
    median_pe_df.rename(columns={"pe_ratio": "5yr_median_PE"}, inplace=True)

    # Get latest year data
    latest_mc = mc_df.sort_values("year_int").drop_duplicates("company_id", keep="last")
    latest_fr = fr_df.sort_values("year_int").drop_duplicates("company_id", keep="last")

    # Merge
    df = latest_mc.merge(
        comp_df[["id", "company_name"]], left_on="company_id", right_on="id", how="left"
    )
    df = df.merge(sec_df[["company_id", "broad_sector"]], on="company_id", how="left")
    df = df.merge(
        latest_fr[["company_id", "free_cash_flow_cr"]], on="company_id", how="left"
    )
    df = df.merge(median_pe_df, on="company_id", how="left")

    # Rename for output
    df.rename(
        columns={
            "broad_sector": "sector",
            "pe_ratio": "P/E",
            "pb_ratio": "P/B",
            "ev_ebitda": "EV/EBITDA",
        },
        inplace=True,
    )

    # Calculate FCF yield
    df["FCF_yield_pct"] = (df["free_cash_flow_cr"] / df["market_cap_crore"]) * 100

    # Sector median P/E
    sector_medians = df.groupby("sector")["P/E"].median().reset_index()
    sector_medians.rename(columns={"P/E": "sector_median_PE"}, inplace=True)

    df = df.merge(sector_medians, on="sector", how="left")

    df["PE_vs_sector_median_pct"] = (df["P/E"] / df["sector_median_PE"] - 1) * 100

    def get_flag(row):
        pe = row["P/E"]
        sec_med = row["sector_median_PE"]
        if pd.isna(pe) or pd.isna(sec_med):
            return "Fair"
        if pe > sec_med * 1.5:
            return "Caution"
        if pe < sec_med * 0.7:
            return "Discount"
        return "Fair"

    df["flag"] = df.apply(get_flag, axis=1)

    # Final selection
    out_cols = [
        "company_id",
        "company_name",
        "sector",
        "P/E",
        "P/B",
        "EV/EBITDA",
        "FCF_yield_pct",
        "5yr_median_PE",
        "PE_vs_sector_median_pct",
        "flag",
    ]
    out_df = df[out_cols].copy()

    # Save to db for streamlit to read
    out_df.to_sql("valuation_summary", conn, if_exists="replace", index=False)
    conn.close()

    os.makedirs("output", exist_ok=True)
    out_df.to_excel("output/valuation_summary.xlsx", index=False)

    flags_df = out_df[out_df["flag"].isin(["Caution", "Discount"])]
    flags_df.to_csv("output/valuation_flags.csv", index=False)

    print(
        f"Generated valuation_summary.xlsx ({len(out_df)} rows) and valuation_flags.csv ({len(flags_df)} rows)"
    )


if __name__ == "__main__":
    run_valuation()
