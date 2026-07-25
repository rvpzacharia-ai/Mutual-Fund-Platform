import pandas as pd
import sqlite3
import os
import numpy as np


def run_cashflow_kpis():
    print("Running Cash Flow Intelligence Module...")
    conn = sqlite3.connect("db/nifty100.db")

    comp_df = pd.read_sql_query("SELECT id, company_name FROM companies", conn)
    cf_df = pd.read_sql_query("SELECT * FROM cashflow", conn)
    pl_df = pd.read_sql_query("SELECT * FROM profitandloss", conn)
    bs_df = pd.read_sql_query("SELECT * FROM balancesheet", conn)
    sec_df = pd.read_sql_query("SELECT company_id, broad_sector FROM sectors", conn)

    conn.close()

    cap_alloc = pd.read_csv("output/capital_allocation.csv")

    for df in [cf_df, pl_df, bs_df, cap_alloc]:
        df["year_int"] = pd.to_numeric(
            df["year"].astype(str).str.extract(r"(\d{4})")[0], errors="coerce"
        )

    results = []
    distress_alerts = []
    pattern_changes = []

    for comp_id in comp_df["id"]:
        comp_cf = cf_df[cf_df["company_id"] == comp_id].sort_values("year_int")
        comp_pl = pl_df[pl_df["company_id"] == comp_id].sort_values("year_int")
        comp_bs = bs_df[bs_df["company_id"] == comp_id].sort_values("year_int")
        comp_sec = sec_df[sec_df["company_id"] == comp_id]
        comp_cap = cap_alloc[cap_alloc["company_id"] == comp_id].sort_values("year_int")

        sector = comp_sec.iloc[0]["broad_sector"] if not comp_sec.empty else ""

        # Allow companies with missing data to be added as NaNs instead of skipping
        # to ensure all 92 rows are present.
        cfo_list = []
        capex_intensity_list = []

        # Merge latest 5 years
        latest_years = comp_cf["year_int"].tail(5).tolist()

        for y in latest_years:
            cf_row = comp_cf[comp_cf["year_int"] == y]
            pl_row = comp_pl[comp_pl["year_int"] == y]
            if not cf_row.empty and not pl_row.empty:
                cfo = cf_row.iloc[0].get("operating_activity", 0)
                pat = pl_row.iloc[0].get("net_profit", 0)
                cfi = cf_row.iloc[0].get("investing_activity", 0)
                sales = pl_row.iloc[0].get("sales", 0)

                if pd.notna(cfo) and pd.notna(pat):
                    cfo_list.append((cfo, pat))
                if pd.notna(cfi) and pd.notna(sales) and sales > 0:
                    capex_intensity_list.append(abs(cfi) / sales * 100)

        # 1. CFO Quality Score
        cfo_quality_score = np.nan
        cfo_quality_label = "Unknown"
        if cfo_list:
            total_cfo = sum(x[0] for x in cfo_list)
            total_pat = sum(x[1] for x in cfo_list)
            if total_pat > 0:
                cfo_quality_score = total_cfo / total_pat
            elif total_pat <= 0 and total_cfo > 0:
                cfo_quality_score = 2.0  # exceptional case
            else:
                cfo_quality_score = -1.0

            if cfo_quality_score > 1.0:
                cfo_quality_label = "High Quality"
            elif 0.5 <= cfo_quality_score <= 1.0:
                cfo_quality_label = "Moderate"
            else:
                cfo_quality_label = "Accrual Risk"

        # 2. CapEx Intensity
        capex_intensity_pct = np.nan
        capex_label = "Unknown"
        if capex_intensity_list:
            capex_intensity_pct = np.mean(capex_intensity_list)
            if capex_intensity_pct < 3:
                capex_label = "Asset Light"
            elif 3 <= capex_intensity_pct <= 8:
                capex_label = "Moderate"
            else:
                capex_label = "Capital Intensive"

        # 3. Distress Signal
        distress_flag = 0
        if not comp_cf.empty:
            latest_cf = comp_cf.iloc[-1]
            cfo = latest_cf.get("operating_activity", 0)
            cff = latest_cf.get("financing_activity", 0)
            distress_flag = 1 if (cfo < 0 and cff > 0) else 0

            if distress_flag and not comp_pl.empty:
                pat = comp_pl.iloc[-1].get("net_profit", 0)
                distress_alerts.append(
                    {
                        "company_id": comp_id,
                        "cfo_value": cfo,
                        "cff_value": cff,
                        "net_profit": pat,
                    }
                )

        # 4. Deleveraging flag
        deleveraging_flag = 0
        if not comp_cf.empty:
            cff = comp_cf.iloc[-1].get("financing_activity", 0)
            if cff < 0 and len(comp_bs) >= 2:
                b_curr = comp_bs.iloc[-1].get("borrowings", 0)
                b_prev = comp_bs.iloc[-2].get("borrowings", 0)
                if b_curr < b_prev:
                    deleveraging_flag = 1

        # Capital Allocation Pattern
        latest_pattern = "Unknown"
        if not comp_cap.empty:
            latest_pattern = comp_cap.iloc[-1].get("pattern_label", "Unknown")
            if len(comp_cap) >= 2:
                prev_pattern = comp_cap.iloc[-2].get("pattern_label", "Unknown")
                if latest_pattern != prev_pattern:
                    pattern_changes.append(
                        {
                            "company_id": comp_id,
                            "previous_pattern": prev_pattern,
                            "latest_pattern": latest_pattern,
                            "year": comp_cap.iloc[-1]["year"],
                        }
                    )

        fcf_cagr_5yr = np.nan
        fcf_conversion_pct = np.nan

        results.append(
            {
                "company_id": comp_id,
                "sector": sector,
                "cfo_quality_score": (
                    round(cfo_quality_score, 2)
                    if pd.notna(cfo_quality_score)
                    else np.nan
                ),
                "cfo_quality_label": cfo_quality_label,
                "capex_intensity_pct": (
                    round(capex_intensity_pct, 2)
                    if pd.notna(capex_intensity_pct)
                    else np.nan
                ),
                "capex_label": capex_label,
                "fcf_cagr_5yr": fcf_cagr_5yr,
                "fcf_conversion_pct": fcf_conversion_pct,
                "distress_flag": distress_flag,
                "deleveraging_flag": deleveraging_flag,
                "capital_allocation_label": latest_pattern,
            }
        )

    os.makedirs("output", exist_ok=True)

    # Save intelligence
    res_df = pd.DataFrame(results)
    res_df.to_excel("output/cashflow_intelligence.xlsx", index=False)
    print(f"Generated output/cashflow_intelligence.xlsx with {len(res_df)} records.")

    # Save distress alerts
    da_df = pd.DataFrame(distress_alerts)
    if not da_df.empty:
        da_df.to_csv("output/distress_alerts.csv", index=False)
        print(f"Flagged {len(da_df)} companies for distress signal.")
    else:
        print("No companies triggered distress signal.")
        da_df.to_csv("output/distress_alerts.csv", index=False)

    # Save pattern changes
    pc_df = pd.DataFrame(pattern_changes)
    pc_df.to_csv("output/pattern_changes.csv", index=False)
    print(
        f"Generated output/pattern_changes.csv with {len(pc_df)} YoY pattern changes."
    )


if __name__ == "__main__":
    run_cashflow_kpis()
