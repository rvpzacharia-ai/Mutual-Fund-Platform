import pandas as pd
import re
import os
import sqlite3


def run_parser():
    print("Running NLP Analysis Text Parser...")
    df = pd.read_excel("data/raw/analysis.xlsx", header=1)

    target_fields = [
        "compounded_sales_growth",
        "compounded_profit_growth",
        "stock_price_cagr",
        "roe",
    ]

    parsed_data = []
    failures = []

    # regex pattern to match '10 Years: 21%' or similar
    pattern = re.compile(r"(\d+)\s*[Yy]ears?:?\s*(-?[\d.]+)%")

    for idx, row in df.iterrows():
        comp_id = row["company_id"]

        for field in target_fields:
            if field in df.columns:
                text = str(row[field])
                if text == "nan" or text.strip() == "":
                    continue

                # Check for matches
                matches = pattern.findall(text)

                if matches:
                    for m in matches:
                        period = int(m[0])
                        val = float(m[1])
                        parsed_data.append(
                            {
                                "company_id": comp_id,
                                "metric_type": field,
                                "period_years": period,
                                "value_pct": val,
                            }
                        )
                else:
                    failures.append(
                        {"company_id": comp_id, "metric_type": field, "text": text}
                    )

    parsed_df = pd.DataFrame(parsed_data)
    failures_df = pd.DataFrame(failures)

    os.makedirs("output", exist_ok=True)

    parsed_df.to_csv("output/analysis_parsed.csv", index=False)
    if not failures_df.empty:
        failures_df.to_csv("output/parse_failures.csv", index=False)
        print(f"Logged {len(failures_df)} parse failures to output/parse_failures.csv")
    else:
        print("No parse failures.")

    print(f"Successfully parsed {len(parsed_df)} records.")

    # Cross-validate
    conn = sqlite3.connect("db/nifty100.db")
    ratios = pd.read_sql_query("SELECT * FROM financial_ratios", conn)
    conn.close()

    # For simplification, we just check 5 year values
    ratios["year_int"] = pd.to_numeric(ratios["year"], errors="coerce")
    latest = ratios.sort_values("year_int").drop_duplicates("company_id", keep="last")

    divergence = []

    # mapping from analysis.xlsx metric to ratio column
    mapping = {
        "compounded_sales_growth": "revenue_cagr_5yr",
        "compounded_profit_growth": "pat_cagr_5yr",
    }

    for _, row in parsed_df.iterrows():
        if row["period_years"] == 5 and row["metric_type"] in mapping:
            ratio_col = mapping[row["metric_type"]]
            comp_id = row["company_id"]
            val = row["value_pct"]

            latest_row = latest[latest["company_id"] == comp_id]
            if not latest_row.empty:
                computed = latest_row.iloc[0].get(ratio_col)
                if pd.notna(computed):
                    # Check divergence > 5% (meaning absolute difference > 5, or percentage error > 5%?)
                    # Usually divergence > 5% means absolute difference > 5 percentage points
                    if abs(computed - val) > 5.0:
                        divergence.append(
                            {
                                "company_id": comp_id,
                                "metric": row["metric_type"],
                                "parsed_val": val,
                                "computed_val": computed,
                                "diff": abs(computed - val),
                            }
                        )

    if divergence:
        div_df = pd.DataFrame(divergence)
        div_df.to_csv("output/cagr_divergence.csv", index=False)
        print(
            f"Found {len(div_df)} divergences > 5%, saved to output/cagr_divergence.csv"
        )


if __name__ == "__main__":
    run_parser()
