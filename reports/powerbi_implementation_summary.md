# Power BI Implementation Summary (PBIP + TMDL + PBIR)

**Project File:** `E:\RFM-Customer-Segmentation\reports\RFM_Customer_Segmentation.pbip`  
**Semantic Model:** `E:\RFM-Customer-Segmentation\reports\RFM_Customer_Segmentation.SemanticModel\` (TMDL `version 4.0`, `compatibilityLevel: 1567`)  
**Report Definition:** `E:\RFM-Customer-Segmentation\reports\RFM_Customer_Segmentation.Report\` (PBIR `version 4.0`, `versionMetadata 2.0.0`)  
**Generator & Validator Scripts:** [src/05_build_pbip.py](../src/05_build_pbip.py), [src/06_validate_pbip.py](../src/06_validate_pbip.py)

---

## 1. Imported Datasets & Semantic Model Tables (6 Tables)

| Power BI Table | Source / Partition Type | Rows | Key Columns & Types |
| :--- | :--- | ---: | :--- |
| `Dim_Customers` | M Import (`data/clean/customers.csv`) | 1,000 | `CustomerID` (Text, Key), `CustomerName`, `Email`, `Country`, `SignupDate` (`dateTime` / `date` in M) |
| `Dim_Products` | M Import (`data/clean/products.csv`) | 120 | `StockCode` (Text, Key), `Description`, `Category`, `UnitPrice` (`double`, USD) |
| `Fact_Transactions` | M Import (`data/clean/transactions.csv`) | 15,028 | `InvoiceNo` (Text), `StockCode` (Text), `Quantity` (`int64`), `InvoiceDate` (`dateTime`), `OrderDate` (`DateTime.Date([InvoiceDate])` in M), `UnitPrice`, `CustomerID` (Text), `Country`, `TotalAmount` (`double`, USD) |
| `Dim_RFM_Segments` | M Import (`reports/sql_outputs/01_customer_rfm_segments.csv`) | 996 | `customer_id` (Text, Key), `customer_name`, `country`, `recency_days` (`int64`), `frequency` (`int64`), `monetary` (`double`, USD), `r_score`/`f_score`/`m_score` (`int64`), `rfm_code` (Text), `segment` |
| `Dim_Date` | DAX Calculated Table (`dataCategory: Time`) | 723 | `Date` (Key), `Year`, `Quarter`, `MonthNumber`, `MonthName` (sorted by `MonthNumber`), `YearMonth` (`yyyy-MM`), `DayOfWeek` |
| `_Measures` | Empty M Table (`_Placeholder` hidden) | 0 | Houses all 12 formatted DAX measures |

> **4 Inactive Customer Note:** `Dim_Customers` holds `1,000` master customers while `Fact_Transactions` and `Dim_RFM_Segments` hold `996` active customers (`4` customers had only invalid rows dropped during cleaning). `Active Customers` uses `DISTINCTCOUNT(Fact_Transactions[CustomerID])`, producing `996`.

---

## 2. Star Schema Relationships (4 Relationships)

| From Table & Column | To Table & Column | Cardinality | Cross-Filter Direction |
| :--- | :--- | :--- | :--- |
| `Fact_Transactions[CustomerID]` | `Dim_Customers[CustomerID]` | `many : one` | `oneDirection` (Single) |
| `Fact_Transactions[StockCode]` | `Dim_Products[StockCode]` | `many : one` | `oneDirection` (Single) |
| `Fact_Transactions[OrderDate]` | `Dim_Date[Date]` | `many : one` | `oneDirection` (Single) |
| `Dim_RFM_Segments[customer_id]` | `Dim_Customers[CustomerID]` | `one : one` | `bothDirections` (Bidirectional) |

---

## 3. DAX Measures (`_Measures` — 12 Measures)

| Measure | Format String | Purpose |
| :--- | :--- | :--- |
| `Total Revenue` | `\$#,0.00;(\$#,0.00);\$#,0.00` | `SUM(Fact_Transactions[TotalAmount])` |
| `Total Orders` | `#,0` | `DISTINCTCOUNT(Fact_Transactions[InvoiceNo])` |
| `Active Customers` | `#,0` | `DISTINCTCOUNT(Fact_Transactions[CustomerID])` |
| `Total Units Sold` | `#,0` | `SUM(Fact_Transactions[Quantity])` |
| `Avg Order Value` | `\$#,0.00;(\$#,0.00);\$#,0.00` | `DIVIDE([Total Revenue], [Total Orders], 0)` |
| `Avg Customer Lifetime Value` | `\$#,0.00;(\$#,0.00);\$#,0.00` | `DIVIDE([Total Revenue], [Active Customers], 0)` |
| `Repeat Customers` | `#,0` | `CALCULATE(COUNTROWS(Dim_RFM_Segments), Dim_RFM_Segments[frequency] >= 2)` |
| `Repeat Customer Rate %` | `0.00%` | `DIVIDE([Repeat Customers], COUNTROWS(Dim_RFM_Segments), 0)` |
| `Avg Recency Days` | `#,0` | `AVERAGE(Dim_RFM_Segments[recency_days])` |
| `Avg Frequency` | `#,0.00` | `AVERAGE(Dim_RFM_Segments[frequency])` |
| `Avg Monetary` | `\$#,0.00;(\$#,0.00);\$#,0.00` | `AVERAGE(Dim_RFM_Segments[monetary])` |
| `Revenue Share %` | `0.00%` | `DIVIDE([Total Revenue], CALCULATE([Total Revenue], ALL(Dim_RFM_Segments[segment])), 0)` |

---

## 4. Completed Report Pages (`27` Visuals Total, `1280x720`, Navy/Teal Theme)

1. **Executive Overview (`11` visuals):**
   - Navy banner (`ONLINE RETAIL | CUSTOMER ANALYTICS — Revenue Performance & RFM Customer Segmentation`)
   - 3 dropdown slicers (`Dim_Date[Year]`, `Dim_Customers[Country]`, `Dim_Products[Category]`)
   - 4 KPI cards (`Active Customers`, `Total Revenue`, `Total Orders`, `Avg Order Value`)
   - `lineChart` (`Dim_Date[YearMonth]` vs. `[Total Revenue]`), `clusteredBarChart` (`Country` vs. `[Total Revenue]`), `donutChart` (`Category` vs. `[Total Revenue]`)
2. **RFM Analysis (`8` visuals):**
   - Navy banner + 2 dropdown slicers (`Dim_RFM_Segments[segment]`, `Dim_Customers[Country]`)
   - `clusteredBarChart` (`Customer Count by Segment`), `clusteredBarChart` (`Revenue by Segment`), `donutChart` (`Revenue Share by Segment`)
   - `scatterChart` at individual customer grain (`Category = customer_id`, `Series = segment`, `X = Avg Recency Days`, `Y = Avg Monetary`, `Size = Avg Frequency`)
   - `pivotTable` Matrix (`Rows = segment`; `Values = Active Customers, Total Revenue, Revenue Share %, Avg Recency Days, Avg Frequency, Avg Monetary`)
3. **Customer Detail (`8` visuals, Drill-Through on `Dim_RFM_Segments[customer_id]`):**
   - `actionButton` configured with `visualLink` `type: 'Back'`
   - Banner + `multiRowCard` (`customer_id`, `customer_name`, `country`, `segment`, `rfm_code`)
   - 4 KPI cards (`Avg Recency Days`, `Avg Frequency`, `Avg Monetary`, `Avg Order Value`)
   - `tableEx` Order History (`InvoiceNo`, `OrderDate`, `Category`, `Description`, `Quantity`, `TotalAmount`)

---

## 5. Limitations & Remaining Manual Step

- **`.pbix` Binary Export & Live Desktop Refresh:** Power BI Desktop has no headless CLI to compile a `.pbip` project into a `.pbix` binary or capture canvas screenshots without opening the GUI. All TMDL/PBIR definitions are complete and validated on disk; you only need to open `reports/RFM_Customer_Segmentation.pbip` in Power BI Desktop, click **Refresh** (if prompted to load CSVs), verify visuals, optionally apply cell background gradient conditional formatting on Page 2's Matrix in 2 clicks, and save as `.pbix` (**File -> Save as**).
