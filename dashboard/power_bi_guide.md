# Power BI Dashboard Implementation Guide
**Project**: Retail Sales & Customer Analytics  
**Files Needed**:
1. `data/cleaned/online_retail_cleaned.csv` (Main fact table)
2. `data/cleaned/customer_rfm_segments.csv` (Customer dimension table)
3. `dashboard/dax_measures.txt` (Ready DAX formulas)

---

## Step 1: Import Data into Power BI Desktop
1. Open **Power BI Desktop**.
2. Click **Get Data** -> Select **Text/CSV**.
3. Browse and select:
   - `retail-analytics-project\data\cleaned\online_retail_cleaned.csv`
   - Click **Transform Data** (Power Query).
4. Verify Data Types in Power Query:
   - `InvoiceNo`: Text
   - `StockCode`: Text
   - `Description`: Text
   - `Quantity`: Whole Number
   - `InvoiceDate`: Date/Time
   - `UnitPrice`: Decimal Number
   - `CustomerID`: Whole Number
   - `Country`: Text
   - `Category`: Text
   - `Revenue`: Decimal Number
   - `Profit`: Decimal Number
5. Click **New Source** -> **Text/CSV** -> Select `customer_rfm_segments.csv`.
6. Click **Close & Apply**.

---

## Step 2: Establish Data Model Relationship (Model View)
1. In Power BI, go to the **Model View** (left sidebar, 3rd icon).
2. Drag `CustomerID` from `customer_rfm_segments` to `CustomerID` in `online_retail_cleaned`.
3. Set Cardinality: **One to Many (1:*)**
   - `customer_rfm_segments` (1) ---> `online_retail_cleaned` (*)
   - Cross-filter direction: **Single** or **Both**.

---

## Step 3: Create a Dedicated Measures Table
1. On the **Home** tab, click **Enter Data**.
2. Name the table `_AllMeasures` and click **Load**.
3. Right-click `_AllMeasures` in the Data pane -> Select **New Measure**.
4. Copy and paste the DAX measures from `dashboard/dax_measures.txt`:
   - `Total Revenue`
   - `Total Profit`
   - `Profit Margin %` (Format as **Percentage** with 1 decimal)
   - `Total Orders`
   - `Total Customers`
   - `AOV` (Format as **Currency £**)
   - `Revenue Prior Month`
   - `MoM Revenue Growth %` (Format as **Percentage**)
   - `Champions Revenue`
   - `% Revenue from Champions` (Format as **Percentage**)

---

## Step 4: 1-Page Executive Dashboard Layout

### 1. Canvas Settings:
- Wallpaper: Light Gray (`#F8FAFC`) or Pure White.
- Page Size: 16:9 Standard (1280 x 720).

### 2. Header & Slicers (Top Ribbon):
- **Title**: *Retail Sales & Customer Analytics Executive Cockpit* (Font: Segoe UI Bold, 20pt, Dark Navy).
- **Slicers (Dropdown or Tile)**:
  - `online_retail_cleaned[Year]`
  - `online_retail_cleaned[Category]`
  - `online_retail_cleaned[Country]`

### 3. Top Row: 5 KPI Card Visuals
Create 5 **Card** visuals side-by-side:
1. **Total Revenue**: `[Total Revenue]` -> Displays `£8.5M`
2. **Gross Profit**: `[Total Profit]` with sub-text `42.4% Margin`
3. **Total Orders**: `[Total Orders]` -> Displays `18.4K`
4. **Active Customers**: `[Total Customers]` -> Displays `4,333`
5. **AOV**: `[AOV]` -> Displays `£461.8`

### 4. Middle Section (Charts):
- **Chart 1 (Left - Line & Clustered Column Chart)**:
  - X-axis: `online_retail_cleaned[YearMonth]`
  - Column Y-axis: `[Total Revenue]`
  - Line Y-axis: `[Total Profit]`
  - Title: *Monthly Revenue & Gross Profit Trajectory*
- **Chart 2 (Right - Clustered Bar Chart)**:
  - Y-axis: `online_retail_cleaned[Description]` (Filtered to Top 10 by `[Total Revenue]`)
  - X-axis: `[Total Revenue]`
  - Title: *Top 10 Best-Selling SKUs*

### 5. Bottom Section:
- **Chart 3 (Bottom Left - Donut Chart)**:
  - Legend: `online_retail_cleaned[Category]`
  - Values: `[Total Revenue]`
  - Title: *Revenue Share by Department*
- **Chart 4 (Bottom Center - Stacked Column Chart or Treemap)**:
  - Category / Legend: `customer_rfm_segments[Segment]`
  - Values: `[Total Revenue]` and `[Total Customers]`
  - Title: *Customer RFM Segments (Champions vs At-Risk)*
- **Chart 5 (Bottom Right - Clustered Bar Chart)**:
  - Y-axis: `online_retail_cleaned[Country]` (Top 5: UK, Netherlands, EIRE, Germany, France)
  - X-axis: `[Total Revenue]`
  - Tooltips: `[AOV]`

---

## Step 5: Exporting for Portfolio & Resume
1. In Power BI Desktop, click **File** -> **Export** -> **Export to PDF**.
2. Take a high-resolution screenshot (using Snipping Tool / Windows Key + Shift + S).
3. Save the screenshot in:
   `retail-analytics-project/dashboard/power_bi_screenshot.png`
4. Upload to GitHub and attach to your LinkedIn featured section!
