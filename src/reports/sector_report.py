import os
import sqlite3
import pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle


def build_sector_reports():
    print("Generating Sector Reports...")
    os.makedirs("reports/sector", exist_ok=True)

    conn = sqlite3.connect("db/nifty100.db")
    comp_df = pd.read_sql_query("SELECT id, company_name FROM companies", conn)
    sec_df = pd.read_sql_query("SELECT * FROM sectors", conn)
    ratios_df = pd.read_sql_query("SELECT * FROM financial_ratios", conn)
    conn.close()

    ratios_df["year_int"] = pd.to_numeric(
        ratios_df["year"].astype(str).str.extract(r"(\d{4})")[0], errors="coerce"
    )
    latest_ratios = ratios_df.sort_values("year_int").drop_duplicates(
        "company_id", keep="last"
    )

    merged = pd.merge(sec_df, latest_ratios, on="company_id", how="inner")
    merged = pd.merge(merged, comp_df, left_on="company_id", right_on="id", how="left")

    sectors = merged["broad_sector"].unique()

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        name="SectorTitle",
        parent=styles["Heading1"],
        textColor=colors.whitesmoke,
        backColor=colors.darkgreen,
        alignment=1,
        spaceAfter=20,
        padding=10,
    )

    for s in sectors:
        s_name = str(s).replace("/", "_").replace(" ", "_")
        s_data = merged[merged["broad_sector"] == s]

        doc = SimpleDocTemplate(f"reports/sector/{s_name}_report.pdf", pagesize=A4)
        elements = []

        elements.append(Paragraph(f"<b>Sector Report: {s}</b>", title_style))
        elements.append(
            Paragraph(f"Number of Companies: {len(s_data)}", styles["Normal"])
        )
        elements.append(Spacer(1, 0.2 * inch))

        # Medians
        med_roe = s_data["return_on_equity_pct"].median()
        med_roce = s_data["roce_pct"].median()
        med_de = s_data["debt_to_equity"].median()
        med_icr = s_data["interest_coverage"].median()

        med_data = [
            ["Median ROE %", "Median ROCE %", "Median D/E", "Median ICR"],
            [
                f"{med_roe:.2f}" if pd.notna(med_roe) else "N/A",
                f"{med_roce:.2f}" if pd.notna(med_roce) else "N/A",
                f"{med_de:.2f}" if pd.notna(med_de) else "N/A",
                f"{med_icr:.2f}" if pd.notna(med_icr) else "N/A",
            ],
        ]

        t = Table(med_data, colWidths=[1.5 * inch] * 4)
        t.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.black),
                ]
            )
        )
        elements.append(t)

        elements.append(Spacer(1, 0.4 * inch))

        elements.append(Paragraph("<b>Constituent Companies</b>", styles["Heading2"]))

        # Company list Table
        headers = [
            "Company",
            "ROE %",
            "ROCE %",
            "D/E",
            "ICR",
            "EPS",
            "CFO (Cr)",
            "Rev CAGR",
        ]
        row_data = [headers]
        for _, row in s_data.iterrows():
            row_data.append(
                [
                    Paragraph(str(row["company_name"]), styles["Normal"]),
                    (
                        f"{row.get('return_on_equity_pct', 'N/A'):.1f}"
                        if pd.notna(row.get("return_on_equity_pct"))
                        else "N/A"
                    ),
                    (
                        f"{row.get('roce_pct', 'N/A'):.1f}"
                        if pd.notna(row.get("roce_pct"))
                        else "N/A"
                    ),
                    (
                        f"{row.get('debt_to_equity', 'N/A'):.2f}"
                        if pd.notna(row.get("debt_to_equity"))
                        else "N/A"
                    ),
                    (
                        f"{row.get('interest_coverage', 'N/A'):.2f}"
                        if pd.notna(row.get("interest_coverage"))
                        else "N/A"
                    ),
                    (
                        f"{row.get('earnings_per_share', 'N/A'):.1f}"
                        if pd.notna(row.get("earnings_per_share"))
                        else "N/A"
                    ),
                    (
                        f"{row.get('cash_from_operations_cr', 'N/A'):.0f}"
                        if pd.notna(row.get("cash_from_operations_cr"))
                        else "N/A"
                    ),
                    (
                        f"{row.get('revenue_cagr_5yr', 'N/A'):.1f}"
                        if pd.notna(row.get("revenue_cagr_5yr"))
                        else "N/A"
                    ),
                ]
            )

        ct = Table(
            row_data,
            colWidths=[
                1.8 * inch,
                0.8 * inch,
                0.6 * inch,
                0.6 * inch,
                0.7 * inch,
                0.6 * inch,
                0.6 * inch,
                0.8 * inch,
            ],
        )
        ct.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.black),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("GRID", (0, 0), (-1, -1), 0.25, colors.black),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                ]
            )
        )
        elements.append(ct)

        doc.build(elements)
        print(f"Generated {s_name}_report.pdf")


if __name__ == "__main__":
    build_sector_reports()
