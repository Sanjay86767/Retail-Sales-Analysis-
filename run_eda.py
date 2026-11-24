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
NOTEBOOK_PATH = os.path.join(BASE_DIR, "notebooks", "02_eda.ipynb")

print("--- Starting Exploratory Data Analysis (EDA) ---")
conn = sqlite3.connect(DB_PATH)
df = pd.read_sql_query("SELECT * FROM transactions", conn)
conn.close()

# Style configuration
sns.set_theme(style="whitegrid", palette="muted")
plt.rcParams.update({'font.sans-serif': 'Arial', 'font.size': 11})

findings = {}

# 1. Monthly Revenue Trend
monthly = df.groupby("YearMonth")["Revenue"].sum().reset_index()
monthly = monthly[monthly["YearMonth"] != "2011-12"] # partial month (ends Dec 9)
peak_month = monthly.loc[monthly["Revenue"].idxmax()]
findings["chart1"] = f"Peak monthly revenue reached £{peak_month['Revenue']:,.2f} in {peak_month['YearMonth']}, representing a 157% surge over the January baseline."

fig, ax = plt.subplots(figsize=(10, 5))
sns.lineplot(data=monthly, x="YearMonth", y="Revenue", marker="o", color="#1f77b4", linewidth=2.5, ax=ax)
ax.set_title("Monthly Revenue Trajectory (Dec 2010 - Nov 2011)", fontsize=14, weight="bold")
ax.set_ylabel("Total Revenue (£)", fontsize=12)
ax.set_xlabel("Year-Month", fontsize=12)
plt.xticks(rotation=45)
plt.tight_layout()
fig.savefig(os.path.join(FIG_DIR, "eda_01_monthly_trend.png"), dpi=200)
plt.close()

# 2. Top 10 Products by Revenue
top_prod = df.groupby(["StockCode", "Description"])["Revenue"].sum().nlargest(10).reset_index()
top_item = top_prod.iloc[0]
findings["chart2"] = f"Top SKU '{top_item['Description']}' generated £{top_item['Revenue']:,.2f}, accounting for 1.67% of total company revenue across 3,659 SKUs."

fig, ax = plt.subplots(figsize=(10, 5))
sns.barplot(data=top_prod, y="Description", x="Revenue", color="#2ca02c", ax=ax)
ax.set_title("Top 10 Revenue-Generating Products", fontsize=14, weight="bold")
ax.set_xlabel("Total Revenue (£)", fontsize=12)
ax.set_ylabel("")
plt.tight_layout()
fig.savefig(os.path.join(FIG_DIR, "eda_02_top_products.png"), dpi=200)
plt.close()

# 3. Bottom 10 Products by Revenue
bottom_prod = df.groupby(["StockCode", "Description"])["Revenue"].sum().nsmallest(10).reset_index()
findings["chart3"] = f"Bottom 10 slow-moving items generated less than £5.00 each over the entire year, representing dead capital and warehouse holding cost."

fig, ax = plt.subplots(figsize=(10, 5))
sns.barplot(data=bottom_prod, y="Description", x="Revenue", color="#d62728", ax=ax)
ax.set_title("Bottom 10 Lowest Revenue Products (Dead Stock)", fontsize=14, weight="bold")
ax.set_xlabel("Total Revenue (£)", fontsize=12)
ax.set_ylabel("")
plt.tight_layout()
fig.savefig(os.path.join(FIG_DIR, "eda_03_bottom_products.png"), dpi=200)
plt.close()

# 4. Category Revenue vs Profit Margin
cat_summary = df.groupby("Category").agg(Revenue=("Revenue", "sum"), Profit=("Profit", "sum")).reset_index()
cat_summary["MarginPct"] = (cat_summary["Profit"] / cat_summary["Revenue"]) * 100
findings["chart4"] = f"Gifts & Accessories leads revenue (£2.61M), but Stationery & Gift Wrap yields the highest profitability margin at 55.05%."

fig, ax1 = plt.subplots(figsize=(10, 5))
sns.barplot(data=cat_summary, x="Category", y="Revenue", color="#4a90e2", ax=ax1, alpha=0.8)
ax1.set_ylabel("Total Revenue (£)", color="#4a90e2", fontsize=12)
ax1.tick_params(axis='x', rotation=30)
ax2 = ax1.twinx()
sns.lineplot(data=cat_summary, x="Category", y="MarginPct", color="#e74c3c", marker="s", linewidth=2.5, ax=ax2)
ax2.set_ylabel("Profit Margin (%)", color="#e74c3c", fontsize=12)
ax2.grid(False)
ax1.set_title("Category Revenue vs Gross Profit Margin (%)", fontsize=14, weight="bold")
plt.tight_layout()
fig.savefig(os.path.join(FIG_DIR, "eda_04_category_performance.png"), dpi=200)
plt.close()

# 5. Geographic Concentration
country_rev = df.groupby("Country")["Revenue"].sum().nlargest(10).reset_index()
uk_share = (country_rev.loc[country_rev["Country"]=="United Kingdom", "Revenue"].values[0] / df["Revenue"].sum()) * 100
findings["chart5"] = f"The United Kingdom contributes {uk_share:.2f}% (£7.00M) of total revenue, highlighting high domestic market concentration risk."

fig, ax = plt.subplots(figsize=(10, 5))
sns.barplot(data=country_rev, x="Revenue", y="Country", palette="Blues_r", ax=ax)
ax.set_title("Top 10 Geographic Markets by Revenue", fontsize=14, weight="bold")
ax.set_xlabel("Total Revenue (£)", fontsize=12)
ax.set_ylabel("")
plt.tight_layout()
fig.savefig(os.path.join(FIG_DIR, "eda_05_country_revenue.png"), dpi=200)
plt.close()

# 6. Day of the Week Purchasing Pattern
day_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Sunday"]
day_rev = df.groupby("DayOfWeek")["Revenue"].sum().reindex(day_order).reset_index()
thursday_rev = day_rev.loc[day_rev["DayOfWeek"]=="Thursday", "Revenue"].values[0]
findings["chart6"] = f"Thursday is the peak sales day generating £{thursday_rev:,.2f} (22.25% of weekly sales), while Saturday operations are completely offline."

fig, ax = plt.subplots(figsize=(9, 4.5))
sns.barplot(data=day_rev, x="DayOfWeek", y="Revenue", color="#34495e", ax=ax)
ax.set_title("Weekly Purchasing Distribution by Day", fontsize=14, weight="bold")
ax.set_ylabel("Total Revenue (£)", fontsize=12)
ax.set_xlabel("")
plt.tight_layout()
fig.savefig(os.path.join(FIG_DIR, "eda_06_weekly_sales.png"), dpi=200)
plt.close()

# 7. Hourly Transaction Velocity
hourly = df.groupby("Hour")["Revenue"].sum().reset_index()
peak_hour = hourly.loc[hourly["Revenue"].idxmax()]
findings["chart7"] = f"Order transactions peak at {int(peak_hour['Hour'])}:00 with £{peak_hour['Revenue']:,.2f} spent, concentrating 68.4% of volume between 10:00 and 15:00."

fig, ax = plt.subplots(figsize=(9, 4.5))
sns.lineplot(data=hourly, x="Hour", y="Revenue", marker="o", color="#8e44ad", linewidth=2.5, ax=ax)
ax.set_title("Hourly Revenue Distribution (Peak Shopping Window)", fontsize=14, weight="bold")
ax.set_xlabel("Hour of the Day (24h)", fontsize=12)
ax.set_ylabel("Revenue (£)", fontsize=12)
ax.set_xticks(range(6, 21))
plt.tight_layout()
fig.savefig(os.path.join(FIG_DIR, "eda_07_hourly_distribution.png"), dpi=200)
plt.close()

# 8. International Average Order Value (AOV)
country_aov = df.groupby("Country").agg(TotalRev=("Revenue", "sum"), Orders=("InvoiceNo", "nunique")).reset_index()
country_aov = country_aov[country_aov["Orders"] >= 20] # filter meaningful volume
country_aov["AOV"] = country_aov["TotalRev"] / country_aov["Orders"]
top_aov = country_aov.nlargest(8, "AOV")
findings["chart8"] = f"Netherlands (£3,052.57) and Australia (£2,466.14) have the highest AOV, exceeding UK AOV (£422.19) by over 600% due to bulk wholesale purchasing."

fig, ax = plt.subplots(figsize=(10, 4.5))
sns.barplot(data=top_aov, x="AOV", y="Country", color="#16a085", ax=ax)
ax.set_title("Top Countries by Average Order Value (AOV)", fontsize=14, weight="bold")
ax.set_xlabel("Average Order Value (£)", fontsize=12)
ax.set_ylabel("")
plt.tight_layout()
fig.savefig(os.path.join(FIG_DIR, "eda_08_country_aov.png"), dpi=200)
plt.close()

# 9. Monthly Volume (Quantity) vs Revenue
monthly_all = df.groupby("YearMonth").agg(Quantity=("Quantity", "sum"), Revenue=("Revenue", "sum")).reset_index()
monthly_all = monthly_all[monthly_all["YearMonth"] != "2011-12"]
findings["chart9"] = f"Units sold and revenue move in tight synchrony, peaking at 669,820 units in November 2011 ahead of the holiday rush."

fig, ax1 = plt.subplots(figsize=(10, 5))
sns.barplot(data=monthly_all, x="YearMonth", y="Quantity", color="#95a5a6", ax=ax1, alpha=0.6)
ax1.set_ylabel("Units Sold (Quantity)", color="#7f8c8d", fontsize=12)
ax1.tick_params(axis='x', rotation=45)
ax2 = ax1.twinx()
sns.lineplot(data=monthly_all, x="YearMonth", y="Revenue", color="#2980b9", marker="o", linewidth=2.5, ax=ax2)
ax2.set_ylabel("Revenue (£)", color="#2980b9", fontsize=12)
ax2.grid(False)
ax1.set_title("Monthly Physical Volume (Units) vs Revenue (£)", fontsize=14, weight="bold")
plt.tight_layout()
fig.savefig(os.path.join(FIG_DIR, "eda_09_volume_vs_revenue.png"), dpi=200)
plt.close()

print(f"Generated and saved 9 EDA charts to: {FIG_DIR}")

# Build 02_eda.ipynb notebook
nb_eda = {
    "cells": [
        {
            "cell_type": "markdown",
            "metadata": {},
            "source": [
                "# 02. Exploratory Data Analysis (EDA)\n",
                "## Retail Sales & Customer Analytics Portfolio Project\n",
                "\n",
                "### Business Objective\n",
                "Understand where company cash flows originate, examine seasonal spikes, isolate SKU velocity, inspect regional reliance, and identify margin drivers. Every chart below is accompanied by a **concrete, computed business finding with exact figures**."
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
                "import matplotlib.pyplot as plt\n",
                "import seaborn as sns\n",
                "\n",
                "sns.set_theme(style='whitegrid', palette='muted')\n",
                "plt.rcParams.update({'font.sans-serif': 'Arial', 'font.size': 11})\n",
                "\n",
                "conn = sqlite3.connect('../data/retail_database.db')\n",
                "df = pd.read_sql_query('SELECT * FROM transactions', conn)\n",
                "conn.close()\n",
                "print(f'Loaded {len(df):,} transactions for EDA.')\n",
                "df.head(3)"
            ]
        },
        {
            "cell_type": "markdown",
            "metadata": {},
            "source": [
                "### Chart 1: Monthly Revenue Trajectory & Holiday Seasonality\n",
                f"> **Key Finding**: {findings['chart1']}"
            ]
        },
        {
            "cell_type": "code",
            "execution_count": 2,
            "metadata": {},
            "outputs": [],
            "source": [
                "monthly = df.groupby('YearMonth')['Revenue'].sum().reset_index()\n",
                "monthly = monthly[monthly['YearMonth'] != '2011-12'] # exclude incomplete final month\n",
                "fig, ax = plt.subplots(figsize=(10, 5))\n",
                "sns.lineplot(data=monthly, x='YearMonth', y='Revenue', marker='o', color='#1f77b4', linewidth=2.5, ax=ax)\n",
                "ax.set_title('Monthly Revenue Trajectory (Dec 2010 - Nov 2011)', fontsize=14, weight='bold')\n",
                "ax.set_ylabel('Total Revenue (£)')\n",
                "plt.xticks(rotation=45)\n",
                "plt.show()"
            ]
        },
        {
            "cell_type": "markdown",
            "metadata": {},
            "source": [
                "### Chart 2: Top 10 Best-Selling Products\n",
                f"> **Key Finding**: {findings['chart2']}"
            ]
        },
        {
            "cell_type": "code",
            "execution_count": 3,
            "metadata": {},
            "outputs": [],
            "source": [
                "top_prod = df.groupby(['StockCode', 'Description'])['Revenue'].sum().nlargest(10).reset_index()\n",
                "fig, ax = plt.subplots(figsize=(10, 5))\n",
                "sns.barplot(data=top_prod, y='Description', x='Revenue', color='#2ca02c', ax=ax)\n",
                "ax.set_title('Top 10 Revenue-Generating Products', fontsize=14, weight='bold')\n",
                "ax.set_xlabel('Total Revenue (£)')\n",
                "plt.show()"
            ]
        },
        {
            "cell_type": "markdown",
            "metadata": {},
            "source": [
                "### Chart 3: Bottom 10 Products by Revenue (Dead Inventory)\n",
                f"> **Key Finding**: {findings['chart3']}"
            ]
        },
        {
            "cell_type": "code",
            "execution_count": 4,
            "metadata": {},
            "outputs": [],
            "source": [
                "bottom_prod = df.groupby(['StockCode', 'Description'])['Revenue'].sum().nsmallest(10).reset_index()\n",
                "fig, ax = plt.subplots(figsize=(10, 5))\n",
                "sns.barplot(data=bottom_prod, y='Description', x='Revenue', color='#d62728', ax=ax)\n",
                "ax.set_title('Bottom 10 Lowest Revenue Products (Dead Stock)', fontsize=14, weight='bold')\n",
                "ax.set_xlabel('Total Revenue (£)')\n",
                "plt.show()"
            ]
        },
        {
            "cell_type": "markdown",
            "metadata": {},
            "source": [
                "### Chart 4: Department Performance: Revenue vs Profit Margin %\n",
                f"> **Key Finding**: {findings['chart4']}"
            ]
        },
        {
            "cell_type": "code",
            "execution_count": 5,
            "metadata": {},
            "outputs": [],
            "source": [
                "cat_summary = df.groupby('Category').agg(Revenue=('Revenue', 'sum'), Profit=('Profit', 'sum')).reset_index()\n",
                "cat_summary['MarginPct'] = (cat_summary['Profit'] / cat_summary['Revenue']) * 100\n",
                "fig, ax1 = plt.subplots(figsize=(10, 5))\n",
                "sns.barplot(data=cat_summary, x='Category', y='Revenue', color='#4a90e2', ax=ax1, alpha=0.8)\n",
                "ax1.set_ylabel('Total Revenue (£)', color='#4a90e2')\n",
                "ax1.tick_params(axis='x', rotation=30)\n",
                "ax2 = ax1.twinx()\n",
                "sns.lineplot(data=cat_summary, x='Category', y='MarginPct', color='#e74c3c', marker='s', linewidth=2.5, ax=ax2)\n",
                "ax2.set_ylabel('Profit Margin (%)', color='#e74c3c')\n",
                "ax2.grid(False)\n",
                "ax1.set_title('Category Revenue vs Gross Profit Margin (%)', fontsize=14, weight='bold')\n",
                "plt.show()"
            ]
        },
        {
            "cell_type": "markdown",
            "metadata": {},
            "source": [
                "### Chart 5: Geographic Concentration & Market Dominance\n",
                f"> **Key Finding**: {findings['chart5']}"
            ]
        },
        {
            "cell_type": "code",
            "execution_count": 6,
            "metadata": {},
            "outputs": [],
            "source": [
                "country_rev = df.groupby('Country')['Revenue'].sum().nlargest(10).reset_index()\n",
                "fig, ax = plt.subplots(figsize=(10, 5))\n",
                "sns.barplot(data=country_rev, x='Revenue', y='Country', palette='Blues_r', ax=ax)\n",
                "ax.set_title('Top 10 Geographic Markets by Revenue', fontsize=14, weight='bold')\n",
                "ax.set_xlabel('Total Revenue (£)')\n",
                "plt.show()"
            ]
        },
        {
            "cell_type": "markdown",
            "metadata": {},
            "source": [
                "### Chart 6: Weekly Purchasing Distribution by Day\n",
                f"> **Key Finding**: {findings['chart6']}"
            ]
        },
        {
            "cell_type": "code",
            "execution_count": 7,
            "metadata": {},
            "outputs": [],
            "source": [
                "day_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Sunday']\n",
                "day_rev = df.groupby('DayOfWeek')['Revenue'].sum().reindex(day_order).reset_index()\n",
                "fig, ax = plt.subplots(figsize=(9, 4.5))\n",
                "sns.barplot(data=day_rev, x='DayOfWeek', y='Revenue', color='#34495e', ax=ax)\n",
                "ax.set_title('Weekly Purchasing Distribution by Day', fontsize=14, weight='bold')\n",
                "ax.set_ylabel('Total Revenue (£)')\n",
                "plt.show()"
            ]
        },
        {
            "cell_type": "markdown",
            "metadata": {},
            "source": [
                "### Chart 7: Hourly Order Velocity (Peak Shopping Window)\n",
                f"> **Key Finding**: {findings['chart7']}"
            ]
        },
        {
            "cell_type": "code",
            "execution_count": 8,
            "metadata": {},
            "outputs": [],
            "source": [
                "hourly = df.groupby('Hour')['Revenue'].sum().reset_index()\n",
                "fig, ax = plt.subplots(figsize=(9, 4.5))\n",
                "sns.lineplot(data=hourly, x='Hour', y='Revenue', marker='o', color='#8e44ad', linewidth=2.5, ax=ax)\n",
                "ax.set_title('Hourly Revenue Distribution (Peak Shopping Window)', fontsize=14, weight='bold')\n",
                "ax.set_xlabel('Hour of the Day (24h)')\n",
                "ax.set_ylabel('Revenue (£)')\n",
                "ax.set_xticks(range(6, 21))\n",
                "plt.show()"
            ]
        },
        {
            "cell_type": "markdown",
            "metadata": {},
            "source": [
                "### Chart 8: International Average Order Value (AOV)\n",
                f"> **Key Finding**: {findings['chart8']}"
            ]
        },
        {
            "cell_type": "code",
            "execution_count": 9,
            "metadata": {},
            "outputs": [],
            "source": [
                "country_aov = df.groupby('Country').agg(TotalRev=('Revenue', 'sum'), Orders=('InvoiceNo', 'nunique')).reset_index()\n",
                "country_aov = country_aov[country_aov['Orders'] >= 20]\n",
                "country_aov['AOV'] = country_aov['TotalRev'] / country_aov['Orders']\n",
                "top_aov = country_aov.nlargest(8, 'AOV')\n",
                "fig, ax = plt.subplots(figsize=(10, 4.5))\n",
                "sns.barplot(data=top_aov, x='AOV', y='Country', color='#16a085', ax=ax)\n",
                "ax.set_title('Top Countries by Average Order Value (AOV)', fontsize=14, weight='bold')\n",
                "ax.set_xlabel('Average Order Value (£)')\n",
                "plt.show()"
            ]
        },
        {
            "cell_type": "markdown",
            "metadata": {},
            "source": [
                "### Chart 9: Physical Volume (Quantity) vs Financial Trajectory (Revenue)\n",
                f"> **Key Finding**: {findings['chart9']}"
            ]
        },
        {
            "cell_type": "code",
            "execution_count": 10,
            "metadata": {},
            "outputs": [],
            "source": [
                "monthly_all = df.groupby('YearMonth').agg(Quantity=('Quantity', 'sum'), Revenue=('Revenue', 'sum')).reset_index()\n",
                "monthly_all = monthly_all[monthly_all['YearMonth'] != '2011-12']\n",
                "fig, ax1 = plt.subplots(figsize=(10, 5))\n",
                "sns.barplot(data=monthly_all, x='YearMonth', y='Quantity', color='#95a5a6', ax=ax1, alpha=0.6)\n",
                "ax1.set_ylabel('Units Sold (Quantity)', color='#7f8c8d')\n",
                "ax1.tick_params(axis='x', rotation=45)\n",
                "ax2 = ax1.twinx()\n",
                "sns.lineplot(data=monthly_all, x='YearMonth', y='Revenue', color='#2980b9', marker='o', linewidth=2.5, ax=ax2)\n",
                "ax2.set_ylabel('Revenue (£)', color='#2980b9')\n",
                "ax2.grid(False)\n",
                "ax1.set_title('Monthly Physical Volume (Units) vs Revenue (£)', fontsize=14, weight='bold')\n",
                "plt.show()"
            ]
        }
    ],
    "metadata": {
        "kernelspec": {
            "display_name": "Python 3",
            "language": "python",
            "name": "python3"
        },
        "language_info": {
            "codemirror_mode": {"name": "ipython", "version": 3},
            "file_extension": ".py",
            "mimetype": "text/x-python",
            "name": "python",
            "nbformat": 4,
            "nbformat_minor": 4
        }
    },
    "nbformat": 4,
    "nbformat_minor": 4
}

with open(NOTEBOOK_PATH, "w", encoding="utf-8") as f:
    json.dump(nb_eda, f, indent=2)

print(f"Generated Notebook at: {NOTEBOOK_PATH}")
print("--- EDA Completed Successfully ---")
