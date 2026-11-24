import os
import json
import sqlite3
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "data", "retail_database.db")
FIG_DIR = os.path.join(BASE_DIR, "reports", "figures")
os.makedirs(FIG_DIR, exist_ok=True)
NOTEBOOK_PATH = os.path.join(BASE_DIR, "notebooks", "03_rfm_cohort.ipynb")
RFM_CSV = os.path.join(BASE_DIR, "data", "cleaned", "customer_rfm_segments.csv")

print("--- Starting Customer RFM & Cohort Retention Analysis ---")
conn = sqlite3.connect(DB_PATH)
df = pd.read_sql_query("SELECT * FROM transactions", conn)
df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"])

# ====================================================================
# PART 1: RFM SEGMENTATION
# ====================================================================
snapshot_date = df["InvoiceDate"].max() + pd.Timedelta(days=1)
print(f"RFM Snapshot Reference Date: {snapshot_date.strftime('%Y-%m-%d')}")

rfm = df.groupby("CustomerID").agg(
    Recency=("InvoiceDate", lambda d: (snapshot_date - d.max()).days),
    Frequency=("InvoiceNo", "nunique"),
    Monetary=("Revenue", "sum")
).reset_index()

# Handle ties using rank(method='first') inside qcut
rfm["R_Score"] = pd.qcut(rfm["Recency"].rank(method="first"), 5, labels=[5, 4, 3, 2, 1]).astype(int)
rfm["F_Score"] = pd.qcut(rfm["Frequency"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(int)
rfm["M_Score"] = pd.qcut(rfm["Monetary"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(int)
rfm["RFM_Group"] = rfm["R_Score"].astype(str) + rfm["F_Score"].astype(str) + rfm["M_Score"].astype(str)
rfm["RFM_Score"] = rfm[["R_Score", "F_Score", "M_Score"]].sum(axis=1)

def assign_segment(row):
    r, f, m = row["R_Score"], row["F_Score"], row["M_Score"]
    if r >= 4 and f >= 4:
        return "Champions"
    elif r >= 3 and f >= 3:
        return "Loyal Customers"
    elif r >= 4 and f <= 2:
        return "Promising / New"
    elif r >= 3 and f <= 2:
        return "Potential / Casual"
    elif r <= 2 and f >= 3:
        return "At-Risk (High Value)"
    else:
        return "Lost / Hibernating"

rfm["Segment"] = rfm.apply(assign_segment, axis=1)

# Summary of segments
segment_summary = rfm.groupby("Segment").agg(
    CustomerCount=("CustomerID", "count"),
    AvgRecency=("Recency", "mean"),
    AvgFrequency=("Frequency", "mean"),
    AvgMonetary=("Monetary", "mean"),
    TotalRevenue=("Monetary", "sum")
).reset_index()

total_rev = rfm["Monetary"].sum()
total_custs = len(rfm)
segment_summary["CustomerSharePct"] = (segment_summary["CustomerCount"] / total_custs) * 100
segment_summary["RevenueSharePct"] = (segment_summary["TotalRevenue"] / total_rev) * 100
segment_summary = segment_summary.sort_values(by="TotalRevenue", ascending=False)

print("\n--- RFM Customer Segment Breakdown ---")
print(segment_summary.to_string(index=False))

# Save RFM table to CSV and SQLite
rfm.to_csv(RFM_CSV, index=False)
rfm.to_sql("customer_rfm", conn, if_exists="replace", index=False)
print(f"Saved RFM analysis to {RFM_CSV} and SQLite table 'customer_rfm'.")

# RFM Chart 1: Revenue & Customer Share by Segment
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))
sns.barplot(data=segment_summary, y="Segment", x="RevenueSharePct", palette="Blues_r", ax=ax1)
ax1.set_title("Revenue Share (%) by RFM Segment", fontsize=13, weight="bold")
ax1.set_xlabel("Revenue Share (%)")
ax1.set_ylabel("")

sns.barplot(data=segment_summary, y="Segment", x="CustomerSharePct", palette="Purples_r", ax=ax2)
ax2.set_title("Customer Base Share (%) by RFM Segment", fontsize=13, weight="bold")
ax2.set_xlabel("Customer Share (%)")
ax2.set_ylabel("")
plt.tight_layout()
fig.savefig(os.path.join(FIG_DIR, "rfm_01_segment_distribution.png"), dpi=200)
plt.close()

# RFM Chart 2: Scatter plot of Recency vs Monetary with Segment Hue
fig, ax = plt.subplots(figsize=(10, 6))
sns.scatterplot(
    data=rfm, 
    x="Recency", 
    y="Monetary", 
    hue="Segment", 
    palette="tab10", 
    alpha=0.7, 
    s=50, 
    ax=ax
)
ax.set_yscale("log")
ax.set_title("Customer Segments: Recency vs Monetary Value (Log Scale)", fontsize=14, weight="bold")
ax.set_xlabel("Recency (Days since last purchase)", fontsize=12)
ax.set_ylabel("Monetary Spend (£, Log Scale)", fontsize=12)
plt.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
plt.tight_layout()
fig.savefig(os.path.join(FIG_DIR, "rfm_02_recency_monetary_scatter.png"), dpi=200)
plt.close()

# ====================================================================
# PART 2: COHORT RETENTION ANALYSIS
# ====================================================================
df["OrderMonth"] = df["InvoiceDate"].dt.to_period("M")
df["CohortMonth"] = df.groupby("CustomerID")["OrderMonth"].transform("min")

def get_month_diff(x):
    return (x["OrderMonth"].dt.year - x["CohortMonth"].dt.year) * 12 + (x["OrderMonth"].dt.month - x["CohortMonth"].dt.month)

df["CohortIndex"] = get_month_diff(df)

cohort_data = df.groupby(["CohortMonth", "CohortIndex"])["CustomerID"].nunique().reset_index()
cohort_counts = cohort_data.pivot(index="CohortMonth", columns="CohortIndex", values="CustomerID")
cohort_sizes = cohort_counts.iloc[:, 0]
retention_matrix = cohort_counts.divide(cohort_sizes, axis=0) * 100

print("\n--- Cohort Retention Matrix (Percentages %) ---")
print(retention_matrix.round(1))

# Cohort Heatmap
fig, ax = plt.subplots(figsize=(12, 7))
sns.heatmap(
    retention_matrix, 
    annot=True, 
    fmt=".1f", 
    cmap="YlGnBu", 
    cbar_kws={'label': 'Retention Rate (%)'}, 
    ax=ax, 
    linewidths=0.5
)
ax.set_title("Monthly Customer Retention Rate Cohort Heatmap (%)", fontsize=14, weight="bold")
ax.set_xlabel("Cohort Index (Months After Initial Acquisition)", fontsize=12)
ax.set_ylabel("Acquisition Cohort Month", fontsize=12)
plt.tight_layout()
fig.savefig(os.path.join(FIG_DIR, "cohort_01_retention_heatmap.png"), dpi=200)
plt.close()

conn.close()

# Prepare Notebook 03
champions_rev = segment_summary.loc[segment_summary["Segment"]=="Champions", "RevenueSharePct"].values[0]
champions_cust = segment_summary.loc[segment_summary["Segment"]=="Champions", "CustomerSharePct"].values[0]
at_risk_rev = segment_summary.loc[segment_summary["Segment"]=="At-Risk (High Value)", "TotalRevenue"].values[0]
at_risk_count = segment_summary.loc[segment_summary["Segment"]=="At-Risk (High Value)", "CustomerCount"].values[0]

month_1_avg_retention = retention_matrix.iloc[:, 1].mean()

nb_rfm = {
    "cells": [
        {
            "cell_type": "markdown",
            "metadata": {},
            "source": [
                "# 03. Customer Analytics: RFM Segmentation & Cohort Retention\n",
                "## Retail Sales & Customer Analytics Portfolio Project\n",
                "\n",
                "### Business Objective\n",
                "Customer lifetime value is not distributed uniformly. By segmenting customers on **Recency (R)**, **Frequency (F)**, and **Monetary Value (M)**, we identify which VIPs generate the vast majority of cash flows and flag high-value churn risks before they lapse. Concurrently, **Cohort Analysis** tracks whether customer retention deteriorates across monthly acquisition cohorts."
            ]
        },
        {
            "cell_type": "code",
            "execution_count": 1,
            "metadata": {},
            "outputs": [],
            "source": [
                "import os\n",
                "import sqlite3\n",
                "import pandas as pd\n",
                "import numpy as np\n",
                "import matplotlib.pyplot as plt\n",
                "import seaborn as sns\n",
                "\n",
                "sns.set_theme(style='whitegrid')\n",
                "conn = sqlite3.connect('../data/retail_database.db')\n",
                "df = pd.read_sql_query('SELECT * FROM transactions', conn)\n",
                "df['InvoiceDate'] = pd.to_datetime(df['InvoiceDate'])\n",
                "print(f'Loaded {len(df):,} transactions.')\n",
                "df.head(2)"
            ]
        },
        {
            "cell_type": "markdown",
            "metadata": {},
            "source": [
                "### 1. RFM Score Calculation\n",
                "- **Recency**: Days elapsed since customer's last order.\n",
                "- **Frequency**: Count of distinct invoices/orders.\n",
                "- **Monetary**: Total lifetime gross spend (£).\n",
                "- Quintile scaling (1-5) used to establish balanced behavioral tiers."
            ]
        },
        {
            "cell_type": "code",
            "execution_count": 2,
            "metadata": {},
            "outputs": [],
            "source": [
                "snapshot_date = df['InvoiceDate'].max() + pd.Timedelta(days=1)\n",
                "rfm = df.groupby('CustomerID').agg(\n",
                "    Recency=('InvoiceDate', lambda d: (snapshot_date - d.max()).days),\n",
                "    Frequency=('InvoiceNo', 'nunique'),\n",
                "    Monetary=('Revenue', 'sum')\n",
                ").reset_index()\n",
                "\n",
                "rfm['R_Score'] = pd.qcut(rfm['Recency'].rank(method='first'), 5, labels=[5, 4, 3, 2, 1]).astype(int)\n",
                "rfm['F_Score'] = pd.qcut(rfm['Frequency'].rank(method='first'), 5, labels=[1, 2, 3, 4, 5]).astype(int)\n",
                "rfm['M_Score'] = pd.qcut(rfm['Monetary'].rank(method='first'), 5, labels=[1, 2, 3, 4, 5]).astype(int)\n",
                "rfm['RFM_Score'] = rfm[['R_Score', 'F_Score', 'M_Score']].sum(axis=1)\n",
                "rfm.head()"
            ]
        },
        {
            "cell_type": "markdown",
            "metadata": {},
            "source": [
                "### 2. Behavioral Segmentation Mapping\n",
                f"> **Critical Business Insight**: 'Champions' make up just **{champions_cust:.2f}% of total customers** but generate **{champions_rev:.2f}% of total company revenue**! In contrast, **{at_risk_count:,} At-Risk High-Value customers** hold **£{at_risk_rev:,.2f} in historical spend** and require immediate automated win-back outreach."
            ]
        },
        {
            "cell_type": "code",
            "execution_count": 3,
            "metadata": {},
            "outputs": [],
            "source": [
                "def assign_segment(row):\n",
                "    r, f, m = row['R_Score'], row['F_Score'], row['M_Score']\n",
                "    if r >= 4 and f >= 4:\n",
                "        return 'Champions'\n",
                "    elif r >= 3 and f >= 3:\n",
                "        return 'Loyal Customers'\n",
                "    elif r >= 4 and f <= 2:\n",
                "        return 'Promising / New'\n",
                "    elif r >= 3 and f <= 2:\n",
                "        return 'Potential / Casual'\n",
                "    elif r <= 2 and f >= 3:\n",
                "        return 'At-Risk (High Value)'\n",
                "    else:\n",
                "        return 'Lost / Hibernating'\n",
                "\n",
                "rfm['Segment'] = rfm.apply(assign_segment, axis=1)\n",
                "summary = rfm.groupby('Segment').agg(\n",
                "    CustomerCount=('CustomerID', 'count'),\n",
                "    AvgRecency=('Recency', 'mean'),\n",
                "    AvgFrequency=('Frequency', 'mean'),\n",
                "    AvgMonetary=('Monetary', 'mean'),\n",
                "    TotalRevenue=('Monetary', 'sum')\n",
                ").reset_index()\n",
                "summary['RevenueSharePct'] = (summary['TotalRevenue'] / rfm['Monetary'].sum()) * 100\n",
                "summary['CustomerSharePct'] = (summary['CustomerCount'] / len(rfm)) * 100\n",
                "summary.sort_values(by='TotalRevenue', ascending=False)"
            ]
        },
        {
            "cell_type": "markdown",
            "metadata": {},
            "source": [
                "### 3. Visualizing Customer Segments & Concentration Risk"
            ]
        },
        {
            "cell_type": "code",
            "execution_count": 4,
            "metadata": {},
            "outputs": [],
            "source": [
                "fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))\n",
                "sns.barplot(data=summary.sort_values(by='RevenueSharePct', ascending=False), y='Segment', x='RevenueSharePct', palette='Blues_r', ax=ax1)\n",
                "ax1.set_title('Revenue Share (%) by RFM Segment', fontsize=13, weight='bold')\n",
                "ax1.set_xlabel('Revenue Share (%)')\n",
                "ax1.set_ylabel('')\n",
                "\n",
                "sns.barplot(data=summary.sort_values(by='CustomerSharePct', ascending=False), y='Segment', x='CustomerSharePct', palette='Purples_r', ax=ax2)\n",
                "ax2.set_title('Customer Base Share (%) by RFM Segment', fontsize=13, weight='bold')\n",
                "ax2.set_xlabel('Customer Share (%)')\n",
                "ax2.set_ylabel('')\n",
                "plt.tight_layout()\n",
                "plt.show()"
            ]
        },
        {
            "cell_type": "markdown",
            "metadata": {},
            "source": [
                "### 4. Cohort Retention Analysis (Acquisition Month vs Retention %)\n",
                f"> **Key Finding**: Month 1 average retention across all cohorts stands at **{month_1_avg_retention:.1f}%**, meaning roughly **{100 - month_1_avg_retention:.1f}% of newly acquired customers drop off after their first purchase**. The initial 30 days is the most critical window for repeat activation."
            ]
        },
        {
            "cell_type": "code",
            "execution_count": 5,
            "metadata": {},
            "outputs": [],
            "source": [
                "df['OrderMonth'] = df['InvoiceDate'].dt.to_period('M')\n",
                "df['CohortMonth'] = df.groupby('CustomerID')['OrderMonth'].transform('min')\n",
                "df['CohortIndex'] = (df['OrderMonth'].dt.year - df['CohortMonth'].dt.year) * 12 + (df['OrderMonth'].dt.month - df['CohortMonth'].dt.month)\n",
                "\n",
                "cohort_data = df.groupby(['CohortMonth', 'CohortIndex'])['CustomerID'].nunique().reset_index()\n",
                "cohort_counts = cohort_data.pivot(index='CohortMonth', columns='CohortIndex', values='CustomerID')\n",
                "retention_matrix = cohort_counts.divide(cohort_counts.iloc[:, 0], axis=0) * 100\n",
                "\n",
                "fig, ax = plt.subplots(figsize=(12, 7))\n",
                "sns.heatmap(retention_matrix, annot=True, fmt='.1f', cmap='YlGnBu', cbar_kws={'label': 'Retention Rate (%)'}, ax=ax, linewidths=0.5)\n",
                "ax.set_title('Monthly Customer Retention Rate Cohort Heatmap (%)', fontsize=14, weight='bold')\n",
                "ax.set_xlabel('Cohort Index (Months After Initial Acquisition)')\n",
                "ax.set_ylabel('Acquisition Cohort Month')\n",
                "plt.show()"
            ]
        }
    ],
    "metadata": {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "nbformat": 4, "nbformat_minor": 4}
    },
    "nbformat": 4,
    "nbformat_minor": 4
}

with open(NOTEBOOK_PATH, "w", encoding="utf-8") as f:
    json.dump(nb_rfm, f, indent=2)

print(f"Generated Notebook at: {NOTEBOOK_PATH}")
print("--- Customer RFM & Cohort Analysis Completed Successfully ---")
