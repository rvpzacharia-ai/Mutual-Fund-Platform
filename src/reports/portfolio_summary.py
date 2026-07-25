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
    PageBreak,
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle


def build_portfolio_summary():
    print("Generating Portfolio Summary Report...")
    os.makedirs("reports/portfolio", exist_ok=True)

    conn = sqlite3.connect("db/nifty100.db")
    comp_df = pd.read_sql_query(
        "SELECT id, company_name FROM companies", conn
    ).sort_values("id")
    sec_df = pd.read_sql_query("SELECT * FROM sectors", conn)
    ratios_df = pd.read_sql_query("SELECT * FROM financial_ratios", conn)
    conn.close()

    ratios_df["year_int"] = pd.to_numeric(
        ratios_df["year"].astype(str).str.extract(r"(\d{4})")[0], errors="coerce"
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        name="CompanyTitle",
        parent=styles["Heading1"],
        textColor=colors.whitesmoke,
        backColor=colors.darkblue,
        alignment=1,
        spaceAfter=20,
        padding=10,
    )

    doc = SimpleDocTemplate("reports/portfolio/portfolio_summary.pdf", pagesize=A4)
    elements = []

    for _, comp in comp_df.iterrows():
        comp_id = comp["id"]
        c_name = comp["company_name"]

        c_sec = sec_df[sec_df["company_id"] == comp_id]
        sector = c_sec.iloc[0]["broad_sector"] if not c_sec.empty else "Unknown"

        c_ratios = ratios_df[ratios_df["company_id"] == comp_id].sort_values("year_int")

        elements.append(Paragraph(f"<b>{c_name} ({comp_id})</b>", title_style))
        elements.append(Paragraph(f"<b>Sector:</b> {sector}", styles["Heading3"]))
        elements.append(Spacer(1, 0.2 * inch))

        if len(c_ratios) < 2:
            elements.append(
                Paragraph("Insufficient data for trend analysis.", styles["Normal"])
            )
            elements.append(PageBreak())
            continue

        r_curr = c_ratios.iloc[-1]
        r_prev = c_ratios.iloc[-2]

        def get_trend(curr, prev):
            if pd.isna(curr) or pd.isna(prev) or prev == 0:
                return "N/A"
            diff = (curr - prev) / abs(prev) * 100
            if diff > 2:
                return "↑"
            elif diff < -2:
                return "↓"
            else:
                return "→"

        metrics = [
            ("ROE %", "return_on_equity_pct"),
            ("ROCE %", "roce_pct"),
            ("D/E Ratio", "debt_to_equity"),
            ("Interest Coverage", "interest_coverage"),
            ("Dividend Yield %", "dividend_yield_pct"),
            ("Cash From Ops (Cr)", "cash_from_operations_cr"),
        ]

        data = [["KPI", "Value", "Trend"]]
        for name, col in metrics:
            val = r_curr.get(col, np.nan)
            if pd.notna(val):
                if name in [
                    "ROE %",
                    "ROCE %",
                    "Dividend Yield %",
                    "D/E Ratio",
                    "Interest Coverage",
                ]:
                    val_str = f"{val:.2f}"
                else:
                    val_str = f"{val:.0f}"
            else:
                val_str = "N/A"

            trend = get_trend(val, r_prev.get(col, np.nan))
            data.append([name, val_str, trend])

        t = Table(data, colWidths=[2.5 * inch, 1.5 * inch, 1.5 * inch])
        t.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.black),
                    ("FONTSIZE", (0, 0), (-1, -1), 12),
                ]
            )
        )

        elements.append(t)
        elements.append(PageBreak())

    doc.build(elements)
    print("Successfully generated portfolio_summary.pdf")


if __name__ == "__main__":
    import numpy as np

    build_portfolio_summary()
