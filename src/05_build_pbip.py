"""Programmatically build a complete Power BI Project (.pbip) with TMDL + PBIR."""

from __future__ import annotations

import hashlib
import json
import shutil
import uuid
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
REPORTS_DIR = ROOT_DIR / "reports"
PROJECT_NAME = "RFM_Customer_Segmentation"

PBIP_FILE = REPORTS_DIR / f"{PROJECT_NAME}.pbip"
MODEL_DIR = REPORTS_DIR / f"{PROJECT_NAME}.SemanticModel"
REPORT_DIR = REPORTS_DIR / f"{PROJECT_NAME}.Report"

# Exact schema URLs from Microsoft Fabric / Power BI PBIP specifications
SCHEMA_PBIP = "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json"
SCHEMA_PBISM = "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json"
SCHEMA_PBIR = "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json"
SCHEMA_PLATFORM = "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json"
SCHEMA_VERSION_META = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/versionMetadata/1.0.0/schema.json"
SCHEMA_REPORT = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.0.0/schema.json"
SCHEMA_PAGES_META = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.0.0/schema.json"
SCHEMA_PAGE = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.0.0/schema.json"
SCHEMA_VISUAL = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.4.0/schema.json"


def det_uuid(seed_key: str) -> str:
    """Return a deterministic UUID string for reproducible TMDL lineageTags and IDs."""
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"rfm-pbip-{seed_key}"))


def det_hex20(seed_key: str) -> str:
    """Return a deterministic 20-char hex identifier for PBIR page/visual folders."""
    return hashlib.sha1(f"rfm-pbir-{seed_key}".encode("utf-8")).hexdigest()[:20]


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.rstrip() + "\n", encoding="utf-8")


# ---------------------------------------------------------------------------
# 1. Semantic Model (TMDL) Builders
# ---------------------------------------------------------------------------

def build_semantic_model() -> None:
    """Create the .SemanticModel folder with definition.pbism, .platform, and TMDL files."""
    if MODEL_DIR.exists():
        shutil.rmtree(MODEL_DIR)

    def_dir = MODEL_DIR / "definition"
    tables_dir = def_dir / "tables"
    tables_dir.mkdir(parents=True, exist_ok=True)

    write_json(
        MODEL_DIR / ".platform",
        {
            "$schema": SCHEMA_PLATFORM,
            "metadata": {
                "type": "SemanticModel",
                "displayName": PROJECT_NAME,
            },
            "config": {
                "version": "2.0",
                "logicalId": det_uuid("platform-semantic-model"),
            },
        },
    )

    write_json(
        MODEL_DIR / "definition.pbism",
        {
            "$schema": SCHEMA_PBISM,
            "version": "4.0",
            "settings": {
                "qnaEnabled": False,
            },
        },
    )

    write_text(
        def_dir / "database.tmdl",
        """database
\tcompatibilityLevel: 1567
""",
    )

    write_text(
        def_dir / "model.tmdl",
        """model Model
\tculture: en-US
\tdefaultPowerBIDataSourceVersion: powerBI_V3
\tsourceQueryCulture: en-US
\tdataAccessOptions
\t\tlegacyRedirects
\t\treturnErrorValuesAsNull

ref table Dim_Customers
ref table Dim_Products
ref table Fact_Transactions
ref table Dim_RFM_Segments
ref table Dim_Date
ref table _Measures
""",
    )

    write_text(
        def_dir / "relationships.tmdl",
        f"""relationship {det_uuid("rel-cust-fact")}
\tfromColumn: Fact_Transactions.CustomerID
\ttoColumn: Dim_Customers.CustomerID

relationship {det_uuid("rel-prod-fact")}
\tfromColumn: Fact_Transactions.StockCode
\ttoColumn: Dim_Products.StockCode

relationship {det_uuid("rel-date-fact")}
\tfromColumn: Fact_Transactions.OrderDate
\ttoColumn: Dim_Date.Date

relationship {det_uuid("rel-cust-rfm")}
\tfromCardinality: one
\ttoCardinality: one
\tcrossFilteringBehavior: bothDirections
\tfromColumn: Dim_RFM_Segments.customer_id
\ttoColumn: Dim_Customers.CustomerID
""",
    )

    cust_csv = str((ROOT_DIR / "data" / "clean" / "customers.csv").resolve())
    prod_csv = str((ROOT_DIR / "data" / "clean" / "products.csv").resolve())
    tx_csv = str((ROOT_DIR / "data" / "clean" / "transactions.csv").resolve())
    rfm_csv = str((ROOT_DIR / "reports" / "sql_outputs" / "01_customer_rfm_segments.csv").resolve())

    # Dim_Customers
    write_text(
        tables_dir / "Dim_Customers.tmdl",
        f"""table Dim_Customers
\tlineageTag: {det_uuid("tbl-dim-customers")}

\tcolumn CustomerID
\t\tdataType: string
\t\tisKey
\t\tlineageTag: {det_uuid("col-dc-id")}
\t\tsummarizeBy: none
\t\tsourceColumn: CustomerID

\tcolumn CustomerName
\t\tdataType: string
\t\tlineageTag: {det_uuid("col-dc-name")}
\t\tsummarizeBy: none
\t\tsourceColumn: CustomerName

\tcolumn Email
\t\tdataType: string
\t\tlineageTag: {det_uuid("col-dc-email")}
\t\tsummarizeBy: none
\t\tsourceColumn: Email

\tcolumn Country
\t\tdataType: string
\t\tdataCategory: Country
\t\tlineageTag: {det_uuid("col-dc-country")}
\t\tsummarizeBy: none
\t\tsourceColumn: Country

\tcolumn SignupDate
\t\tdataType: dateTime
\t\tformatString: yyyy-mm-dd
\t\tlineageTag: {det_uuid("col-dc-signup")}
\t\tsummarizeBy: none
\t\tsourceColumn: SignupDate

\tpartition Dim_Customers = m
\t\tmode: import
\t\tsource =
\t\t\tlet
\t\t\t\tSource = Csv.Document(File.Contents("{cust_csv}"), [Delimiter=",", Columns=5, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
\t\t\t\t#"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
\t\t\t\t#"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers", {{{{"CustomerID", type text}}, {{"CustomerName", type text}}, {{"Email", type text}}, {{"Country", type text}}, {{"SignupDate", type date}}}}, "en-US")
\t\t\tin
\t\t\t\t#"Changed Type"
""",
    )

    # Dim_Products
    write_text(
        tables_dir / "Dim_Products.tmdl",
        f"""table Dim_Products
\tlineageTag: {det_uuid("tbl-dim-products")}

\tcolumn StockCode
\t\tdataType: string
\t\tisKey
\t\tlineageTag: {det_uuid("col-dp-code")}
\t\tsummarizeBy: none
\t\tsourceColumn: StockCode

\tcolumn Description
\t\tdataType: string
\t\tlineageTag: {det_uuid("col-dp-desc")}
\t\tsummarizeBy: none
\t\tsourceColumn: Description

\tcolumn Category
\t\tdataType: string
\t\tlineageTag: {det_uuid("col-dp-cat")}
\t\tsummarizeBy: none
\t\tsourceColumn: Category

\tcolumn UnitPrice
\t\tdataType: double
\t\tformatString: \\$#,0.00;(\\$#,0.00);\\$#,0.00
\t\tlineageTag: {det_uuid("col-dp-price")}
\t\tsummarizeBy: none
\t\tsourceColumn: UnitPrice

\tpartition Dim_Products = m
\t\tmode: import
\t\tsource =
\t\t\tlet
\t\t\t\tSource = Csv.Document(File.Contents("{prod_csv}"), [Delimiter=",", Columns=4, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
\t\t\t\t#"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
\t\t\t\t#"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers", {{{{"StockCode", type text}}, {{"Description", type text}}, {{"Category", type text}}, {{"UnitPrice", type number}}}}, "en-US")
\t\t\tin
\t\t\t\t#"Changed Type"
""",
    )

    # Fact_Transactions
    write_text(
        tables_dir / "Fact_Transactions.tmdl",
        f"""table Fact_Transactions
\tlineageTag: {det_uuid("tbl-fact-tx")}

\tcolumn InvoiceNo
\t\tdataType: string
\t\tlineageTag: {det_uuid("col-ft-inv")}
\t\tsummarizeBy: none
\t\tsourceColumn: InvoiceNo

\tcolumn StockCode
\t\tdataType: string
\t\tlineageTag: {det_uuid("col-ft-sku")}
\t\tsummarizeBy: none
\t\tsourceColumn: StockCode

\tcolumn Description
\t\tdataType: string
\t\tlineageTag: {det_uuid("col-ft-desc")}
\t\tsummarizeBy: none
\t\tsourceColumn: Description

\tcolumn Quantity
\t\tdataType: int64
\t\tformatString: #,0
\t\tlineageTag: {det_uuid("col-ft-qty")}
\t\tsummarizeBy: sum
\t\tsourceColumn: Quantity

\tcolumn InvoiceDate
\t\tdataType: dateTime
\t\tformatString: yyyy-mm-dd hh:nn:ss
\t\tlineageTag: {det_uuid("col-ft-invdt")}
\t\tsummarizeBy: none
\t\tsourceColumn: InvoiceDate

\tcolumn UnitPrice
\t\tdataType: double
\t\tformatString: \\$#,0.00;(\\$#,0.00);\\$#,0.00
\t\tlineageTag: {det_uuid("col-ft-price")}
\t\tsummarizeBy: average
\t\tsourceColumn: UnitPrice

\tcolumn CustomerID
\t\tdataType: string
\t\tlineageTag: {det_uuid("col-ft-cid")}
\t\tsummarizeBy: none
\t\tsourceColumn: CustomerID

\tcolumn Country
\t\tdataType: string
\t\tlineageTag: {det_uuid("col-ft-ctry")}
\t\tsummarizeBy: none
\t\tsourceColumn: Country

\tcolumn TotalAmount
\t\tdataType: double
\t\tformatString: \\$#,0.00;(\\$#,0.00);\\$#,0.00
\t\tlineageTag: {det_uuid("col-ft-amt")}
\t\tsummarizeBy: sum
\t\tsourceColumn: TotalAmount

\tcolumn OrderDate
\t\tdataType: dateTime
\t\tformatString: yyyy-mm-dd
\t\tlineageTag: {det_uuid("col-ft-orddt")}
\t\tsummarizeBy: none
\t\tsourceColumn: OrderDate

\tpartition Fact_Transactions = m
\t\tmode: import
\t\tsource =
\t\t\tlet
\t\t\t\tSource = Csv.Document(File.Contents("{tx_csv}"), [Delimiter=",", Columns=9, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
\t\t\t\t#"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
\t\t\t\t#"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers", {{{{"InvoiceNo", type text}}, {{"StockCode", type text}}, {{"Description", type text}}, {{"Quantity", Int64.Type}}, {{"InvoiceDate", type datetime}}, {{"UnitPrice", type number}}, {{"CustomerID", type text}}, {{"Country", type text}}, {{"TotalAmount", type number}}}}, "en-US"),
\t\t\t\t#"Added OrderDate" = Table.AddColumn(#"Changed Type", "OrderDate", each DateTime.Date([InvoiceDate]), type date)
\t\t\tin
\t\t\t\t#"Added OrderDate"
""",
    )

    # Dim_RFM_Segments
    write_text(
        tables_dir / "Dim_RFM_Segments.tmdl",
        f"""table Dim_RFM_Segments
\tlineageTag: {det_uuid("tbl-dim-rfm")}

\tcolumn customer_id
\t\tdataType: string
\t\tisKey
\t\tlineageTag: {det_uuid("col-dr-cid")}
\t\tsummarizeBy: none
\t\tsourceColumn: customer_id

\tcolumn customer_name
\t\tdataType: string
\t\tlineageTag: {det_uuid("col-dr-cname")}
\t\tsummarizeBy: none
\t\tsourceColumn: customer_name

\tcolumn country
\t\tdataType: string
\t\tlineageTag: {det_uuid("col-dr-ctry")}
\t\tsummarizeBy: none
\t\tsourceColumn: country

\tcolumn recency_days
\t\tdataType: int64
\t\tformatString: #,0
\t\tlineageTag: {det_uuid("col-dr-rec")}
\t\tsummarizeBy: average
\t\tsourceColumn: recency_days

\tcolumn frequency
\t\tdataType: int64
\t\tformatString: #,0
\t\tlineageTag: {det_uuid("col-dr-freq")}
\t\tsummarizeBy: average
\t\tsourceColumn: frequency

\tcolumn monetary
\t\tdataType: double
\t\tformatString: \\$#,0.00;(\\$#,0.00);\\$#,0.00
\t\tlineageTag: {det_uuid("col-dr-mon")}
\t\tsummarizeBy: sum
\t\tsourceColumn: monetary

\tcolumn r_score
\t\tdataType: int64
\t\tformatString: 0
\t\tlineageTag: {det_uuid("col-dr-rs")}
\t\tsummarizeBy: none
\t\tsourceColumn: r_score

\tcolumn f_score
\t\tdataType: int64
\t\tformatString: 0
\t\tlineageTag: {det_uuid("col-dr-fs")}
\t\tsummarizeBy: none
\t\tsourceColumn: f_score

\tcolumn m_score
\t\tdataType: int64
\t\tformatString: 0
\t\tlineageTag: {det_uuid("col-dr-ms")}
\t\tsummarizeBy: none
\t\tsourceColumn: m_score

\tcolumn rfm_code
\t\tdataType: string
\t\tlineageTag: {det_uuid("col-dr-code")}
\t\tsummarizeBy: none
\t\tsourceColumn: rfm_code

\tcolumn segment
\t\tdataType: string
\t\tlineageTag: {det_uuid("col-dr-seg")}
\t\tsummarizeBy: none
\t\tsourceColumn: segment

\tpartition Dim_RFM_Segments = m
\t\tmode: import
\t\tsource =
\t\t\tlet
\t\t\t\tSource = Csv.Document(File.Contents("{rfm_csv}"), [Delimiter=",", Columns=11, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
\t\t\t\t#"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
\t\t\t\t#"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers", {{{{"customer_id", type text}}, {{"customer_name", type text}}, {{"country", type text}}, {{"recency_days", Int64.Type}}, {{"frequency", Int64.Type}}, {{"monetary", type number}}, {{"r_score", Int64.Type}}, {{"f_score", Int64.Type}}, {{"m_score", Int64.Type}}, {{"rfm_code", type text}}, {{"segment", type text}}}}, "en-US")
\t\t\tin
\t\t\t\t#"Changed Type"
""",
    )

    # Dim_Date (DAX Calculated Table marked as Date Table via dataCategory: Time + isKey)
    write_text(
        tables_dir / "Dim_Date.tmdl",
        f"""table Dim_Date
\tlineageTag: {det_uuid("tbl-dim-date")}
\tdataCategory: Time

\tcolumn Date
\t\tdataType: dateTime
\t\tisKey
\t\tformatString: yyyy-mm-dd
\t\tlineageTag: {det_uuid("col-dd-date")}
\t\tsummarizeBy: none
\t\tisNameInferred
\t\tsourceColumn: [Date]

\tcolumn Year
\t\tdataType: int64
\t\tformatString: 0
\t\tlineageTag: {det_uuid("col-dd-year")}
\t\tsummarizeBy: none
\t\tisNameInferred
\t\tsourceColumn: [Year]

\tcolumn Quarter
\t\tdataType: string
\t\tlineageTag: {det_uuid("col-dd-qtr")}
\t\tsummarizeBy: none
\t\tisNameInferred
\t\tsourceColumn: [Quarter]

\tcolumn MonthNumber
\t\tdataType: int64
\t\tformatString: 0
\t\tlineageTag: {det_uuid("col-dd-mno")}
\t\tsummarizeBy: none
\t\tisNameInferred
\t\tsourceColumn: [MonthNumber]

\tcolumn MonthName
\t\tdataType: string
\t\tlineageTag: {det_uuid("col-dd-mname")}
\t\tsummarizeBy: none
\t\tisNameInferred
\t\tsourceColumn: [MonthName]
\t\tsortByColumn: MonthNumber

\tcolumn YearMonth
\t\tdataType: string
\t\tlineageTag: {det_uuid("col-dd-ym")}
\t\tsummarizeBy: none
\t\tisNameInferred
\t\tsourceColumn: [YearMonth]

\tcolumn DayOfWeek
\t\tdataType: string
\t\tlineageTag: {det_uuid("col-dd-dow")}
\t\tsummarizeBy: none
\t\tisNameInferred
\t\tsourceColumn: [DayOfWeek]

\tpartition Dim_Date = calculated
\t\tmode: import
\t\tsource =
\t\t\tADDCOLUMNS (
\t\t\t    CALENDAR (
\t\t\t        MIN ( Fact_Transactions[OrderDate] ),
\t\t\t        MAX ( Fact_Transactions[OrderDate] )
\t\t\t    ),
\t\t\t    "Year", YEAR ( [Date] ),
\t\t\t    "Quarter", "Q" & FORMAT ( [Date], "Q" ),
\t\t\t    "MonthNumber", MONTH ( [Date] ),
\t\t\t    "MonthName", FORMAT ( [Date], "MMMM" ),
\t\t\t    "YearMonth", FORMAT ( [Date], "yyyy-MM" ),
\t\t\t    "DayOfWeek", FORMAT ( [Date], "ddd" )
\t\t\t)
""",
    )

    # _Measures
    write_text(
        tables_dir / "_Measures.tmdl",
        f"""table _Measures
\tlineageTag: {det_uuid("tbl-measures")}

\tmeasure 'Total Revenue' = SUM ( Fact_Transactions[TotalAmount] )
\t\tformatString: \\$#,0.00;(\\$#,0.00);\\$#,0.00
\t\tlineageTag: {det_uuid("m-total-revenue")}

\tmeasure 'Total Orders' = DISTINCTCOUNT ( Fact_Transactions[InvoiceNo] )
\t\tformatString: #,0
\t\tlineageTag: {det_uuid("m-total-orders")}

\tmeasure 'Active Customers' = DISTINCTCOUNT ( Fact_Transactions[CustomerID] )
\t\tformatString: #,0
\t\tlineageTag: {det_uuid("m-active-customers")}

\tmeasure 'Total Units Sold' = SUM ( Fact_Transactions[Quantity] )
\t\tformatString: #,0
\t\tlineageTag: {det_uuid("m-total-units")}

\tmeasure 'Avg Order Value' = DIVIDE ( [Total Revenue], [Total Orders], 0 )
\t\tformatString: \\$#,0.00;(\\$#,0.00);\\$#,0.00
\t\tlineageTag: {det_uuid("m-aov")}

\tmeasure 'Avg Customer Lifetime Value' = DIVIDE ( [Total Revenue], [Active Customers], 0 )
\t\tformatString: \\$#,0.00;(\\$#,0.00);\\$#,0.00
\t\tlineageTag: {det_uuid("m-clv")}

\tmeasure 'Repeat Customers' =
\t\t\tCALCULATE (
\t\t\t    COUNTROWS ( Dim_RFM_Segments ),
\t\t\t    Dim_RFM_Segments[frequency] >= 2
\t\t\t)
\t\tformatString: #,0
\t\tlineageTag: {det_uuid("m-repeat-cust")}

\tmeasure 'Repeat Customer Rate %' =
\t\t\tDIVIDE (
\t\t\t    [Repeat Customers],
\t\t\t    COUNTROWS ( Dim_RFM_Segments ),
\t\t\t    0
\t\t\t)
\t\tformatString: 0.00%
\t\tlineageTag: {det_uuid("m-repeat-rate")}

\tmeasure 'Avg Recency Days' = AVERAGE ( Dim_RFM_Segments[recency_days] )
\t\tformatString: #,0
\t\tlineageTag: {det_uuid("m-avg-recency")}

\tmeasure 'Avg Frequency' = AVERAGE ( Dim_RFM_Segments[frequency] )
\t\tformatString: #,0.00
\t\tlineageTag: {det_uuid("m-avg-frequency")}

\tmeasure 'Avg Monetary' = AVERAGE ( Dim_RFM_Segments[monetary] )
\t\tformatString: \\$#,0.00;(\\$#,0.00);\\$#,0.00
\t\tlineageTag: {det_uuid("m-avg-monetary")}

\tmeasure 'Revenue Share %' =
\t\t\tDIVIDE (
\t\t\t    [Total Revenue],
\t\t\t    CALCULATE (
\t\t\t        [Total Revenue],
\t\t\t        ALL ( Dim_RFM_Segments[segment] )
\t\t\t    ),
\t\t\t    0
\t\t\t)
\t\tformatString: 0.00%
\t\tlineageTag: {det_uuid("m-rev-share")}

\tcolumn _Placeholder
\t\tdataType: string
\t\tisHidden
\t\tlineageTag: {det_uuid("col-meas-placeholder")}
\t\tsummarizeBy: none
\t\tsourceColumn: _Placeholder

\tpartition _Measures = m
\t\tmode: import
\t\tsource =
\t\t\tlet
\t\t\t\tSource = #table(type table [_Placeholder = nullable text], {{}})
\t\t\tin
\t\t\t\tSource
""",
    )


# ---------------------------------------------------------------------------
# 2. Report (PBIR) Helpers & Visual Builders
# ---------------------------------------------------------------------------

def col_field(entity: str, prop: str) -> dict:
    return {
        "field": {
            "Column": {
                "Expression": {"SourceRef": {"Entity": entity}},
                "Property": prop,
            }
        },
        "queryRef": f"{entity}.{prop}",
        "nativeQueryRef": prop,
    }


def meas_field(entity: str, prop: str) -> dict:
    return {
        "field": {
            "Measure": {
                "Expression": {"SourceRef": {"Entity": entity}},
                "Property": prop,
            }
        },
        "queryRef": f"{entity}.{prop}",
        "nativeQueryRef": prop,
    }


def lit_str(val: str) -> dict:
    return {"expr": {"Literal": {"Value": f"'{val}'"}}}


def lit_bool(val: bool) -> dict:
    return {"expr": {"Literal": {"Value": "true" if val else "false"}}}


def lit_num(val: int | float, suffix: str = "") -> dict:
    return {"expr": {"Literal": {"Value": f"{val}{suffix}"}}}


def solid_color(hex_color: str) -> dict:
    return {"solid": {"color": {"expr": {"Literal": {"Value": f"'{hex_color}'"}}}}}


def container_chrome(title: str | None = None, show_border: bool = True) -> dict:
    vc_objs: dict = {
        "background": [{"properties": {"show": lit_bool(True), "color": solid_color("#FFFFFF"), "transparency": lit_num(0, "D")}}],
        "border": [{"properties": {"show": lit_bool(show_border), "color": solid_color("#E2E8F0"), "radius": lit_num(4, "D")}}],
    }
    if title is not None:
        vc_objs["title"] = [
            {
                "properties": {
                    "show": lit_bool(True),
                    "text": lit_str(title),
                    "fontColor": solid_color("#0F2942"),
                    "fontSize": lit_num(11, "D"),
                    "fontFamily": lit_str("Segoe UI Semibold"),
                }
            }
        ]
    else:
        vc_objs["title"] = [{"properties": {"show": lit_bool(False)}}]
    return vc_objs


def make_visual_base(
    vis_key: str,
    x: float,
    y: float,
    w: float,
    h: float,
    z: int,
    tab_order: int,
    visual_type: str,
    query_state: dict | None = None,
    objects: dict | None = None,
    vc_objects: dict | None = None,
    sort_def: dict | None = None,
) -> tuple[str, dict]:
    vis_id = det_hex20(vis_key)
    visual_body: dict = {"visualType": visual_type}
    if query_state is not None:
        q: dict = {"queryState": query_state}
        if sort_def is not None:
            q["sortDefinition"] = sort_def
        visual_body["query"] = q
    if objects:
        visual_body["objects"] = objects
    if vc_objects:
        visual_body["visualContainerObjects"] = vc_objects
    visual_body["drillFilterOtherVisuals"] = True

    doc = {
        "$schema": SCHEMA_VISUAL,
        "name": vis_id,
        "position": {
            "x": x,
            "y": y,
            "z": z,
            "height": h,
            "width": w,
            "tabOrder": tab_order,
        },
        "visual": visual_body,
    }
    return vis_id, doc


def make_textbox(
    vis_key: str,
    x: float,
    y: float,
    w: float,
    h: float,
    z: int,
    tab_order: int,
    heading: str,
    subtitle: str | None = None,
) -> tuple[str, dict]:
    paragraphs = [
        {
            "textRuns": [
                {
                    "value": heading,
                    "textStyle": {
                        "fontFamily": "Segoe UI Semibold",
                        "fontSize": "18px",
                        "fontWeight": "bold",
                        "color": "#FFFFFF",
                    },
                }
            ],
            "horizontalTextAlignment": "left",
        }
    ]
    if subtitle:
        paragraphs.append(
            {
                "textRuns": [
                    {
                        "value": subtitle,
                        "textStyle": {
                            "fontFamily": "Segoe UI",
                            "fontSize": "11px",
                            "color": "#CBD5E1",
                        },
                    }
                ],
                "horizontalTextAlignment": "left",
            }
        )
    vc_objs = {
        "background": [{"properties": {"show": lit_bool(True), "color": solid_color("#0F2942"), "transparency": lit_num(0, "D")}}],
        "border": [{"properties": {"show": lit_bool(False)}}],
        "title": [{"properties": {"show": lit_bool(False)}}],
    }
    return make_visual_base(
        vis_key,
        x, y, w, h, z, tab_order,
        "textbox",
        objects={"general": [{"properties": {"paragraphs": paragraphs}}]},
        vc_objects=vc_objs,
    )


def make_slicer(
    vis_key: str,
    x: float,
    y: float,
    w: float,
    h: float,
    z: int,
    tab_order: int,
    entity: str,
    prop: str,
    title: str,
) -> tuple[str, dict]:
    objects = {
        "data": [{"properties": {"mode": lit_str("Dropdown")}}],
        "selection": [{"properties": {"selectAllCheckboxEnabled": lit_bool(True)}}],
        "header": [{"properties": {"show": lit_bool(True), "text": lit_str(title), "fontColor": solid_color("#0F2942"), "textSize": lit_num(10, "D")}}],
    }
    return make_visual_base(
        vis_key,
        x, y, w, h, z, tab_order,
        "slicer",
        query_state={"Values": {"projections": [col_field(entity, prop)]}},
        objects=objects,
        vc_objects=container_chrome(title=None, show_border=True),
    )


def make_kpi_card(
    vis_key: str,
    x: float,
    y: float,
    w: float,
    h: float,
    z: int,
    tab_order: int,
    measure_name: str,
    label: str,
) -> tuple[str, dict]:
    objects = {
        "labels": [
            {
                "properties": {
                    "color": solid_color("#0F2942"),
                    "fontSize": lit_num(24, "D"),
                    "fontFamily": lit_str("Segoe UI Semibold"),
                }
            }
        ],
        "categoryLabels": [
            {
                "properties": {
                    "show": lit_bool(True),
                    "color": solid_color("#475569"),
                    "fontSize": lit_num(10, "D"),
                }
            }
        ],
    }
    proj = meas_field("_Measures", measure_name)
    proj["displayName"] = label
    return make_visual_base(
        vis_key,
        x, y, w, h, z, tab_order,
        "card",
        query_state={"Values": {"projections": [proj]}},
        objects=objects,
        vc_objects=container_chrome(title=None, show_border=True),
    )


def make_back_button(
    vis_key: str,
    x: float,
    y: float,
    w: float,
    h: float,
    z: int,
    tab_order: int,
) -> tuple[str, dict]:
    vc_objs = {
        "background": [{"properties": {"show": lit_bool(True), "color": solid_color("#0D9488")}}],
        "border": [{"properties": {"show": lit_bool(False), "radius": lit_num(4, "D")}}],
        "visualLink": [
            {
                "properties": {
                    "show": lit_bool(True),
                    "type": lit_str("Back"),
                    "tooltip": lit_str("Return to previous page"),
                }
            }
        ],
    }
    objects = {
        "text": [
            {
                "properties": {
                    "show": lit_bool(True),
                    "text": lit_str("← Back"),
                    "fontColor": solid_color("#FFFFFF"),
                    "fontSize": lit_num(11, "D"),
                    "fontFamily": lit_str("Segoe UI Semibold"),
                }
            }
        ]
    }
    return make_visual_base(
        vis_key,
        x, y, w, h, z, tab_order,
        "actionButton",
        objects=objects,
        vc_objects=vc_objs,
    )


def write_page(
    pages_dir: Path,
    page_id: str,
    display_name: str,
    visuals: list[tuple[str, dict]],
    drillthrough_field: tuple[str, str] | None = None,
) -> None:
    pdir = pages_dir / page_id
    vdir = pdir / "visuals"
    vdir.mkdir(parents=True, exist_ok=True)

    page_doc: dict = {
        "$schema": SCHEMA_PAGE,
        "name": page_id,
        "displayName": display_name,
        "displayOption": "FitToPage",
        "width": 1280,
        "height": 720,
        "objects": {
            "background": [
                {
                    "properties": {
                        "color": solid_color("#F1F5F9"),
                        "transparency": lit_num(0, "D"),
                    }
                }
            ]
        },
    }

    if drillthrough_field is not None:
        ent, prop = drillthrough_field
        flt_id = det_hex20(f"drill-filter-{page_id}")
        bind_id = det_hex20(f"drill-bind-{page_id}")
        param_id = det_hex20(f"drill-param-{page_id}")
        page_doc["filterConfig"] = {
            "filters": [
                {
                    "name": flt_id,
                    "field": {
                        "Column": {
                            "Expression": {"SourceRef": {"Entity": ent}},
                            "Property": prop,
                        }
                    },
                    "type": "Categorical",
                    "howCreated": "Drillthrough",
                }
            ]
        }
        page_doc["pageBinding"] = {
            "name": bind_id,
            "type": "Drillthrough",
            "parameters": [
                {
                    "name": param_id,
                    "boundFilter": flt_id,
                }
            ],
        }

    write_json(pdir / "page.json", page_doc)
    for vis_id, vis_doc in visuals:
        write_json(vdir / vis_id / "visual.json", vis_doc)


def build_report() -> None:
    """Create the .Report folder using PBIR format with 3 pages and custom Navy/Teal theme."""
    if REPORT_DIR.exists():
        shutil.rmtree(REPORT_DIR)

    def_dir = REPORT_DIR / "definition"
    pages_dir = def_dir / "pages"
    res_dir = REPORT_DIR / "StaticResources" / "RegisteredResources"
    pages_dir.mkdir(parents=True, exist_ok=True)
    res_dir.mkdir(parents=True, exist_ok=True)

    write_json(
        REPORT_DIR / ".platform",
        {
            "$schema": SCHEMA_PLATFORM,
            "metadata": {
                "type": "Report",
                "displayName": PROJECT_NAME,
            },
            "config": {
                "version": "2.0",
                "logicalId": det_uuid("platform-report"),
            },
        },
    )

    write_json(
        REPORT_DIR / "definition.pbir",
        {
            "$schema": SCHEMA_PBIR,
            "version": "4.0",
            "datasetReference": {
                "byPath": {
                    "path": f"../{PROJECT_NAME}.SemanticModel",
                }
            },
        },
    )

    write_json(
        def_dir / "version.json",
        {
            "$schema": SCHEMA_VERSION_META,
            "version": "2.0.0",
        },
    )

    theme_name = "CorporateNavyTeal.json"
    write_json(
        res_dir / theme_name,
        {
            "name": "CorporateNavyTeal",
            "dataColors": [
                "#0F2942",
                "#0D9488",
                "#1D4ED8",
                "#D97706",
                "#64748B",
                "#0F766E",
                "#334155",
                "#0284C7",
            ],
            "background": "#FFFFFF",
            "foreground": "#0F172A",
            "tableAccent": "#0D9488",
            "textClasses": {
                "callout": {"fontSize": 24, "fontFace": "Segoe UI Semibold", "color": "#0F2942"},
                "title": {"fontSize": 11, "fontFace": "Segoe UI Semibold", "color": "#0F2942"},
                "header": {"fontSize": 10, "fontFace": "Segoe UI Semibold", "color": "#0F2942"},
                "label": {"fontSize": 9, "fontFace": "Segoe UI", "color": "#334155"},
            },
        },
    )

    write_json(
        def_dir / "report.json",
        {
            "$schema": SCHEMA_REPORT,
            "themeCollection": {
                "baseTheme": {
                    "name": "CY24SU10",
                    "reportVersionAtImport": {
                        "visual": "1.8.95",
                        "report": "2.0.95",
                        "page": "1.3.95",
                    },
                    "type": "SharedResources",
                },
                "customTheme": {
                    "name": theme_name,
                    "reportVersionAtImport": {
                        "visual": "1.8.95",
                        "report": "2.0.95",
                        "page": "1.3.95",
                    },
                    "type": "RegisteredResources",
                },
            },
            "resourcePackages": [
                {
                    "name": "SharedResources",
                    "type": "SharedResources",
                    "items": [
                        {
                            "name": "CY24SU10",
                            "path": "BaseThemes/CY24SU10.json",
                            "type": "BaseTheme",
                        }
                    ],
                },
                {
                    "name": "RegisteredResources",
                    "type": "RegisteredResources",
                    "items": [
                        {
                            "name": theme_name,
                            "path": theme_name,
                            "type": "CustomTheme",
                        }
                    ],
                },
            ],
            "settings": {
                "useStylableVisualContainerHeader": True,
                "defaultDrillFilterOtherVisuals": True,
            },
        },
    )

    p1_id = det_hex20("page-1-executive-overview")
    p2_id = det_hex20("page-2-rfm-analysis")
    p3_id = det_hex20("page-3-customer-detail")

    write_json(
        pages_dir / "pages.json",
        {
            "$schema": SCHEMA_PAGES_META,
            "pageOrder": [p1_id, p2_id, p3_id],
            "activePageName": p1_id,
        },
    )

    # -----------------------------------------------------------------------
    # Page 1: Executive Overview (1280 x 720)
    # -----------------------------------------------------------------------
    p1_visuals = [
        make_textbox(
            "p1-banner", 20, 14, 1240, 62, 0, 0,
            "ONLINE RETAIL | CUSTOMER ANALYTICS",
            "Revenue Performance & RFM Customer Segmentation",
        ),
        make_slicer("p1-sl-year", 20, 88, 398, 62, 1, 1, "Dim_Date", "Year", "Year"),
        make_slicer("p1-sl-ctry", 441, 88, 398, 62, 2, 2, "Dim_Customers", "Country", "Country"),
        make_slicer("p1-sl-cat", 862, 88, 398, 62, 3, 3, "Dim_Products", "Category", "Product Category"),
        make_kpi_card("p1-kpi-cust", 20, 162, 295, 102, 4, 4, "Active Customers", "Active Customers"),
        make_kpi_card("p1-kpi-rev", 335, 162, 295, 102, 5, 5, "Total Revenue", "Total Revenue"),
        make_kpi_card("p1-kpi-ord", 650, 162, 295, 102, 6, 6, "Total Orders", "Total Orders"),
        make_kpi_card("p1-kpi-aov", 965, 162, 295, 102, 7, 7, "Avg Order Value", "Avg Order Value"),
        make_visual_base(
            "p1-ch-monthly", 20, 278, 760, 424, 8, 8,
            "lineChart",
            query_state={
                "Category": {"projections": [{**col_field("Dim_Date", "YearMonth"), "active": True}]},
                "Y": {"projections": [meas_field("_Measures", "Total Revenue")]},
            },
            sort_def={"sort": [{"field": col_field("Dim_Date", "YearMonth")["field"], "direction": "Ascending"}]},
            objects={
                "labels": [{"properties": {"show": lit_bool(True)}}],
                "legend": [{"properties": {"show": lit_bool(False)}}],
            },
            vc_objects=container_chrome("Monthly Revenue Trend (USD)"),
        ),
        make_visual_base(
            "p1-ch-country", 796, 278, 464, 206, 9, 9,
            "clusteredBarChart",
            query_state={
                "Category": {"projections": [{**col_field("Dim_Customers", "Country"), "active": True}]},
                "Y": {"projections": [meas_field("_Measures", "Total Revenue")]},
            },
            sort_def={"sort": [{"field": meas_field("_Measures", "Total Revenue")["field"], "direction": "Descending"}]},
            objects={
                "labels": [{"properties": {"show": lit_bool(True)}}],
                "legend": [{"properties": {"show": lit_bool(False)}}],
            },
            vc_objects=container_chrome("Revenue by Country"),
        ),
        make_visual_base(
            "p1-ch-cat", 796, 496, 464, 206, 10, 10,
            "donutChart",
            query_state={
                "Category": {"projections": [{**col_field("Dim_Products", "Category"), "active": True}]},
                "Y": {"projections": [meas_field("_Measures", "Total Revenue")]},
            },
            sort_def={"sort": [{"field": meas_field("_Measures", "Total Revenue")["field"], "direction": "Descending"}]},
            objects={
                "labels": [{"properties": {"show": lit_bool(True), "labelStyle": lit_str("Category, percent of total")}}],
                "legend": [{"properties": {"show": lit_bool(True), "position": lit_str("Right")}}],
            },
            vc_objects=container_chrome("Revenue by Product Category"),
        ),
    ]
    write_page(pages_dir, p1_id, "Executive Overview", p1_visuals)

    # -----------------------------------------------------------------------
    # Page 2: RFM Analysis (1280 x 720)
    # -----------------------------------------------------------------------
    p2_visuals = [
        make_textbox(
            "p2-banner", 20, 14, 1240, 56, 0, 0,
            "RFM SEGMENTATION ANALYSIS",
            "Customer Value Tiers, Behaviour Scatter & Segment Performance Matrix",
        ),
        make_slicer("p2-sl-seg", 20, 80, 610, 58, 1, 1, "Dim_RFM_Segments", "segment", "RFM Segment"),
        make_slicer("p2-sl-ctry", 650, 80, 610, 58, 2, 2, "Dim_Customers", "Country", "Country"),
        make_visual_base(
            "p2-ch-cnt", 20, 150, 404, 232, 3, 3,
            "clusteredBarChart",
            query_state={
                "Category": {"projections": [{**col_field("Dim_RFM_Segments", "segment"), "active": True}]},
                "Y": {"projections": [meas_field("_Measures", "Active Customers")]},
            },
            sort_def={"sort": [{"field": meas_field("_Measures", "Active Customers")["field"], "direction": "Descending"}]},
            objects={"labels": [{"properties": {"show": lit_bool(True)}}], "legend": [{"properties": {"show": lit_bool(False)}}]},
            vc_objects=container_chrome("Customer Count by Segment"),
        ),
        make_visual_base(
            "p2-ch-rev", 438, 150, 404, 232, 4, 4,
            "clusteredBarChart",
            query_state={
                "Category": {"projections": [{**col_field("Dim_RFM_Segments", "segment"), "active": True}]},
                "Y": {"projections": [meas_field("_Measures", "Total Revenue")]},
            },
            sort_def={"sort": [{"field": meas_field("_Measures", "Total Revenue")["field"], "direction": "Descending"}]},
            objects={"labels": [{"properties": {"show": lit_bool(True)}}], "legend": [{"properties": {"show": lit_bool(False)}}]},
            vc_objects=container_chrome("Revenue by Segment"),
        ),
        make_visual_base(
            "p2-ch-share", 856, 150, 404, 232, 5, 5,
            "donutChart",
            query_state={
                "Category": {"projections": [{**col_field("Dim_RFM_Segments", "segment"), "active": True}]},
                "Y": {"projections": [meas_field("_Measures", "Revenue Share %")]},
            },
            sort_def={"sort": [{"field": meas_field("_Measures", "Revenue Share %")["field"], "direction": "Descending"}]},
            objects={"labels": [{"properties": {"show": lit_bool(True), "labelStyle": lit_str("Category, percent of total")}}]},
            vc_objects=container_chrome("Revenue Share by Segment"),
        ),
        make_visual_base(
            "p2-ch-scatter", 20, 394, 600, 310, 6, 6,
            "scatterChart",
            query_state={
                "Category": {"projections": [{**col_field("Dim_RFM_Segments", "customer_id"), "active": True}]},
                "Series": {"projections": [{**col_field("Dim_RFM_Segments", "segment"), "active": True}]},
                "X": {"projections": [meas_field("_Measures", "Avg Recency Days")]},
                "Y": {"projections": [meas_field("_Measures", "Avg Monetary")]},
                "Size": {"projections": [meas_field("_Measures", "Avg Frequency")]},
            },
            objects={"legend": [{"properties": {"show": lit_bool(True), "position": lit_str("Top")}}]},
            vc_objects=container_chrome("Customer RFM Behaviour (Recency vs. Monetary, Size = Frequency)"),
        ),
        make_visual_base(
            "p2-matrix", 636, 394, 624, 310, 7, 7,
            "pivotTable",
            query_state={
                "Rows": {"projections": [{**col_field("Dim_RFM_Segments", "segment"), "active": True}]},
                "Values": {
                    "projections": [
                        {**meas_field("_Measures", "Active Customers"), "displayName": "Customer Count"},
                        {**meas_field("_Measures", "Total Revenue"), "displayName": "Revenue"},
                        {**meas_field("_Measures", "Revenue Share %"), "displayName": "Revenue Share"},
                        {**meas_field("_Measures", "Avg Recency Days"), "displayName": "Avg Recency"},
                        {**meas_field("_Measures", "Avg Frequency"), "displayName": "Avg Frequency"},
                        {**meas_field("_Measures", "Avg Monetary"), "displayName": "Avg Monetary"},
                    ]
                },
            },
            sort_def={"sort": [{"field": meas_field("_Measures", "Total Revenue")["field"], "direction": "Descending"}]},
            objects={
                "grid": [{"properties": {"gridVertical": lit_bool(True), "gridHorizontal": lit_bool(True)}}],
            },
            vc_objects=container_chrome("Segment Performance Matrix"),
        ),
    ]
    write_page(pages_dir, p2_id, "RFM Analysis", p2_visuals)

    # -----------------------------------------------------------------------
    # Page 3: Customer Detail (Drill-Through on Dim_RFM_Segments[customer_id])
    # -----------------------------------------------------------------------
    p3_visuals = [
        make_back_button("p3-back", 20, 14, 110, 56, 1, 0),
        make_textbox(
            "p3-banner", 142, 14, 1118, 56, 0, 1,
            "CUSTOMER DETAIL | DRILL-THROUGH VIEW",
            "Individual Customer RFM Profile & Transaction Order History",
        ),
        make_visual_base(
            "p3-profile", 20, 84, 1240, 108, 2, 2,
            "multiRowCard",
            query_state={
                "Values": {
                    "projections": [
                        {**col_field("Dim_RFM_Segments", "customer_id"), "displayName": "Customer ID"},
                        {**col_field("Dim_RFM_Segments", "customer_name"), "displayName": "Customer Name"},
                        {**col_field("Dim_RFM_Segments", "country"), "displayName": "Country"},
                        {**col_field("Dim_RFM_Segments", "segment"), "displayName": "RFM Segment"},
                        {**col_field("Dim_RFM_Segments", "rfm_code"), "displayName": "RFM Code"},
                    ]
                }
            },
            vc_objects=container_chrome("Customer Profile"),
        ),
        make_kpi_card("p3-kpi-rec", 20, 206, 295, 102, 3, 3, "Avg Recency Days", "Recency (Days)"),
        make_kpi_card("p3-kpi-freq", 335, 206, 295, 102, 4, 4, "Avg Frequency", "Frequency (Orders)"),
        make_kpi_card("p3-kpi-mon", 650, 206, 295, 102, 5, 5, "Avg Monetary", "Monetary (USD)"),
        make_kpi_card("p3-kpi-aov", 965, 206, 295, 102, 6, 6, "Avg Order Value", "Average Order Value"),
        make_visual_base(
            "p3-orders", 20, 322, 1240, 382, 7, 7,
            "tableEx",
            query_state={
                "Values": {
                    "projections": [
                        {**col_field("Fact_Transactions", "InvoiceNo"), "displayName": "Invoice Number"},
                        {**col_field("Fact_Transactions", "OrderDate"), "displayName": "Order Date"},
                        {**col_field("Dim_Products", "Category"), "displayName": "Product Category"},
                        {**col_field("Dim_Products", "Description"), "displayName": "Description"},
                        {**col_field("Fact_Transactions", "Quantity"), "displayName": "Quantity"},
                        {**col_field("Fact_Transactions", "TotalAmount"), "displayName": "Total Amount"},
                    ]
                }
            },
            sort_def={"sort": [{"field": col_field("Fact_Transactions", "OrderDate")["field"], "direction": "Descending"}]},
            vc_objects=container_chrome("Transaction History"),
        ),
    ]
    write_page(
        pages_dir,
        p3_id,
        "Customer Detail",
        p3_visuals,
        drillthrough_field=("Dim_RFM_Segments", "customer_id"),
    )


def build_pbip_root() -> None:
    write_json(
        PBIP_FILE,
        {
            "$schema": SCHEMA_PBIP,
            "version": "1.0",
            "artifacts": [
                {
                    "report": {
                        "path": f"{PROJECT_NAME}.Report",
                    }
                }
            ],
            "settings": {
                "enableAutoRecovery": True,
            },
        },
    )


def main() -> None:
    build_semantic_model()
    build_report()
    build_pbip_root()
    print(f"Generated PBIP project at {PBIP_FILE}")
    print(f"  SemanticModel: {MODEL_DIR}")
    print(f"  Report (PBIR): {REPORT_DIR}")


if __name__ == "__main__":
    main()
