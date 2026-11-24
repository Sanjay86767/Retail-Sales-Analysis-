# Retail Sales & Customer Analytics 🛍️📊
> **An End-to-End, Production-Grade Data Analytics Portfolio Project Solving Core Commercial Problems**

[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![SQLite](https://img.shields.io/badge/Database-SQLite-lightgrey.svg)](https://www.sqlite.org/)
[![Streamlit](https://img.shields.io/badge/Dashboard-Streamlit-red.svg)](https://streamlit.io/)
[![Plotly](https://img.shields.io/badge/Visualization-Plotly-orange.svg)](https://plotly.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](https://opensource.org/licenses/MIT)

---

## 📌 Executive Summary & Business Problem
In e-commerce and retail, vanity metrics (such as page clicks or gross page views) do not equal profitability. Senior executives require clear answers to four existential business questions:
1. **Revenue Origin**: Where is the company's real cash flow coming from by department, geography, and SKU?
2. **Customer Value**: Who are the highest-value accounts driving the bottom line, and how dependent is the company on them?
3. **Churn Vulnerability**: Which high-value customers have stopped purchasing, and what historical revenue is currently at risk?
4. **Profit Optimization**: How can gross margins be expanded through pricing, bundling, and demand forecasting?

This project analyzes **541,909 raw e-commerce transactions** from the **UCI Machine Learning Repository**, rigorously cleans and models the data across **391,281 validated purchases**, builds a relational **SQLite database with advanced SQL window functions**, delivers **RFM Customer Segmentation & Cohort Retention Analysis**, deploys a **Machine Learning forecasting model**, and provides an interactive **Streamlit Executive Cockpit**.

---

## 📊 Key Business Metrics at a Glance
| Metric | Real Computed Value | Description |
| :--- | :--- | :--- |
| **Total Verified Revenue** | **£8,498,260.44** | Net revenue after filtering cancellations, errors, and fees |
| **Gross Profit** | **£3,605,043.96** | Modeled using industry cost-of-goods-sold standards (42.42% margin) |
| **Total Fulfilled Orders** | **18,403 Invoices** | Unique transactional purchases across 12 calendar months |
| **Active Customer Accounts** | **4,333 Customers** | Verified business and retail accounts |
| **Average Order Value (AOV)**| **£461.79** | Mean basket spend across all fulfilled orders |
| **Top 20% Customer Share** | **73.92% Revenue** | Top quintile accounts for £6.28M of total revenue |
| **Champions Tier Revenue** | **68.00% Revenue** | 1,119 VIP accounts drive £5.78M in gross sales |
| **At-Risk VIP Revenue** | **£810,231.02** | 656 high-value accounts inactive for an average of 150 days |

---

## 🗂️ Project Architecture & Folder Structure
```text
retail-analytics-project/
├── data/
│   ├── raw/                      # Raw UCI dataset (online_retail.csv - 541k rows)
│   ├── cleaned/                  # Production cleaned dataset (online_retail_cleaned.csv)
│   │                             # Customer RFM dataset (customer_rfm_segments.csv)
│   └── retail_database.db        # Relational SQLite Analytical Database (indexed)
├── notebooks/
│   ├── 01_cleaning.ipynb         # Step-by-step cleaning audit with row deltas
│   ├── 02_eda.ipynb              # 10 Exploratory charts with quantified findings
│   └── 03_rfm_cohort.ipynb       # RFM behavioral scoring & Cohort Retention Heatmap
├── sql/
│   └── queries.sql               # 11 Commented production SQL queries (CTEs, Window funcs)
├── dashboard/
│   └── app.py                    # Interactive Streamlit Executive BI Dashboard
├── reports/
│   ├── insights.md               # 7 Detailed Business Insights (Finding -> Why -> Action)
│   ├── ml_forecast_metrics.csv   # ML Model vs Naive Baseline evaluation metrics
│   └── figures/                  # High-resolution saved publication charts
├── requirements.txt              # Pinned Python package dependencies
├── run_cleaning.py               # Automated pipeline script for data cleaning
├── run_sql_analysis.py           # SQLite database builder & query runner
├── run_eda.py                    # EDA chart generator
├── run_customer_analysis.py      # RFM & Cohort analysis pipeline
├── run_forecast_ml.py            # Time-series ML forecasting benchmark
└── README.md                     # Comprehensive project documentation
```

---

## 🛠️ Tech Stack
- **Data Engineering & Manipulation**: Python 3.10+, Pandas, NumPy
- **Relational Analytical Engine**: SQLite 3, ANSI SQL (CTEs, `RANK()`, `DENSE_RANK()`, `ROW_NUMBER()`, `LAG()`, `NTILE()`, Cumulative Window Functions)
- **Data Visualization**: Plotly Express & Graph Objects, Seaborn, Matplotlib
- **Business Intelligence Dashboard**: Streamlit (with multi-dimensional filters)
- **Predictive Analytics**: Scikit-Learn (Random Forest Regressor, Ridge Regression, Time-series feature engineering)

---

## 🔄 End-to-End Implementation Workflow

### Step 1: Forensic Data Cleaning & Transformation (`01_cleaning.ipynb`)
Raw e-commerce data cannot be trusted blindly. We conducted an audited 6-step cleaning pipeline:
1. **Duplicate Detection**: Identified and removed **5,268 duplicate transaction rows** (0.97% of raw records).
2. **Attribution Integrity**: Dropped **135,037 rows lacking `CustomerID`** (unauthenticated guest sessions and warehouse damage write-offs) to preserve customer-level tracking integrity.
3. **Cancellation & Adjustment Filtering**: Removed **8,872 cancellation rows** (prefixed with 'C') and zero/negative quantities.
4. **Administrative Fee Exclusion**: Removed **1,409 non-merchandise records** (`POST`, `DOT`, `M`, `BANK CHARGES`, `CRUK`) that artificially distort product rankings.
5. **Phantom Order Remediation**: Forensically discovered two extreme test transactions (+74,215 and +80,995 units) paired with immediate cancellations; filtered to eliminate an artificial £245k revenue distortion.
6. **Feature Engineering**: Extracted temporal components (`Year`, `Month`, `YearMonth`, `DayOfWeek`, `Hour`), classified merchandise into **7 Business Departments**, and modeled **Cost of Goods Sold (COGS)** and **Gross Profit Margin**.

### Step 2: Advanced SQL Analytical Queries (`sql/queries.sql`)
11 structured, commented SQL queries executed against the SQLite analytical warehouse:
- **Executive KPIs**: Total revenue, margin, order counts, and AOV.
- **Pareto Quintile Distribution**: Evaluated concentration risk using `NTILE(5) OVER (ORDER BY Revenue DESC)`.
- **Cumulative Running Total**: Tracked revenue acceleration using `SUM(...) OVER (ORDER BY YearMonth)`.
- **Month-over-Month Velocity**: Calculated MoM percentage changes using `LAG() OVER (...)`.
- **Customer VIP Ranking**: Ranked accounts using `DENSE_RANK()`.
- **Flagship SKU per Department**: Isolated top revenue driver in each category via `ROW_NUMBER() OVER (PARTITION BY Category ORDER BY Revenue DESC)`.
- **Relational Star-Schema JOIN**: Joined Fact `transactions` with Dimension `customers` and Dimension `products`.

### Step 3: Exploratory Data Analysis & Seasonality (`02_eda.ipynb`)
- **Q4 Holiday Seasonality**: Peak monthly sales reached **£1,132,947.00 in November 2011**, up 156% over the January baseline (£485k).
- **Flagship Product**: SKU `22423` (Regency Cakestand 3 Tier) generated **£142,264.75** (1.67% of total company revenue across 3,659 SKUs).
- **Department Margin Divergence**: Gifts & Accessories generated the most revenue (£2.61M, 42.0% margin), while Stationery & Gift Wrap delivered the highest profit margin (**55.05%**).
- **Peak Purchase Window**: Orders concentrate between 10:00 AM and 3:00 PM, peaking at 12:00 PM. Thursday is the highest volume sales day (£1.89M, 22.3% of weekly volume).

### Step 4: Customer Analytics — RFM & Cohort Retention (`03_rfm_cohort.ipynb`)
- **RFM Segmentation (Recency, Frequency, Monetary)**:
  - **Champions (25.8% base)**: Generate **68.0% of all company revenue (£5.78M)**, ordering every 13 days with £5.1k average spend.
  - **Loyal Customers (19.0% base)**: Generate **13.8% of revenue (£1.17M)**.
  - **At-Risk VIPs (15.1% base)**: Previously valuable accounts holding **£810,231 in historical revenue**, now inactive for an average of **150.6 days**.
  - **Lost / Hibernating (24.9% base)**: One-time buyers inactive for >210 days.
- **Cohort Retention Heatmap**:
  - The December 2010 cohort showed strong recurring loyalty (36.5% Month 1 retention, stabilizing at 35-50% over 11 months).
  - Subsequent 2011 cohorts suffered an average **Month 1 churn of ~81%**, pinpointing onboarding communication as the primary retention bottleneck.

### Step 5: Predictive Sales Machine Learning (`run_forecast_ml.py`)
- Engineered 10 lag and rolling-window features on weekly revenue.
- Compared against an operational **Naive Persistence Baseline** (predicting the prior week's volume).
- **Random Forest ML Model**: Achieved **MAE of £26,645.18 and MAPE of 10.79%** (vs Baseline MAE of £35,765.44 and MAPE of 15.06%), reducing operational demand forecasting uncertainty by **25.5%**.

### Step 6: Interactive Streamlit Dashboard (`dashboard/app.py`)
- Run with a single command: `streamlit run dashboard/app.py`
- Features interactive Plotly visualizations, KPI summary cards, dynamic multi-select filters (Year, Category, Country), customer tier breakdown, and export capabilities.

---

## 💡 Top Strategic Business Recommendations
1. **Protect the 1,119 Champions**: Launch a dedicated VIP concierge tier with volume pricing and custom replenishment cycles to safeguard the 68% of company cash flow they represent.
2. **Win-Back Campaign for £810k At-Risk Accounts**: Automate a personalized 4-touch email reactivation campaign offering 10% off £200+ orders to recover inactive high-value accounts.
3. **Capture High-Margin Checkout Surcharges**: Implement checkout cross-sells for high-margin (55.05%) Gift Wrap and Ribbon with core Home Decor purchases to boost order gross margins by 200-300 bps.
4. **Q4 Supply Chain Ramping by Mid-August**: Shift inventory purchasing forward to avoid stockouts during the September-November surge (£2.93M revenue window).
5. **Launch International Export Portal**: Capitalize on high international AOVs (Netherlands £3,052 AOV, Australia £2,466 AOV) with pallet discounts and streamlined customs documentation.

---

## 🚀 How to Run the Project Locally

### 1. Clone & Set Up Virtual Environment
```bash
# Clone the repository
git clone https://github.com/your-username/retail-sales-customer-analytics.git
cd retail-sales-customer-analytics/retail-analytics-project

# Create and activate virtual environment
python -m venv venv
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Run the Pipelines
```bash
# 1. Clean the raw data and build 01_cleaning.ipynb
python run_cleaning.py

# 2. Build the SQLite warehouse and execute all 11 SQL queries
python run_sql_analysis.py

# 3. Generate EDA charts and 02_eda.ipynb
python run_eda.py

# 4. Run RFM Customer Segmentation and Cohort Heatmap
python run_customer_analysis.py

# 5. Run ML Sales Forecasting benchmark
python run_forecast_ml.py
```

### 3. Launch the Interactive Dashboard
```bash
streamlit run dashboard/app.py
```
Open `http://localhost:8501` in your web browser.

---

## 🎯 Senior Data Analyst Interview Q&A (Project Defense)

### Q1: Why did you drop records without CustomerID? Doesn't that underreport total company sales?
> **Answer**: "That was a deliberate business decision based on analytical objectives. In the raw dataset, 135,037 records lacked a CustomerID. Forensic inspection revealed these were unauthenticated guest sessions and operational adjustments (damaged items, stock reconciliations). If our primary business objective was macro tax accounting, we would retain them in a separate store. However, for **Customer LTV, RFM Segmentation, and Cohort Retention**, attributing transactions without an identity would fabricate false retention curves. We documented this exact trade-off in the cleaning audit log."

### Q2: How did you calculate RFM scores, and how would you operationalize the findings?
> **Answer**: "We calculated Recency as days since the customer's last purchase relative to the dataset snapshot, Frequency as unique invoice count, and Monetary as total spend. We applied quintile binning (1 to 5) using `pd.qcut`. The most impactful finding was that **1,119 Champions (25.8% of customers) generate 68.0% of total revenue**, while **656 At-Risk VIPs hold £810,231 in historical spend** but haven't ordered in 150 days. In a real company, I would pipe these segment IDs into HubSpot or Klaviyo via Reverse ETL to trigger automatic VIP perks for Champions and automated win-back workflows for At-Risk customers."

### Q3: Why did you use SQLite and window functions instead of doing all transformations in Pandas?
> **Answer**: "Production data stacks separate storage and querying from presentation. In enterprise environments, data lives in BigQuery, Snowflake, or PostgreSQL. Demonstrating proficiency in ANSI SQL using **Window Functions (`RANK()`, `DENSE_RANK()`, `ROW_NUMBER()`, `LAG()`, running totals via `SUM() OVER ()`) and Common Table Expressions (CTEs)** proves that I can write performant queries inside warehouse environments without crashing local memory."

---

## 📝 Resume Bullet Point Examples (Copy & Paste)
- **Data Analyst Resume Bullet 1**:  
  *“Architected an end-to-end retail analytics pipeline across 541k+ transactions using Python, SQLite, and Streamlit; identified that 68% of total revenue (£5.78M) originated from just 25.8% of customers through RFM segmentation.”*
- **Data Analyst Resume Bullet 2**:  
  *“Engineered 11 production SQL queries utilizing CTEs and Window Functions (`LAG`, `NTILE`, running totals) to expose £810k in at-risk churn revenue and identify a 55% gross-margin expansion opportunity in stationery add-ons.”*
- **Data Analyst Resume Bullet 3**:  
  *“Built time-series forecasting models (Random Forest vs Naive Baseline) reducing weekly demand error by 25.5% (MAE £26.6k vs £35.8k), helping optimize inventory replenishment ahead of Q4 seasonal surges.”*
