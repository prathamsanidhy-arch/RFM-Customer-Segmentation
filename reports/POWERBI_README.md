# Opening the Power BI Project (`.pbip`) in Power BI Desktop

This folder contains a complete, programmatically generated **Power BI Project (`.pbip`)** using **TMDL** (semantic model) and **PBIR** (3-page report definition).

## Files Included

- [RFM_Customer_Segmentation.pbip](RFM_Customer_Segmentation.pbip) — Root Power BI Project launcher
- `RFM_Customer_Segmentation.SemanticModel/` — TMDL semantic model (`6` tables, `4` relationships, `12` DAX measures)
- `RFM_Customer_Segmentation.Report/` — PBIR report (`3` pages, `27` visuals, Navy/Teal corporate theme)
- [powerbi_implementation_summary.md](powerbi_implementation_summary.md) — Model & visual architecture summary
- [powerbi_validation_report.md](powerbi_validation_report.md) — Schema & KPI parity validation report

## Shortest Steps to Open & Export `.pbix`

1. **Open the Project:** Double-click `E:\RFM-Customer-Segmentation\reports\RFM_Customer_Segmentation.pbip` (or open Power BI Desktop -> **File -> Open report -> Browse** and select `RFM_Customer_Segmentation.pbip`).
2. **Load Local CSV Data:** If Power BI Desktop prompts for file permissions or displays a **Refresh** banner (because `.pbip` stores definitions without cached VertiPaq binary data), click **Refresh** in the **Home** ribbon to load the 4 CSVs from `E:\RFM-Customer-Segmentation\`.
3. **Optional Polish:** On Page 2 (`RFM Analysis`), if you want gradient background bars on the Matrix `Revenue` column, select the matrix -> **Values -> Revenue -> Conditional formatting -> Background color**.
4. **Verify KPIs:** Confirm Page 1 displays `996` Active Customers, `$1,873,294.55` Total Revenue, `5,588` Total Orders, and `$335.24` Avg Order Value.
5. **Save as `.pbix`:** Click **File -> Save as** -> choose **Power BI Desktop files (*.pbix)** -> save as `E:\RFM-Customer-Segmentation\reports\RFM_Customer_Segmentation.pbix`.

## Regenerating Programmatically

```bash
python src/05_build_pbip.py
python src/06_validate_pbip.py
```
