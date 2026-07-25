# 📈 Nifty 100 Analytics Platform

[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.139.2-009688.svg?logo=fastapi)](https://fastapi.tiangolo.com/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.59.2-FF4B4B.svg?logo=streamlit)](https://streamlit.io/)
[![Pytest](https://img.shields.io/badge/Tests-Passing-brightgreen.svg)](https://docs.pytest.org/en/stable/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

An end-to-end, full-stack financial analytics platform designed to process, analyze, and visualize data for the **Nifty 100** companies. This project encompasses an automated ETL pipeline, robust financial KPI computation, an interactive Streamlit dashboard, a FastAPI backend, and automated PDF report generation.

---

## ✨ Key Features

- **Automated ETL Pipeline**: Ingests raw Excel data, normalizes formats, validates data quality, and populates a centralized SQLite database.
- **Advanced Financial Analytics**: Computes critical KPIs (ROE, ROCE, CAGR, Debt/Equity) and performs peer percentile rankings and KMeans clustering on capital allocation strategies.
- **Interactive Streamlit Dashboard (8 Screens)**:
  - **01. Home**: Summary KPIs, sector distribution, and top 5 companies by quality score.
  - **02. Profile**: Search any ticker to view its profile, 10-year financials, and AI-generated pros/cons.
  - **03. Screener**: Filter the Nifty 100 using 10 metric sliders and 6 pre-configured presets (e.g., Quality, Value, Dividend).
  - **04. Peers**: Select a peer group and analyze a company's performance against group averages via interactive radar charts.
  - **05. Trends**: Plot up to 3 financial metrics side-by-side on a multi-axis line chart over a 10-year period.
  - **06. Sectors**: Analyze industry health with an interactive Revenue vs ROE bubble chart scaled by Market Cap.
  - **07. Capital**: Visualize how the Nifty 100 clusters around capital allocation strategies (e.g., Growth, Debt Reduction) using a Treemap.
  - **08. Reports**: Access BSE PDF links to the 10-year historical annual reports for any selected company.
- **Automated PDF Reporting**: Automatically generates visually stunning company tearsheets, comprehensive sector reports, and a portfolio summary PDF.
- **RESTful API**: A blazing fast FastAPI backend exposing 16 endpoints for programmatic access to the analytics engine.

---

## 🏗️ Technology Stack

- **Backend & API**: Python, FastAPI, Uvicorn
- **Data Engineering & Analytics**: Pandas, NumPy, SQLite, Scikit-Learn
- **Frontend / UI**: Streamlit, Plotly
- **Reporting**: ReportLab
- **Testing & QA**: Pytest

---

## 🚀 Getting Started

### 1. Prerequisites
Ensure you have Python 3.11+ installed. Create and activate a virtual environment:
```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Quick Start (Makefile Commands)

The project includes a `Makefile` to quickly run core tasks. (Note: On Windows, use a tool that supports `make`, or run the underlying Python commands).

- **Load Data** (Extract raw Excel data into SQLite):
  ```bash
  make load
  ```
- **Compute Ratios** (Generate all financial KPIs & metrics):
  ```bash
  make ratios
  ```
- **Run Tests** (Execute the pytest suite to ensure data & logic integrity):
  ```bash
  make test
  ```
- **Generate Reports** (Build PDF tearsheets and sector/portfolio summaries):
  ```bash
  make report
  ```
- **Launch Dashboard** (Start the Streamlit UI on `localhost:8501`):
  ```bash
  make dashboard
  ```
- **Launch API** (Start the FastAPI server on `localhost:8000`):
  ```bash
  make api
  ```
- **Clean Workspace** (Remove caches and temporary files):
  ```bash
  make clean
  ```

---

## 📂 Project Structure

```text
nifty100_project/
├── config/              # Configuration files (e.g., screener_config.yaml)
├── data/                # Raw Excel sources and SQLite database
├── docs/                # Project documentation and guides
├── notebooks/           # Exploratory SQL queries and Jupyter notebooks
├── output/              # Generated CSVs, Excel exports, and audit logs
├── reports/             # Generated PDF reports and radar charts
│   ├── portfolio/
│   ├── radar_charts/
│   ├── sector/
│   └── tearsheets/
├── src/                 # Core Source Code
│   ├── analytics/       # KPI engines, clustering, valuation, and peer analysis
│   ├── api/             # FastAPI application and routers
│   ├── dashboard/       # Streamlit multi-page app and UI components
│   ├── etl/             # Data loaders, normalizers, and DB rebuild scripts
│   ├── nlp/             # Text parsers and AI summary generators
│   ├── reports/         # PDF generation scripts (ReportLab)
│   └── screener/        # Stock screener engine
├── tests/               # Pytest suite (Data Quality, ETL, KPIs, API endpoints)
├── Makefile             # Command runner
└── README.md            # This file
```

---

## 📊 Important Data Rules
- All monetary values are processed and stored in **INR Crore**.
- Simulated datasets (such as `stock_prices` and `market_cap`) are explicitly labeled as **SIMULATED** in the dashboard and PDF reports.
- The **Financials** sector is automatically skipped when applying Debt-to-Equity screener filters to maintain accurate metric scaling.

---

## 🤝 Contributing
1. Fork the project.
2. Create your feature branch (`git checkout -b feature/AmazingFeature`).
3. Ensure all tests pass (`make test`). **Zero test failures are mandatory.**
4. Commit your changes (`git commit -m 'Add some AmazingFeature'`).
5. Push to the branch (`git push origin feature/AmazingFeature`).
6. Open a Pull Request.

---

*Built with ❤️ for Financial Analytics.*
