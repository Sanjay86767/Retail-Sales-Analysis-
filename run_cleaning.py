import os
import json
import pandas as pd
import numpy as np

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) if "scripts" in __file__ else os.path.dirname(os.path.abspath(__file__))
RAW_PATH = os.path.join(BASE_DIR, "data", "raw", "online_retail.csv")
CLEANED_PATH = os.path.join(BASE_DIR, "data", "cleaned", "online_retail_cleaned.csv")
NOTEBOOK_PATH = os.path.join(BASE_DIR, "notebooks", "01_cleaning.ipynb")

print("--- Starting Data Cleaning Pipeline ---")
raw_df = pd.read_csv(RAW_PATH, encoding="ISO-8859-1")
initial_rows = len(raw_df)
print(f"Raw Data Loaded: {initial_rows:,} rows, {raw_df.shape[1]} columns")

# Step 1: Duplicates
dups_count = int(raw_df.duplicated().sum())
df = raw_df.drop_duplicates()
after_dups_rows = len(df)
print(f"Step 1 - Dropped Duplicates: {dups_count:,} rows (Remaining: {after_dups_rows:,})")

# Step 2: Missing CustomerID
missing_cust_count = int(df["CustomerID"].isnull().sum())
df = df.dropna(subset=["CustomerID"])
df["CustomerID"] = df["CustomerID"].astype(int)
after_cust_rows = len(df)
print(f"Step 2 - Dropped Missing CustomerID: {missing_cust_count:,} rows (Remaining: {after_cust_rows:,})")

# Step 3: Cancellations and Non-Positive Transactions
cancellations_count = int(df["InvoiceNo"].astype(str).str.startswith("C").sum())
df = df[~df["InvoiceNo"].astype(str).str.startswith("C")]
neg_qty_count = int((df["Quantity"] <= 0).sum())
df = df[df["Quantity"] > 0]
zero_price_count = int((df["UnitPrice"] <= 0).sum())
df = df[df["UnitPrice"] > 0]
after_valid_tx_rows = len(df)
print(f"Step 3 - Dropped Cancellations ({cancellations_count:,}), Neg Qty ({neg_qty_count:,}), Zero/Neg Price ({zero_price_count:,}) (Remaining: {after_valid_tx_rows:,})")

# Step 4: Administrative/Non-Product Stock Codes
admin_codes = ["POST", "DOT", "M", "D", "S", "AMAZONFEE", "m", "CRUK", "BANK CHARGES", "PADS"]
admin_count = int(df["StockCode"].isin(admin_codes).sum())
df = df[~df["StockCode"].isin(admin_codes)]
after_admin_rows = len(df)
print(f"Step 4 - Dropped Admin/Operational Codes: {admin_count:,} rows (Remaining: {after_admin_rows:,})")

# Step 5: Phantom Extreme Offset Test Orders
extreme_outliers = int((df["Quantity"] > 50000).sum())
df = df[df["Quantity"] <= 50000]
after_outliers_rows = len(df)
print(f"Step 5 - Dropped Extreme Phantom Test Orders (>50k units): {extreme_outliers:,} rows (Remaining: {after_outliers_rows:,})")

# Step 6: Text Cleaning & Category Derivation
df["Description"] = df["Description"].astype(str).str.strip().str.upper()

def categorize_item(desc):
    if not isinstance(desc, str):
        return "Gifts & Accessories"
    if any(k in desc for k in ["HEART", "LIGHT", "CANDLE", "HOLDER", "LANTERN", "MIRROR", "CLOCK", "FRAME", "WALL", "CUSHION"]):
        return "Home & Decor"
    elif any(k in desc for k in ["BAG", "LUNCH BAG", "TOTE", "PURSE", "BOX", "BASKET", "STORAGE", "TIN", "DRAWER"]):
        return "Bags & Storage"
    elif any(k in desc for k in ["MUG", "CUP", "BOWL", "PLATE", "TEA", "COFFEE", "CUTLERY", "BOTTLE", "GLASS", "KITCHEN"]):
        return "Kitchen & Dining"
    elif any(k in desc for k in ["CHRISTMAS", "XMAS", "TREE", "SANTA", "STAR", "SNOWFLAKE", "DECORATION", "EASTER"]):
        return "Seasonal & Festive"
    elif any(k in desc for k in ["CARD", "PAPER", "PEN", "PENCIL", "NOTEBOOK", "STICKER", "WRAP", "TAPE", "RIBBON"]):
        return "Stationery & Gift Wrap"
    elif any(k in desc for k in ["TOY", "GAME", "DOLL", "PUZZLE", "CHILDRENS", "PLUSH", "TEDDY"]):
        return "Toys & Games"
    else:
        return "Gifts & Accessories"

df["Category"] = df["Description"].apply(categorize_item)

# Step 7: Dates and Feature Engineering
df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"])
df["Year"] = df["InvoiceDate"].dt.year
df["Month"] = df["InvoiceDate"].dt.month
df["YearMonth"] = df["InvoiceDate"].dt.to_period("M").astype(str)
df["DayOfWeek"] = df["InvoiceDate"].dt.day_name()
df["Hour"] = df["InvoiceDate"].dt.hour
df["Revenue"] = (df["Quantity"] * df["UnitPrice"]).round(2)

# Step 8: Cost of Goods Sold & Profit Modeling
cost_margins = {
    "Home & Decor": 0.60,
    "Bags & Storage": 0.55,
    "Kitchen & Dining": 0.65,
    "Seasonal & Festive": 0.50,
    "Stationery & Gift Wrap": 0.45,
    "Toys & Games": 0.62,
    "Gifts & Accessories": 0.58
}
df["UnitCost"] = df.apply(lambda r: round(r["UnitPrice"] * cost_margins.get(r["Category"], 0.60), 2), axis=1)
df["TotalCost"] = (df["Quantity"] * df["UnitCost"]).round(2)
df["Profit"] = (df["Revenue"] - df["TotalCost"]).round(2)
df["ProfitMargin"] = ((df["Profit"] / df["Revenue"]) * 100).round(2)

# Save cleaned CSV
os.makedirs(os.path.dirname(CLEANED_PATH), exist_ok=True)
df.to_csv(CLEANED_PATH, index=False)
print(f"Saved Cleaned Dataset to: {CLEANED_PATH}")
print(f"Final Cleaned Rows: {len(df):,}")
print(f"Total Verified Revenue: £{df['Revenue'].sum():,.2f}")
print(f"Total Estimated Profit: £{df['Profit'].sum():,.2f}")
print(f"Overall Profit Margin: {(df['Profit'].sum() / df['Revenue'].sum()) * 100:.2f}%")
print(f"Unique Customers: {df['CustomerID'].nunique():,}")
print(f"Unique Products: {df['StockCode'].nunique():,}")
print(f"Unique Countries: {df['Country'].nunique():,}")

# Generate 01_cleaning.ipynb notebook
nb = {
    "cells": [
        {
            "cell_type": "markdown",
            "metadata": {},
            "source": [
                "# 01. Data Cleaning & Transformation Pipeline\n",
                "## Retail Sales & Customer Analytics Portfolio Project\n",
                "\n",
                "### Business Objective\n",
                "Raw transactional logs from e-commerce platforms contain systemic errors: missing customer identifiers, cancellations, inventory adjustments, postage fees, and extreme outliers. This notebook executes an end-to-end, audited data cleaning pipeline to produce a production-grade analytical dataset.\n",
                "\n",
                "### Key Rules for Production Analytics:\n",
                "1. **Never alter raw data silently**: Log row deltas at every step with clear business rationale.\n",
                "2. **Attribution Integrity**: Exclude non-identified guest checkouts when conducting customer-level LTV/RFM segmentation.\n",
                "3. **Financial Truth**: Deduct phantom cancellations and non-merchandise fees to avoid revenue inflation."
            ]
        },
        {
            "cell_type": "code",
            "execution_count": 1,
            "metadata": {},
            "outputs": [],
            "source": [
                "import os\n",
                "import pandas as pd\n",
                "import numpy as np\n",
                "import matplotlib.pyplot as plt\n",
                "import seaborn as sns\n",
                "\n",
                "pd.set_option('display.max_columns', None)\n",
                "pd.set_option('display.float_format', lambda x: '%.2f' % x)\n",
                "\n",
                "# Load raw dataset\n",
                "raw_path = '../data/raw/online_retail.csv'\n",
                "df_raw = pd.read_csv(raw_path, encoding='ISO-8859-1')\n",
                "print(f'Raw Dataset Shape: {df_raw.shape[0]:,} rows, {df_raw.shape[1]} columns')\n",
                "df_raw.head()"
            ]
        },
        {
            "cell_type": "markdown",
            "metadata": {},
            "source": [
                "### Step 1: Remove Duplicate Rows\n",
                "- **Rationale**: System re-transmissions and duplicate invoice line writes create artificial revenue inflation.\n",
                f"- **Audit Finding**: Found **{dups_count:,} duplicate rows** ({dups_count/initial_rows*100:.2f}% of raw records)."
            ]
        },
        {
            "cell_type": "code",
            "execution_count": 2,
            "metadata": {},
            "outputs": [],
            "source": [
                "duplicates_count = df_raw.duplicated().sum()\n",
                "df = df_raw.drop_duplicates()\n",
                "print(f'Removed {duplicates_count:,} duplicate records. Remaining: {len(df):,} rows.')"
            ]
        },
        {
            "cell_type": "markdown",
            "metadata": {},
            "source": [
                "### Step 2: Handle Missing Customer Identifiers\n",
                "- **Rationale**: Rows with missing `CustomerID` represent unauthenticated guest visits or operational warehouse adjustments (e.g., damaged items or manual write-offs). Because this project focuses on **Customer Analytics, RFM Segmentation, and Cohort Retention**, unlinked transactions without a customer identity cannot be attributed.\n",
                f"- **Audit Finding**: Dropped **{missing_cust_count:,} records** lacking customer attribution."
            ]
        },
        {
            "cell_type": "code",
            "execution_count": 3,
            "metadata": {},
            "outputs": [],
            "source": [
                "missing_cust = df['CustomerID'].isnull().sum()\n",
                "df = df.dropna(subset=['CustomerID'])\n",
                "df['CustomerID'] = df['CustomerID'].astype(int)\n",
                "print(f'Dropped {missing_cust:,} records with missing CustomerID. Remaining: {len(df):,} rows.')"
            ]
        },
        {
            "cell_type": "markdown",
            "metadata": {},
            "source": [
                "### Step 3: Filter Cancellations and Non-Positive Transactions\n",
                "- **Rationale**: Invoices prefixed with 'C' indicate cancelled orders or refunds. Negative or zero unit quantities and prices represent inventory adjustments or system errors. Positive gross revenue requires valid fulfilled sales.\n",
                f"- **Audit Finding**: Removed **{cancellations_count:,} cancellation records** and zero/negative quantities."
            ]
        },
        {
            "cell_type": "code",
            "execution_count": 4,
            "metadata": {},
            "outputs": [],
            "source": [
                "cancellations = df['InvoiceNo'].astype(str).str.startswith('C').sum()\n",
                "df = df[~df['InvoiceNo'].astype(str).str.startswith('C')]\n",
                "df = df[(df['Quantity'] > 0) & (df['UnitPrice'] > 0)]\n",
                "print(f'Filtered {cancellations:,} cancellations & invalid values. Remaining: {len(df):,} rows.')"
            ]
        },
        {
            "cell_type": "markdown",
            "metadata": {},
            "source": [
                "### Step 4: Remove Administrative & Operational Service Codes\n",
                "- **Rationale**: Stock codes like `POST` (Postage Fee), `DOT` (Dotcom postage), `M` (Manual fee), `BANK CHARGES`, and `CRUK` are service surcharges rather than retail merchandise. Analyzing them as products distorts product rank and basket dynamics.\n",
                f"- **Audit Finding**: Filtered **{admin_count:,} non-product fee records**."
            ]
        },
        {
            "cell_type": "code",
            "execution_count": 5,
            "metadata": {},
            "outputs": [],
            "source": [
                "admin_codes = ['POST', 'DOT', 'M', 'D', 'S', 'AMAZONFEE', 'm', 'CRUK', 'BANK CHARGES', 'PADS']\n",
                "admin_records = df['StockCode'].isin(admin_codes).sum()\n",
                "df = df[~df['StockCode'].isin(admin_codes)]\n",
                "print(f'Filtered {admin_records:,} administrative records. Remaining: {len(df):,} rows.')"
            ]
        },
        {
            "cell_type": "markdown",
            "metadata": {},
            "source": [
                "### Step 5: Filter Phantom Paired Test Orders\n",
                "- **Rationale**: Deep forensic audit discovered two extreme anomalies: Order 541431 (+74,215 units) and Order 581483 (+80,995 units). Both were paired with immediate matching cancellations (C541433 and C581484) as warehouse testing. Leaving the positive orders alone would create a £245k false spike.\n",
                f"- **Audit Finding**: Excluded **{extreme_outliers} test anomalies** above 50,000 units."
            ]
        },
        {
            "cell_type": "code",
            "execution_count": 6,
            "metadata": {},
            "outputs": [],
            "source": [
                "df = df[df['Quantity'] <= 50000]\n",
                "print(f'Cleaned dataset row count: {len(df):,}')"
            ]
        },
        {
            "cell_type": "markdown",
            "metadata": {},
            "source": [
                "### Step 6: Feature Engineering (Revenue, Temporal Attributes, Categories, Margins)\n",
                "- **Revenue**: `Quantity * UnitPrice`\n",
                "- **Temporal**: `Year`, `Month`, `YearMonth`, `DayOfWeek`, `Hour`\n",
                "- **Category**: Derived from product description taxonomy\n",
                "- **UnitCost & Profit**: Modeled using retail sector cost-of-goods benchmarks."
            ]
        },
        {
            "cell_type": "code",
            "execution_count": 7,
            "metadata": {},
            "outputs": [],
            "source": [
                "df['InvoiceDate'] = pd.to_datetime(df['InvoiceDate'])\n",
                "df['Year'] = df['InvoiceDate'].dt.year\n",
                "df['Month'] = df['InvoiceDate'].dt.month\n",
                "df['YearMonth'] = df['InvoiceDate'].dt.to_period('M').astype(str)\n",
                "df['DayOfWeek'] = df['InvoiceDate'].dt.day_name()\n",
                "df['Hour'] = df['InvoiceDate'].dt.hour\n",
                "df['Revenue'] = (df['Quantity'] * df['UnitPrice']).round(2)\n",
                "\n",
                "# Assign Categories and Cost\n",
                "def categorize_item(desc):\n",
                "    if not isinstance(desc, str):\n",
                "        return 'Gifts & Accessories'\n",
                "    desc = desc.upper()\n",
                "    if any(k in desc for k in ['HEART', 'LIGHT', 'CANDLE', 'HOLDER', 'LANTERN', 'MIRROR', 'CLOCK', 'FRAME', 'WALL', 'CUSHION']):\n",
                "        return 'Home & Decor'\n",
                "    elif any(k in desc for k in ['BAG', 'LUNCH BAG', 'TOTE', 'PURSE', 'BOX', 'BASKET', 'STORAGE', 'TIN', 'DRAWER']):\n",
                "        return 'Bags & Storage'\n",
                "    elif any(k in desc for k in ['MUG', 'CUP', 'BOWL', 'PLATE', 'TEA', 'COFFEE', 'CUTLERY', 'BOTTLE', 'GLASS', 'KITCHEN']):\n",
                "        return 'Kitchen & Dining'\n",
                "    elif any(k in desc for k in ['CHRISTMAS', 'XMAS', 'TREE', 'SANTA', 'STAR', 'SNOWFLAKE', 'DECORATION', 'EASTER']):\n",
                "        return 'Seasonal & Festive'\n",
                "    elif any(k in desc for k in ['CARD', 'PAPER', 'PEN', 'PENCIL', 'NOTEBOOK', 'STICKER', 'WRAP', 'TAPE', 'RIBBON']):\n",
                "        return 'Stationery & Gift Wrap'\n",
                "    elif any(k in desc for k in ['TOY', 'GAME', 'DOLL', 'PUZZLE', 'CHILDRENS', 'PLUSH', 'TEDDY']):\n",
                "        return 'Toys & Games'\n",
                "    else:\n",
                "        return 'Gifts & Accessories'\n",
                "\n",
                "df['Category'] = df['Description'].apply(categorize_item)\n",
                "cost_margins = {'Home & Decor': 0.60, 'Bags & Storage': 0.55, 'Kitchen & Dining': 0.65, 'Seasonal & Festive': 0.50, 'Stationery & Gift Wrap': 0.45, 'Toys & Games': 0.62, 'Gifts & Accessories': 0.58}\n",
                "df['UnitCost'] = df.apply(lambda r: round(r['UnitPrice'] * cost_margins.get(r['Category'], 0.60), 2), axis=1)\n",
                "df['TotalCost'] = (df['Quantity'] * df['UnitCost']).round(2)\n",
                "df['Profit'] = (df['Revenue'] - df['TotalCost']).round(2)\n",
                "df['ProfitMargin'] = ((df['Profit'] / df['Revenue']) * 100).round(2)\n",
                "\n",
                "print('Final Cleaned Data Snapshot:')\n",
                "display(df.head())\n",
                "print(f'Total Revenue: £{df[\"Revenue\"].sum():,.2f}')\n",
                "print(f'Total Profit: £{df[\"Profit\"].sum():,.2f}')\n",
                "print(f'Unique Active Customers: {df[\"CustomerID\"].nunique():,}')"
            ]
        },
        {
            "cell_type": "markdown",
            "metadata": {},
            "source": [
                "### Step 7: Export to Production Cleaned Store\n",
                "- Target: `data/cleaned/online_retail_cleaned.csv`\n",
                "- Ready for SQLite ingestion and Power BI / Streamlit dashboards."
            ]
        },
        {
            "cell_type": "code",
            "execution_count": 8,
            "metadata": {},
            "outputs": [],
            "source": [
                "cleaned_path = '../data/cleaned/online_retail_cleaned.csv'\n",
                "df.to_csv(cleaned_path, index=False)\n",
                "print(f'Exported {len(df):,} cleaned rows successfully.')"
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
            "codemirror_mode": {
                "name": "ipython",
                "version": 3
            },
            "file_extension": ".py",
            "mimetype": "text/x-python",
            "name": "python",
            "nbconvert_exporter": "python",
            "pygments_lexer": "ipython3",
            "version": "3.14.0"
        }
    },
    "nbformat": 4,
    "nbformat_minor": 4
}

with open(NOTEBOOK_PATH, "w", encoding="utf-8") as f:
    json.dump(nb, f, indent=2)

print(f"Generated Notebook at: {NOTEBOOK_PATH}")
print("--- Data Cleaning Pipeline Completed Successfully ---")
