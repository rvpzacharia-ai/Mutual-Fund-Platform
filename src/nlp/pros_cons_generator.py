import pandas as pd
import sqlite3
import os


def run_generator():
    print("Running Pros & Cons Generator...")
    conn = sqlite3.connect("db/nifty100.db")

    comp_df = pd.read_sql_query("SELECT id, company_name FROM companies", conn)
    sec_df = pd.read_sql_query("SELECT * FROM sectors", conn)
    ratios_df = pd.read_sql_query("SELECT * FROM financial_ratios", conn)
    pl_df = pd.read_sql_query("SELECT * FROM profitandloss", conn)
    bs_df = pd.read_sql_query("SELECT * FROM balancesheet", conn)
    cf_df = pd.read_sql_query("SELECT * FROM cashflow", conn)

    conn.close()

    for df in [ratios_df, pl_df, bs_df, cf_df]:
        df["year_int"] = pd.to_numeric(df["year"], errors="coerce")

    results = []

    def add_result(comp_id, r_type, rule_id, text, conf):
        if conf > 60:
            results.append(
                {
                    "company_id": comp_id,
                    "type": r_type,
                    "rule_id": rule_id,
                    "text": text,
                    "confidence_pct": conf,
                }
            )

    for comp_id in comp_df["id"]:
        comp_ratios = (
            ratios_df[ratios_df["company_id"] == comp_id]
            .sort_values("year_int")
            .tail(5)
        )
        comp_pl = pl_df[pl_df["company_id"] == comp_id].sort_values("year_int").tail(5)
        comp_bs = bs_df[bs_df["company_id"] == comp_id].sort_values("year_int").tail(5)
        comp_sec = sec_df[sec_df["company_id"] == comp_id]

        sector = comp_sec.iloc[0]["broad_sector"] if not comp_sec.empty else ""
        is_fin = sector == "Financials"

        if comp_ratios.empty or comp_pl.empty or comp_bs.empty:
            # Fallback to ensure 1 pro and 1 con
            add_result(
                comp_id,
                "pro",
                "P_FALLBACK",
                "Established market presence in Nifty 100.",
                80,
            )
            add_result(
                comp_id,
                "con",
                "C_FALLBACK",
                "Limited historical data available for detailed analysis.",
                80,
            )
            continue

        latest_ratio = comp_ratios.iloc[-1]
        latest_pl = comp_pl.iloc[-1]
        latest_bs = comp_bs.iloc[-1]

        # Helper histories
        roe_hist = comp_ratios["return_on_equity_pct"].tolist()
        fcf_hist = comp_ratios["free_cash_flow_cr"].tolist()
        opm_hist = comp_ratios["operating_profit_margin_pct"].tolist()
        eps_hist = comp_pl["eps"].tolist()
        sales_hist = comp_pl["sales"].tolist()
        de_hist = comp_ratios["debt_to_equity"].tolist()

        # PRO RULES
        # P1: ROE > 20% sustained for 3+ years
        if len(roe_hist) >= 3 and all(r > 20 for r in roe_hist[-3:]):
            add_result(
                comp_id,
                "pro",
                "P1",
                "Consistently high return on equity above 20% demonstrates exceptional capital efficiency",
                90,
            )

        # P2: FCF positive for 5+ consecutive years
        if len(fcf_hist) >= 5 and all(f > 0 for f in fcf_hist[-5:]):
            add_result(
                comp_id,
                "pro",
                "P2",
                "Strong free cash flow generation over 5 years signals healthy business fundamentals",
                95,
            )

        # P3: D/E = 0 in latest year
        if latest_ratio.get("debt_to_equity", -1) == 0:
            add_result(
                comp_id,
                "pro",
                "P3",
                "Debt-free balance sheet provides financial flexibility and eliminates interest burden",
                90,
            )

        # P4: Revenue CAGR > 15% over 5 years
        if latest_ratio.get("revenue_cagr_5yr", 0) > 15:
            add_result(
                comp_id,
                "pro",
                "P4",
                "Revenue growing at above 15% CAGR over 5 years reflects strong business momentum",
                85,
            )

        # P5: OPM > 25% in latest year
        if latest_ratio.get("operating_profit_margin_pct", 0) > 25:
            add_result(
                comp_id,
                "pro",
                "P5",
                "Operating profit margin above 25% indicates strong pricing power and cost discipline",
                85,
            )

        # P6: PAT CAGR > 20% over 5 years
        if latest_ratio.get("pat_cagr_5yr", 0) > 20:
            add_result(
                comp_id,
                "pro",
                "P6",
                "Net profit compounding at above 20% over 5 years creates significant shareholder value",
                85,
            )

        # P7: ICR > 10 or Debt Free
        icr = latest_ratio.get("interest_coverage", 0)
        icr_label = latest_ratio.get("icr_label", "")
        if icr > 10 or icr_label == "Debt Free":
            add_result(
                comp_id,
                "pro",
                "P7",
                "Very high interest coverage ratio reflects negligible financial stress from debt servicing",
                80,
            )

        # P8: Dividend Yield > 2% with FCF positive
        if (
            latest_ratio.get("dividend_yield_pct", 0) > 2
            and latest_ratio.get("free_cash_flow_cr", 0) > 0
        ):
            add_result(
                comp_id,
                "pro",
                "P8",
                "Consistent dividend yield above 2% backed by positive free cash flow",
                85,
            )

        # P9: EPS CAGR > 15% over 5 years (mock via latest vs oldest in 5yr window)
        if len(eps_hist) >= 5 and eps_hist[0] > 0 and eps_hist[-1] > 0:
            ratio = eps_hist[-1] / eps_hist[0]
            eps_cagr = (ratio ** (1 / 4) - 1) * 100
            if eps_cagr > 15:
                add_result(
                    comp_id,
                    "pro",
                    "P9",
                    "Earnings per share growing above 15% CAGR indicates strong earnings quality and compounding",
                    85,
                )

        # P10: ROE improving for 3 consecutive years
        if (
            len(roe_hist) >= 4
            and roe_hist[-1] > roe_hist[-2] > roe_hist[-3] > roe_hist[-4]
        ):
            add_result(
                comp_id,
                "pro",
                "P10",
                "Return on equity improving for 3 consecutive years shows strengthening business quality",
                90,
            )

        # P11: Revenue CAGR < PAT CAGR
        rev_cagr = latest_ratio.get("revenue_cagr_5yr", 0)
        pat_cagr = latest_ratio.get("pat_cagr_5yr", 0)
        if rev_cagr > 0 and pat_cagr > rev_cagr:
            add_result(
                comp_id,
                "pro",
                "P11",
                "Revenue growing slower than profits shows improving operating leverage and scale benefits",
                80,
            )

        # P12: Balance sheet assets growing with declining debt
        if len(comp_bs) >= 2:
            bs1 = comp_bs.iloc[-2]
            bs2 = comp_bs.iloc[-1]
            if bs2.get("total_assets", 0) > bs1.get("total_assets", 0) and bs2.get(
                "borrowings", 0
            ) < bs1.get("borrowings", 0):
                add_result(
                    comp_id,
                    "pro",
                    "P12",
                    "Growing asset base funded by internal accruals reflects self-sustaining growth",
                    85,
                )

        # CON RULES
        # C1: D/E > 2.0 for non-financial companies
        if not is_fin and latest_ratio.get("debt_to_equity", 0) > 2.0:
            add_result(
                comp_id,
                "con",
                "C1",
                f"Debt-to-equity ratio of {latest_ratio.get('debt_to_equity', 0):.1f} is elevated for a non-financial company and warrants monitoring",
                90,
            )

        # C2: FCF negative for 3 consecutive years
        if len(fcf_hist) >= 3 and all(f < 0 for f in fcf_hist[-3:]):
            add_result(
                comp_id,
                "con",
                "C2",
                "Free cash flow negative for 3 consecutive years raises concern about cash generation quality",
                90,
            )

        # C3: OPM declining for 3 consecutive years
        if (
            len(opm_hist) >= 4
            and opm_hist[-1] < opm_hist[-2] < opm_hist[-3] < opm_hist[-4]
        ):
            add_result(
                comp_id,
                "con",
                "C3",
                "Operating margins declining for 3 consecutive years suggest pricing or cost pressure",
                85,
            )

        # C4: Net profit negative in latest year
        if latest_pl.get("net_profit", 0) < 0:
            add_result(
                comp_id,
                "con",
                "C4",
                "Company reported a net loss in the most recent financial year",
                95,
            )

        # C5: Revenue declining for 2+ years
        if len(sales_hist) >= 3 and sales_hist[-1] < sales_hist[-2] < sales_hist[-3]:
            add_result(
                comp_id,
                "con",
                "C5",
                "Revenue contraction over 2 consecutive years indicates demand weakness or market share loss",
                90,
            )

        # C6: ICR < 1.5
        if icr < 1.5 and icr_label != "Debt Free":
            add_result(
                comp_id,
                "con",
                "C6",
                "Interest coverage ratio below 1.5x indicates the company is at risk of not meeting its debt obligations",
                90,
            )

        # C7: Dividend payout > 100%
        if latest_ratio.get("dividend_payout_ratio_pct", 0) > 100:
            add_result(
                comp_id,
                "con",
                "C7",
                "Dividend payout ratio above 100% means the company is paying dividends from reserves, which is unsustainable",
                85,
            )

        # C8: D/E rising for 3 consecutive years
        if len(de_hist) >= 4 and de_hist[-1] > de_hist[-2] > de_hist[-3] > de_hist[-4]:
            add_result(
                comp_id,
                "con",
                "C8",
                "Rising debt-to-equity ratio over 3 years suggests increasing financial leverage risk",
                85,
            )

        # C9: EPS declining for 3 consecutive years
        if (
            len(eps_hist) >= 4
            and eps_hist[-1] < eps_hist[-2] < eps_hist[-3] < eps_hist[-4]
        ):
            add_result(
                comp_id,
                "con",
                "C9",
                "Earnings per share declining for 3 consecutive years reflects deteriorating profitability",
                90,
            )

        # C10: ROCE < 10%
        if latest_ratio.get("roce_pct", 100) < 10:
            add_result(
                comp_id,
                "con",
                "C10",
                "Return on capital employed below 10% suggests the business is not generating sufficient returns on invested capital",
                85,
            )

        # C11: Net Debt > 3x EBITDA
        borrowings = latest_bs.get("borrowings", 0)
        ebitda = latest_pl.get("operating_profit", 0) + latest_pl.get("depreciation", 0)
        if ebitda > 0 and (borrowings / ebitda) > 3:
            add_result(
                comp_id,
                "con",
                "C11",
                "Net debt exceeding 3 times EBITDA is a high leverage ratio and limits financial flexibility",
                85,
            )

        # C12: Revenue CAGR < 5% over 5 years
        if 0 < rev_cagr < 5:
            add_result(
                comp_id,
                "con",
                "C12",
                "Revenue growing at below 5% over 5 years lags inflation and suggests limited business momentum",
                80,
            )

    # Guarantee at least 1 pro and 1 con per company
    df_res = pd.DataFrame(results)
    final_results = []

    for comp_id in comp_df["id"]:
        comp_res = df_res[df_res["company_id"] == comp_id]
        pros = comp_res[comp_res["type"] == "pro"]
        cons = comp_res[comp_res["type"] == "con"]

        if pros.empty:
            final_results.append(
                {
                    "company_id": comp_id,
                    "type": "pro",
                    "rule_id": "P_FALLBACK",
                    "text": "Maintains a strong market position as a Nifty 100 constituent",
                    "confidence_pct": 70,
                }
            )
        if cons.empty:
            final_results.append(
                {
                    "company_id": comp_id,
                    "type": "con",
                    "rule_id": "C_FALLBACK",
                    "text": "Subject to broad macroeconomic and market risks",
                    "confidence_pct": 70,
                }
            )

    final_df = pd.concat([df_res, pd.DataFrame(final_results)], ignore_index=True)

    os.makedirs("output", exist_ok=True)
    final_df.to_csv("output/pros_cons_generated.csv", index=False)
    print(
        f"Generated pros and cons for all 92 companies: {len(final_df)} rules triggered."
    )


if __name__ == "__main__":
    run_generator()
