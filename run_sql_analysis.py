import os
import sqlite3
import pandas as pd

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CLEANED_CSV = os.path.join(BASE_DIR, "data", "cleaned", "online_retail_cleaned.csv")
DB_PATH = os.path.join(BASE_DIR, "data", "retail_database.db")
SQL_FILE = os.path.join(BASE_DIR, "sql", "queries.sql")

print("--- Initializing SQLite Database & Ingestion ---")
df = pd.read_csv(CLEANED_CSV)
print(f"Loaded {len(df):,} rows from cleaned dataset.")

# Connect to SQLite
if os.path.exists(DB_PATH):
    os.remove(DB_PATH)
conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

# 1. Main Fact Table: transactions
df.to_sql("transactions", conn, if_exists="replace", index=False)
print("Fact table 'transactions' created.")

# 2. Dimension Table: customers
customers_df = df.groupby(["CustomerID", "Country"]).agg(
    FirstPurchaseDate=("InvoiceDate", "min"),
    LastPurchaseDate=("InvoiceDate", "max"),
    TotalOrders=("InvoiceNo", "nunique"),
    LifetimeSpent=("Revenue", "sum")
).reset_index()
customers_df.to_sql("customers", conn, if_exists="replace", index=False)
print(f"Dimension table 'customers' created ({len(customers_df):,} customers).")

# 3. Dimension Table: products
products_df = df.groupby(["StockCode", "Category"]).agg(
    Description=("Description", "first"),
    AvgUnitPrice=("UnitPrice", "mean"),
    TotalUnitsSold=("Quantity", "sum")
).reset_index()
products_df.to_sql("products", conn, if_exists="replace", index=False)
print(f"Dimension table 'products' created ({len(products_df):,} products).")

# Create indexes for high-speed analytical querying
cursor.execute("CREATE INDEX idx_trans_cust ON transactions(CustomerID);")
cursor.execute("CREATE INDEX idx_trans_date ON transactions(InvoiceDate);")
cursor.execute("CREATE INDEX idx_trans_stock ON transactions(StockCode);")
cursor.execute("CREATE INDEX idx_trans_ym ON transactions(YearMonth);")
conn.commit()

# Define SQL Queries
queries_sql_content = """-- ====================================================================
-- Retail Sales & Customer Analytics - SQL Portfolio Queries
-- Engine: SQLite / ANSI SQL Compliant
-- Author: Senior Data Analyst
-- Description: 11 Business-Oriented Analytical SQL Queries
-- ====================================================================

-- --------------------------------------------------------------------
-- QUERY 1: Executive KPI Summary (Total Revenue, Profit, Orders, AOV)
-- Business Purpose: High-level financial performance scorecard for C-suite.
-- --------------------------------------------------------------------
SELECT 
    COUNT(DISTINCT InvoiceNo) AS Total_Orders,
    COUNT(DISTINCT CustomerID) AS Total_Active_Customers,
    SUM(Quantity) AS Total_Units_Sold,
    ROUND(SUM(Revenue), 2) AS Total_Revenue_GBP,
    ROUND(SUM(Profit), 2) AS Total_Profit_GBP,
    ROUND(AVG(Revenue), 2) AS Avg_Order_Line_Value,
    ROUND(SUM(Revenue) / COUNT(DISTINCT InvoiceNo), 2) AS Avg_Order_Value_AOV,
    ROUND((SUM(Profit) / SUM(Revenue)) * 100, 2) AS Gross_Profit_Margin_Pct
FROM transactions;

-- --------------------------------------------------------------------
-- QUERY 2: Top 10 Best-Selling Products by Revenue & Volume
-- Business Purpose: Identify hero merchandise driving core cash flow.
-- --------------------------------------------------------------------
SELECT 
    StockCode,
    Description,
    Category,
    SUM(Quantity) AS Units_Sold,
    ROUND(SUM(Revenue), 2) AS Total_Revenue_GBP,
    ROUND(SUM(Profit), 2) AS Total_Profit_GBP,
    ROUND((SUM(Profit) / SUM(Revenue)) * 100, 2) AS Margin_Pct
FROM transactions
GROUP BY StockCode, Description, Category
ORDER BY Total_Revenue_GBP DESC
LIMIT 10;

-- --------------------------------------------------------------------
-- QUERY 3: Category-Level Performance & Profitability Analysis
-- Business Purpose: Evaluate which product lines generate optimal gross margins.
-- --------------------------------------------------------------------
SELECT 
    Category,
    COUNT(DISTINCT StockCode) AS Unique_SKUs,
    COUNT(DISTINCT InvoiceNo) AS Total_Transactions,
    SUM(Quantity) AS Total_Quantity,
    ROUND(SUM(Revenue), 2) AS Total_Revenue_GBP,
    ROUND(SUM(Profit), 2) AS Total_Profit_GBP,
    ROUND((SUM(Profit) / SUM(Revenue)) * 100, 2) AS Margin_Pct,
    ROUND((SUM(Revenue) * 100.0) / (SELECT SUM(Revenue) FROM transactions), 2) AS Revenue_Share_Pct
FROM transactions
GROUP BY Category
ORDER BY Total_Revenue_GBP DESC;

-- --------------------------------------------------------------------
-- QUERY 4: Regional Market Penetration & Revenue (Top 10 Countries)
-- Business Purpose: Assess geographic concentration and international expansion.
-- --------------------------------------------------------------------
SELECT 
    Country,
    COUNT(DISTINCT CustomerID) AS Active_Customers,
    COUNT(DISTINCT InvoiceNo) AS Order_Count,
    ROUND(SUM(Revenue), 2) AS Total_Revenue_GBP,
    ROUND(SUM(Profit), 2) AS Total_Profit_GBP,
    ROUND(SUM(Revenue) / COUNT(DISTINCT InvoiceNo), 2) AS Country_AOV,
    ROUND((SUM(Revenue) * 100.0) / (SELECT SUM(Revenue) FROM transactions), 2) AS Global_Revenue_Share_Pct
FROM transactions
GROUP BY Country
ORDER BY Total_Revenue_GBP DESC
LIMIT 10;

-- --------------------------------------------------------------------
-- QUERY 5: Monthly Revenue Trend with Cumulative Running Total (Window Function)
-- Business Purpose: Track monthly sales trajectory and year-to-date acceleration.
-- --------------------------------------------------------------------
SELECT 
    YearMonth,
    COUNT(DISTINCT InvoiceNo) AS Monthly_Orders,
    ROUND(SUM(Revenue), 2) AS Monthly_Revenue_GBP,
    ROUND(SUM(Profit), 2) AS Monthly_Profit_GBP,
    ROUND(SUM(SUM(Revenue)) OVER (ORDER BY YearMonth ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW), 2) AS Cumulative_Running_Revenue_GBP
FROM transactions
GROUP BY YearMonth
ORDER BY YearMonth ASC;

-- --------------------------------------------------------------------
-- QUERY 6: Customer Revenue Ranking (Window Function: DENSE_RANK)
-- Business Purpose: Rank top tier buyers for VIP loyalty tiering and retention.
-- --------------------------------------------------------------------
SELECT 
    CustomerID,
    Country,
    COUNT(DISTINCT InvoiceNo) AS Total_Orders,
    SUM(Quantity) AS Total_Units_Purchased,
    ROUND(SUM(Revenue), 2) AS Total_Spend_GBP,
    ROUND(AVG(Revenue), 2) AS Avg_Spend_Per_Item,
    DENSE_RANK() OVER (ORDER BY SUM(Revenue) DESC) AS Revenue_Rank
FROM transactions
GROUP BY CustomerID, Country
ORDER BY Revenue_Rank ASC
LIMIT 15;

-- --------------------------------------------------------------------
-- QUERY 7: Month-over-Month (MoM) Growth Analysis (Window Function: LAG)
-- Business Purpose: Detect revenue deceleration or seasonal velocity shifts.
-- --------------------------------------------------------------------
WITH MonthlySales AS (
    SELECT 
        YearMonth,
        ROUND(SUM(Revenue), 2) AS Current_Month_Revenue
    FROM transactions
    GROUP BY YearMonth
)
SELECT 
    YearMonth,
    Current_Month_Revenue,
    LAG(Current_Month_Revenue, 1) OVER (ORDER BY YearMonth) AS Prior_Month_Revenue,
    ROUND(
        ((Current_Month_Revenue - LAG(Current_Month_Revenue, 1) OVER (ORDER BY YearMonth)) 
        / LAG(Current_Month_Revenue, 1) OVER (ORDER BY YearMonth)) * 100, 
        2
    ) AS MoM_Growth_Pct
FROM MonthlySales
ORDER BY YearMonth ASC;

-- --------------------------------------------------------------------
-- QUERY 8: Pareto 80/20 Customer Quintile Analysis (CTE + NTILE Window Function)
-- Business Purpose: Quantify customer concentration risk across 5 tiers (NTILE 1 = Top 20%).
-- --------------------------------------------------------------------
WITH CustomerSpend AS (
    SELECT 
        CustomerID,
        SUM(Revenue) AS Total_Spend,
        NTILE(5) OVER (ORDER BY SUM(Revenue) DESC) AS Spend_Quintile
    FROM transactions
    GROUP BY CustomerID
),
TotalRevenueCTE AS (
    SELECT SUM(Total_Spend) AS Grand_Total FROM CustomerSpend
)
SELECT 
    Spend_Quintile,
    CASE 
        WHEN Spend_Quintile = 1 THEN 'Top 20% (VIP Whales)'
        WHEN Spend_Quintile = 2 THEN '2nd 20% (High Value)'
        WHEN Spend_Quintile = 3 THEN '3rd 20% (Mid Value)'
        WHEN Spend_Quintile = 4 THEN '4th 20% (Low Value)'
        ELSE 'Bottom 20% (One-Offs)'
    END AS Segment_Name,
    COUNT(CustomerID) AS Customer_Count,
    ROUND(SUM(Total_Spend), 2) AS Quintile_Revenue_GBP,
    ROUND((SUM(Total_Spend) * 100.0) / (SELECT Grand_Total FROM TotalRevenueCTE), 2) AS Revenue_Share_Pct
FROM CustomerSpend
GROUP BY Spend_Quintile
ORDER BY Spend_Quintile ASC;

-- --------------------------------------------------------------------
-- QUERY 9: Relational Multi-Table JOIN (Transactions + Customers + Products)
-- Business Purpose: Cross-relate customer tenure with product category preferences.
-- --------------------------------------------------------------------
SELECT 
    c.Country,
    p.Category,
    COUNT(DISTINCT t.InvoiceNo) AS Order_Count,
    COUNT(DISTINCT c.CustomerID) AS Customer_Count,
    ROUND(SUM(t.Revenue), 2) AS Total_Revenue_GBP,
    ROUND(AVG(t.Revenue), 2) AS Avg_Transaction_Value
FROM transactions t
INNER JOIN customers c ON t.CustomerID = c.CustomerID
INNER JOIN products p ON t.StockCode = p.StockCode
WHERE c.Country IN ('United Kingdom', 'Germany', 'France', 'EIRE')
GROUP BY c.Country, p.Category
ORDER BY c.Country, Total_Revenue_GBP DESC;

-- --------------------------------------------------------------------
-- QUERY 10: Repeat Purchase Frequency & Churn Vulnerability (CTE)
-- Business Purpose: Measure distribution of one-time buyers vs repeat brand loyalists.
-- --------------------------------------------------------------------
WITH OrderFrequencies AS (
    SELECT 
        CustomerID,
        COUNT(DISTINCT InvoiceNo) AS Order_Count,
        SUM(Revenue) AS Total_Spend
    FROM transactions
    GROUP BY CustomerID
)
SELECT 
    CASE 
        WHEN Order_Count = 1 THEN '1 Order (One-Time Buyer)'
        WHEN Order_Count BETWEEN 2 AND 3 THEN '2-3 Orders (Occasional)'
        WHEN Order_Count BETWEEN 4 AND 9 THEN '4-9 Orders (Frequent)'
        ELSE '10+ Orders (Super Loyal)'
    END AS Purchase_Frequency_Bracket,
    COUNT(CustomerID) AS Total_Customers,
    ROUND((COUNT(CustomerID) * 100.0) / (SELECT COUNT(*) FROM OrderFrequencies), 2) AS Customer_Pct,
    ROUND(SUM(Total_Spend), 2) AS Bracket_Revenue_GBP,
    ROUND((SUM(Total_Spend) * 100.0) / (SELECT SUM(Total_Spend) FROM OrderFrequencies), 2) AS Revenue_Pct
FROM OrderFrequencies
GROUP BY Purchase_Frequency_Bracket
ORDER BY Total_Customers DESC;

-- --------------------------------------------------------------------
-- QUERY 11: Top 1 Flagship SKU in Each Category (ROW_NUMBER Window Function)
-- Business Purpose: Find the #1 revenue-generating product for each department.
-- --------------------------------------------------------------------
WITH CategoryRankedProducts AS (
    SELECT 
        Category,
        StockCode,
        Description,
        ROUND(SUM(Revenue), 2) AS Total_Revenue_GBP,
        SUM(Quantity) AS Units_Sold,
        ROW_NUMBER() OVER (PARTITION BY Category ORDER BY SUM(Revenue) DESC) AS Cat_Rank
    FROM transactions
    GROUP BY Category, StockCode, Description
)
SELECT 
    Category,
    StockCode,
    Description,
    Total_Revenue_GBP,
    Units_Sold
FROM CategoryRankedProducts
WHERE Cat_Rank = 1
ORDER BY Total_Revenue_GBP DESC;
"""

with open(SQL_FILE, "w", encoding="utf-8") as f:
    f.write(queries_sql_content)
print(f"Saved queries to: {SQL_FILE}")

# Execute and display results
print("\n--- Running Queries Against SQLite ---")
query_blocks = [q.strip() for q in queries_sql_content.split(";") if q.strip() and not q.strip().startswith("--")]

for idx, q in enumerate(query_blocks, 1):
    # Extract comment title if available
    lines = q.split("\n")
    title = f"Query {idx}"
    for line in lines:
        if "QUERY " in line:
            title = line.strip().replace("-- ", "")
            break
    print(f"\n>>> Running: {title}")
    res_df = pd.read_sql_query(q, conn)
    print(res_df.to_string(index=False))

conn.close()
print("\n--- All 11 SQL Queries Executed Successfully ---")
