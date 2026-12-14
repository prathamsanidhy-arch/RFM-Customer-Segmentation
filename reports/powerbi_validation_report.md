# Power BI PBIP Validation Report

**Validated Project:** `E:\RFM-Customer-Segmentation\reports\RFM_Customer_Segmentation.pbip`  
**Validator Script:** [src/06_validate_pbip.py](../src/06_validate_pbip.py)  
**Validation Snapshot:** [reports/pbip_validation_snapshot.json](pbip_validation_snapshot.json)  
**Source of Truth:** [reports/kpis.json](kpis.json)

---

## 1. Structural & Schema Validation

| Check | Result | Verified Details |
| :--- | :--- | :--- |
| `.pbip` Root Entrypoint | PASS | Valid JSON (`version: 1.0`), schema `pbipProperties/1.0.0`, resolves to `RFM_Customer_Segmentation.Report` |
| `.SemanticModel` Config | PASS | Valid `definition.pbism` (`version: 4.0`), `.platform` (`SemanticModel`), `database.tmdl` (`compatibilityLevel: 1567`) |
| TMDL Tables & Indentation | PASS | `6` tables (`Dim_Customers`, `Dim_Products`, `Fact_Transactions`, `Dim_RFM_Segments`, `Dim_Date`, `_Measures`), tab-indented, all CSV paths resolve |
| TMDL Relationships | PASS | `4` valid relationships (`3` `many:one` `oneDirection`, `1` `one:one` `bothDirections`); zero ambiguous cycles |
| TMDL Measures | PASS | `12` DAX measures present with USD currency, percentage, integer, and decimal format strings |
| `.Report` PBIR Config | PASS | Valid `definition.pbir` (`version: 4.0`) pointing to `../RFM_Customer_Segmentation.SemanticModel`, `version.json` (`2.0.0`), custom theme `CorporateNavyTeal.json` |
| Pages & Visual Canvas Bounds | PASS | `3` pages (`Executive Overview`: 11 visuals, `RFM Analysis`: 8 visuals, `Customer Detail`: 8 visuals = `27` visuals); `0` bounding-box overlaps inside `1280x720` |
| PBIR-to-TMDL Field Refs | PASS | Every `Column` and `Measure` projection in all `27` `visual.json` files resolves to a valid TMDL table column or measure |
| Drill-Through & Back Button | PASS | `Customer Detail` configured with `pageBinding.type = "Drillthrough"`, `filterConfig.howCreated = "Drillthrough"` on `Dim_RFM_Segments[customer_id]`, and `actionButton` (`Back`) |

---

## 2. DAX-to-`reports/kpis.json` Numeric Parity Check

Running the exact Power BI model logic against the underlying CSVs with all slicers cleared matches [reports/kpis.json](kpis.json) 100%:

### Overview KPIs

| KPI | Expected (`reports/kpis.json`) | Model Calculation | Status |
| :--- | ---: | ---: | :--- |
| Active Customers | `996` | `996` | PASS |
| Total Revenue | `\$1,873,294.55` | `\$1,873,294.55` | PASS |
| Total Orders | `5,588` | `5,588` | PASS |
| Average Order Value | `\$335.24` | `\$335.24` | PASS |
| Repeat Customers | `848` | `848` | PASS |
| Repeat Customer Rate | `85.14%` | `85.14%` | PASS |

### Segment Breakdown

| Segment | Expected Customers | Model Customers | Expected Revenue | Model Revenue | Status |
| :--- | ---: | ---: | ---: | ---: | :--- |
| Champions | `153` | `153` | `\$869,092.25` | `\$869,092.25` | PASS |
| At Risk | `244` | `244` | `\$400,973.80` | `\$400,973.80` | PASS |
| Loyal Customers | `119` | `119` | `\$396,198.20` | `\$396,198.20` | PASS |
| Lost | `254` | `254` | `\$136,504.60` | `\$136,504.60` | PASS |
| Potential Loyalists | `226` | `226` | `\$70,525.70` | `\$70,525.70` | PASS |

---

## 3. Environment Note

- Static schema validation, TMDL parsing, PBIR visual/field validation, layout overlap verification, and CSV-backed DAX parity checks all passed in Python (`src/06_validate_pbip.py`).
- Live rendering inside Power BI Desktop and binary `.pbix` export must be performed in Power BI Desktop (see [POWERBI_README.md](POWERBI_README.md)).
