# Power BI Dashboard Implementation Guide

This guide provides step-by-step instructions to build the **Online Retail RFM Customer Segmentation** Power BI report (`.pbix`) from the cleaned datasets and verified RFM outputs, matching every KPI in `reports/kpis.json`.

---

## 1. Load Data into Power BI Desktop

1. Open **Power BI Desktop** and select **Get Data -> Text/CSV**.
2. Load the following four CSV files:
   - `data/clean/customers.csv` -> rename query to `Dim_Customers`
   - `data/clean/products.csv` -> rename query to `Dim_Products`
   - `data/clean/transactions.csv` -> rename query to `Fact_Transactions`
   - `reports/sql_outputs/01_customer_rfm_segments.csv` -> rename query to `Dim_RFM_Segments`
3. In **Power Query Editor** (**Transform Data**):
   - Confirm `Fact_Transactions[InvoiceDate]` has type **Date/Time**, and add a pure **Date** column (`OrderDate`) via **Add Column -> Date -> Date Only**.
   - Confirm `Fact_Transactions[Quantity]` is **Whole Number**, and `UnitPrice` and `TotalAmount` are **Decimal Number** (or Fixed Decimal Currency).
   - Ensure `Dim_RFM_Segments[rfm_code]` stays **Text** (so leading characters are preserved) and `recency_days`, `frequency`, `r_score`, `f_score`, `m_score` are **Whole Number**.
   - Click **Close & Apply**.
4. Create a **Date Dimension Table** (`Dim_Date`) using **Modeling -> New Table**:

```dax
Dim_Date =
ADDCOLUMNS (
    CALENDAR ( MIN ( Fact_Transactions[OrderDate] ), MAX ( Fact_Transactions[OrderDate] ) ),
    "Year", YEAR ( [Date] ),
    "Quarter", "Q" & FORMAT ( [Date], "Q" ),
    "MonthNumber", MONTH ( [Date] ),
    "MonthName", FORMAT ( [Date], "MMMM" ),
    "YearMonth", FORMAT ( [Date], "YYYY-MM" ),
    "DayOfWeek", FORMAT ( [Date], "ddd" )
)
```
   - Mark `Dim_Date` as a **Date Table** using `[Date]`.
   - Sort `Dim_Date[MonthName]` by `MonthNumber` and `Dim_Date[YearMonth]` chronologically.

---

## 2. Configure the Star Schema (Model View)

Switch to **Model View** and verify/create the following relationships (Single-direction filter propagation from Dimensions to Fact):

| From Table (One) | Column | To Table (Many / One) | Column | Cardinality | Filter Direction |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `Dim_Customers` | `CustomerID` | `Fact_Transactions` | `CustomerID` | `1 : *` | Single |
| `Dim_Products` | `StockCode` | `Fact_Transactions` | `StockCode` | `1 : *` | Single |
| `Dim_Date` | `Date` | `Fact_Transactions` | `OrderDate` | `1 : *` | Single |
| `Dim_Customers` | `CustomerID` | `Dim_RFM_Segments` | `customer_id` | `1 : 1` | Both (or `Dim_RFM_Segments` -> `Dim_Customers` Single so segment slicers filter `Fact_Transactions`) |

> **Tip:** Set the relationship between `Dim_RFM_Segments[customer_id]` and `Dim_Customers[CustomerID]` so selecting an RFM segment on a slicer filters `Dim_Customers` and cascades cleanly into `Fact_Transactions`.

---

## 3. Create Core DAX Measures

Create a dedicated `_Measures` table (**Enter Data -> blank table named `_Measures`**) and add the following DAX measures:

```dax
Total Revenue =
SUM ( Fact_Transactions[TotalAmount] )

Total Orders =
DISTINCTCOUNT ( Fact_Transactions[InvoiceNo] )

Active Customers =
DISTINCTCOUNT ( Fact_Transactions[CustomerID] )

Total Units Sold =
SUM ( Fact_Transactions[Quantity] )

Avg Order Value =
DIVIDE ( [Total Revenue], [Total Orders], 0 )

Avg Customer Lifetime Value =
DIVIDE ( [Total Revenue], [Active Customers], 0 )

Repeat Customers =
CALCULATE (
    COUNTROWS ( Dim_RFM_Segments ),
    Dim_RFM_Segments[frequency] >= 2
)

Repeat Customer Rate % =
DIVIDE ( [Repeat Customers], COUNTROWS ( Dim_RFM_Segments ), 0 )

Avg Recency Days =
AVERAGE ( Dim_RFM_Segments[recency_days] )

Avg Frequency =
AVERAGE ( Dim_RFM_Segments[frequency] )

Avg Monetary =
AVERAGE ( Dim_RFM_Segments[monetary] )

Revenue Share % =
DIVIDE (
    [Total Revenue],
    CALCULATE ( [Total Revenue], ALL ( Dim_RFM_Segments[segment] ) ),
    0
)
```

Format currency measures as `$#,##0.00` (or `$#,##0`), percentage measures as `0.00%`, and counts as `#,##0`.

---

## 4. Design the 3-Page Power BI Report

### Page 1: Executive Overview
- **Top Slicers (Horizontal):** `Dim_Date[Year]`, `Dim_Customers[Country]`, `Dim_Products[Category]`.
- **Top KPI Row (4 Cards):** `Active Customers`, `Total Revenue`, `Total Orders`, `Avg Order Value`.
- **Main Visuals:**
  - **Line Chart:** `Dim_Date[YearMonth]` (X-axis) vs. `[Total Revenue]` (Y-axis) with data labels or trend line.
  - **Clustered Bar Chart:** `Dim_Customers[Country]` vs. `[Total Revenue]` sorted descending.
  - **Donut / Bar Chart:** `Dim_Products[Category]` vs. `[Total Revenue]` and `[Revenue Share %]`.

### Page 2: RFM Segmentation Deep Dive
- **Top Slicers:** `Dim_RFM_Segments[segment]`, `Dim_Customers[Country]`.
- **Visuals:**
  - **Clustered Column / Bar Chart:** `Dim_RFM_Segments[segment]` vs. `COUNTROWS(Dim_RFM_Segments)` (Customer Count) and `[Total Revenue]`.
  - **Scatter Chart:** X-axis `Avg Recency Days`, Y-axis `Avg Monetary`, Size `Avg Frequency`, Legend `Dim_RFM_Segments[segment]`, Details `Dim_RFM_Segments[customer_id]`.
  - **Matrix / Summary Table:** Rows = `Dim_RFM_Segments[segment]`; Values = `Active Customers`, `[Total Revenue]`, `[Revenue Share %]`, `[Avg Recency Days]`, `[Avg Frequency]`, `[Avg Monetary]`.

### Page 3: Customer Drill-Through Page
1. Create a third page named **Customer Detail**.
2. In the **Visualizations** pane, drag `Dim_RFM_Segments[customer_id]` (and/or `Dim_Customers[CustomerID]`) into the **Drill through** fields well. Power BI automatically adds a **Back** button.
3. Add page visuals:
   - **Multi-Row Card (Customer Profile):** `customer_id`, `customer_name`, `country`, `segment`, `rfm_code`.
   - **4 KPI Cards:** `recency_days`, `frequency`, `monetary`, `[Avg Order Value]`.
   - **Order History Table:** `Fact_Transactions[InvoiceNo]`, `Fact_Transactions[OrderDate]`, `Dim_Products[Category]`, `Dim_Products[Description]`, `Fact_Transactions[Quantity]`, `Fact_Transactions[TotalAmount]`.
4. Test by right-clicking any customer in Page 2's scatter plot or table -> **Drill through -> Customer Detail**.

---

## 5. Save and Validate

1. Cross-check Page 1 KPI card totals (`Active Customers`, `Total Revenue`, `Total Orders`, `Avg Order Value`) and Page 2 segment breakdown against the exact values in `reports/kpis.json`.
2. Save the completed Power BI workbook as `reports/RFM_Customer_Segmentation.pbix`.
