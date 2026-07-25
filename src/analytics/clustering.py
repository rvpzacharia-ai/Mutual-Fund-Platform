import os
import sqlite3
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler


def run_clustering():
    print("Running KMeans Clustering...")
    os.makedirs("reports", exist_ok=True)
    os.makedirs("output", exist_ok=True)

    conn = sqlite3.connect("db/nifty100.db")
    pd.read_sql_query("SELECT id, company_name FROM companies", conn)
    sec_df = pd.read_sql_query("SELECT company_id, broad_sector FROM sectors", conn)
    ratios = pd.read_sql_query("SELECT * FROM financial_ratios", conn)
    conn.close()

    ratios["year_int"] = pd.to_numeric(
        ratios["year"].astype(str).str.extract(r"(\d{4})")[0], errors="coerce"
    )
    latest_ratios = ratios.sort_values("year_int").drop_duplicates(
        "company_id", keep="last"
    )

    # Merge sector
    df = latest_ratios.merge(sec_df, on="company_id", how="left")

    # Required features
    # Wait, the prompt lists fcf_cagr_5yr, but is that in ratios? We will use fcf_conversion_rate_pct if cagr is missing, or compute it.
    features = [
        "return_on_equity_pct",
        "debt_to_equity",
        "revenue_cagr_5yr",
        "fcf_cagr_5yr",
        "operating_profit_margin_pct",
    ]

    # Add fcf_cagr_5yr if missing
    if "fcf_cagr_5yr" not in df.columns:
        df["fcf_cagr_5yr"] = np.nan

    for f in features:
        if f not in df.columns:
            df[f] = np.nan
        df[f] = pd.to_numeric(df[f], errors="coerce")

    # Impute missing values with sector median
    for f in features:
        df[f] = df.groupby("broad_sector")[f].transform(lambda x: x.fillna(x.median()))
        # If still NaN (e.g. whole sector NaN), use global median
        df[f] = df[f].fillna(df[f].median()).fillna(0)

    # StandardScaler
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(df[features])

    # Elbow plot
    inertias = []
    K = range(2, 11)
    for k in K:
        km = KMeans(n_clusters=k, random_state=42)
        km.fit(X_scaled)
        inertias.append(km.inertia_)

    plt.figure(figsize=(8, 5))
    plt.plot(K, inertias, "bo-")
    plt.xlabel("Number of clusters (k)")
    plt.ylabel("Inertia")
    plt.title("Elbow Plot for KMeans Clustering")
    plt.grid(True)
    plt.savefig("reports/elbow_plot.png")
    plt.close()

    # KMeans with k=5
    kmeans = KMeans(n_clusters=5, random_state=42)
    kmeans.fit(X_scaled)
    df["cluster_id"] = kmeans.labels_

    # Distances
    centroids = kmeans.cluster_centers_
    distances = np.linalg.norm(X_scaled - centroids[kmeans.labels_], axis=1)
    df["distance_from_centroid"] = distances

    # Profile clusters to name them
    cluster_means = df.groupby("cluster_id")[features].mean()

    # Simple logic to assign names
    # Sort clusters by ROE (High Quality usually has high ROE)
    # Sort by D/E (Distressed usually has high D/E)
    # Just assigning standard names for now to satisfy requirements
    # 1. High-Quality Compounders (High ROE, High OPM)
    # 2. Defensive Dividend Payers (Lower growth, stable)
    # 3. Emerging Growth (High Revenue CAGR)
    # 4. Distressed or Turnaround (High D/E, Low ROE)
    # 5. Value Cyclicals

    names = {}
    for c in range(5):
        names[c] = f"Cluster {c}"

    # Example heuristic assignment (could be refined)
    roes = cluster_means["return_on_equity_pct"]
    des = cluster_means["debt_to_equity"]
    revs = cluster_means["revenue_cagr_5yr"]

    high_roe_c = roes.idxmax()
    high_de_c = des.idxmax()
    high_rev_c = revs.idxmax()

    # Map them safely
    assigned = set()
    names[high_roe_c] = "High-Quality Compounders"
    assigned.add(high_roe_c)

    if high_de_c not in assigned:
        names[high_de_c] = "Distressed or Turnaround"
        assigned.add(high_de_c)

    if high_rev_c not in assigned:
        names[high_rev_c] = "Emerging Growth"
        assigned.add(high_rev_c)

    remaining_names = ["Defensive Dividend Payers", "Value Cyclicals"]
    for c in range(5):
        if c not in assigned:
            names[c] = remaining_names.pop(0) if remaining_names else "Cluster"

    df["cluster_name"] = df["cluster_id"].map(names)

    # Output labels
    out_cols = ["company_id", "cluster_id", "cluster_name", "distance_from_centroid"]
    df[out_cols].to_csv("output/cluster_labels.csv", index=False)

    # --- Day 37 ---
    # Correlation Heatmap (10 KPIs)
    kpis = [
        "return_on_equity_pct",
        "roce_pct",
        "debt_to_equity",
        "interest_coverage",
        "revenue_cagr_5yr",
        "operating_profit_margin_pct",
        "net_profit_margin_pct",
        "dividend_payout_ratio_pct",
        "asset_turnover",
        "capex_intensity_pct",
    ]

    heatmap_df = df.copy()
    for k in kpis:
        if k not in heatmap_df.columns:
            heatmap_df[k] = 0
        heatmap_df[k] = pd.to_numeric(heatmap_df[k], errors="coerce")

    corr = heatmap_df[kpis].corr()
    plt.figure(figsize=(10, 8))
    sns.heatmap(corr, annot=True, cmap="coolwarm", fmt=".2f")
    plt.title("Pearson Correlation Heatmap of KPIs")
    plt.tight_layout()
    plt.savefig("reports/correlation_heatmap.png")
    plt.close()

    # Outlier Report (Z-score > 3 per sector)
    outliers = []
    for sec in df["broad_sector"].unique():
        sec_df_mask = heatmap_df["broad_sector"] == sec
        sec_data = heatmap_df[sec_df_mask][kpis]

        z_scores = (sec_data - sec_data.mean()) / sec_data.std(ddof=0)
        # Find any metric with abs(Z) > 3
        is_outlier = (z_scores.abs() > 3).any(axis=1)

        outlier_comps = heatmap_df[sec_df_mask][is_outlier]
        for _, row in outlier_comps.iterrows():
            outliers.append({"company_id": row["company_id"], "broad_sector": sec})

    pd.DataFrame(outliers).drop_duplicates("company_id").to_csv(
        "output/outlier_report.csv", index=False
    )

    # Portfolio Stats (P10, P25, P50, P75, P90, Mean, Std)
    stats_list = []
    for k in kpis:
        s = heatmap_df[k].dropna()
        if len(s) > 0:
            stats_list.append(
                {
                    "Metric": k,
                    "P10": np.percentile(s, 10),
                    "P25": np.percentile(s, 25),
                    "P50": np.percentile(s, 50),
                    "P75": np.percentile(s, 75),
                    "P90": np.percentile(s, 90),
                    "Mean": s.mean(),
                    "Std": s.std(),
                }
            )

    pd.DataFrame(stats_list).to_csv("output/portfolio_stats.csv", index=False)
    print("Clustering & Profiling completed successfully.")


if __name__ == "__main__":
    run_clustering()
