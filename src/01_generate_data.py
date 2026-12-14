"""Generate synthetic Online Retail raw CSVs and docs/Data_Dictionary.xlsx."""

from __future__ import annotations

import datetime as dt
import random
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

import numpy as np
import pandas as pd

SEED = 42
ROOT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT_DIR / "data" / "raw"
DOCS_DIR = ROOT_DIR / "docs"

COUNTRY_VARIANTS: dict[str, list[str]] = {
    "United Kingdom": ["United Kingdom", "UK", "U.K.", "united kingdom"],
    "United States": ["United States", "USA", "U.S.A.", "united states"],
    "Germany": ["Germany", "DE", "germany"],
    "France": ["France", "FRANCE", "france"],
    "Ireland": ["Ireland", "EIRE", "ireland"],
    "Netherlands": ["Netherlands", "NL", "netherlands"],
    "Spain": ["Spain", "SPAIN", "spain"],
    "Australia": ["Australia", "AU", "australia"],
}

COUNTRY_WEIGHTS = [0.58, 0.12, 0.08, 0.07, 0.05, 0.04, 0.03, 0.03]

PRODUCT_CATALOG: dict[str, list[tuple[str, float]]] = {
    "Home Decor": [
        ("Vintage Ceramic Vase", 18.50),
        ("Linen Cushion Cover", 12.00),
        ("Wooden Photo Frame", 9.95),
        ("Scented Soy Candle", 14.50),
        ("Woven Wall Basket", 24.00),
        ("Brass Table Clock", 32.50),
        ("Glass Terrarium Bowl", 21.00),
        ("Faux Eucalyptus Wreath", 27.50),
        ("Decorative Lantern", 29.00),
        ("Marble Coaster Set", 16.00),
        ("Velvet Throw Pillow", 19.50),
        ("Wall Mounted Mirror", 45.00),
        ("Cast Iron Doorstop", 15.00),
        ("Ceramic Planter Pot", 17.50),
        ("Cotton Table Runner", 22.00),
        ("Hanging Macrame Holder", 13.50),
        ("Antique Jewelry Box", 28.00),
        ("Minimalist Bookends", 25.00),
        ("Reed Diffuser Set", 18.00),
        ("Engraved Wooden Tray", 31.00),
    ],
    "Kitchenware": [
        ("Stainless Steel Kettle", 38.00),
        ("Porcelain Mug Set", 22.50),
        ("Bamboo Cutting Board", 16.50),
        ("Glass Storage Jars", 19.00),
        ("Silicone Baking Mat", 11.50),
        ("French Press Coffee Maker", 34.00),
        ("Cast Iron Skillet", 48.00),
        ("Enamel Mixing Bowl", 15.50),
        ("Ceramic Butter Dish", 12.50),
        ("Reusable Produce Bags", 9.00),
        ("Olive Wood Salad Servers", 14.00),
        ("Insulated Travel Tumbler", 21.50),
        ("Spice Rack Organizer", 26.00),
        ("Stoneware Dinner Plate", 13.00),
        ("Measuring Spoon Set", 8.50),
        ("Tea Infuser Bottle", 17.00),
        ("Cotton Apron Navy", 20.00),
        ("Electric Milk Frother", 23.00),
        ("Pastry Brush & Spatula", 10.50),
        ("Carafe Water Pitcher", 24.50),
    ],
    "Stationery": [
        ("Hardcover Dotted Notebook", 11.00),
        ("Fountain Pen Classic", 19.50),
        ("Washi Tape Assortment", 7.50),
        ("Weekly Desk Planner", 13.00),
        ("Calligraphy Brush Set", 16.00),
        ("Kraft Gift Tags Pack", 5.50),
        ("Brass Paperclip Tin", 6.50),
        ("Watercolor Sketchpad", 14.50),
        ("Leather Pencil Case", 18.00),
        ("Sticky Notes Pastel Set", 6.00),
        ("Floral Greeting Cards", 9.50),
        ("Desk Calendar Stand", 12.00),
        ("Gel Ink Pen Set", 10.00),
        ("Wax Seal Stamp Kit", 22.00),
        ("Origami Paper Pack", 8.00),
        ("Bookmark Tassel Trio", 5.00),
        ("Magnetic Whiteboard", 27.00),
        ("Document Organizer Folder", 15.00),
        ("Embossed Journal A5", 17.50),
        ("Highlighter Pastel Pack", 7.00),
    ],
    "Gifts & Party": [
        ("Birthday Bunting Banner", 8.50),
        ("Rose Gold Balloons Pack", 7.00),
        ("Luxury Gift Wrap Roll", 6.50),
        ("Party Paper Straws", 4.50),
        ("Confetti Popper Set", 9.00),
        ("Artisan Chocolate Box", 24.00),
        ("Spa Bath Bomb Set", 21.00),
        ("Velvet Drawstring Pouches", 10.00),
        ("Champagne Flute Pair", 26.50),
        ("Photo Booth Props Kit", 11.50),
        ("Mini Polaroid Album", 14.00),
        ("Holiday Ornament Set", 18.50),
        ("Satin Ribbon Spools", 6.00),
        ("Cake Topper Acrylic", 8.00),
        ("Tea Sampler Gift Tin", 23.50),
        ("Sparkler Candle Pack", 5.50),
        ("Personalized Tote Bag", 15.50),
        ("Wooden Jigsaw Puzzle", 29.50),
        ("Aromatherapy Gift Box", 35.00),
        ("Confetti Tablecloth", 12.00),
    ],
    "Lighting": [
        ("Copper Fairy String Lights", 12.50),
        ("Nordic Desk Lamp", 42.00),
        ("Salt Crystal Night Light", 19.00),
        ("LED Pillar Candle Trio", 24.00),
        ("Paper Star Lantern", 11.00),
        ("Industrial Wall Sconce", 52.00),
        ("Solar Garden Stakes", 28.50),
        ("Neon Desk Sign Cloud", 25.00),
        ("Amber Edison Bulb", 9.50),
        ("Rattan Pendant Shade", 46.00),
        ("Bedside Touch Lamp", 33.00),
        ("Festoon Outdoor Lights", 39.00),
        ("Glass Tea Light Holder", 7.50),
        ("Rechargeable Book Light", 15.00),
        ("Himalayan Candle Holder", 14.00),
        ("Warm Globe Garland", 18.00),
        ("Brass Candlestick Pair", 27.00),
        ("Motion Sensor Closet Light", 16.50),
        ("Ceramic Table Lamp", 49.00),
        ("Twinkle Curtain Lights", 21.00),
    ],
    "Accessories": [
        ("Canvas Market Tote", 14.00),
        ("Wool Scarf Herringbone", 26.00),
        ("Leather Cardholder", 22.00),
        ("Enamel Pin Botanical", 6.50),
        ("Compact Travel Umbrella", 18.50),
        ("Brass Keychain Ring", 9.00),
        ("Cotton Cosmetic Pouch", 12.50),
        ("Polarized Sunglasses", 29.00),
        ("Silk Hair Scrunchie Set", 11.00),
        ("Knitted Beanie Hat", 16.00),
        ("Luggage Tag Leather", 10.50),
        ("Stainless Water Bottle", 23.00),
        ("Microfiber Glasses Cloth", 4.50),
        ("Foldable Shopping Bag", 8.50),
        ("Beaded Bracelet Set", 13.50),
        ("Passport Cover Faux Leather", 15.00),
        ("Phone Wrist Strap", 9.50),
        ("Bamboo Hairbrush", 14.50),
        ("Travel Jewelry Case", 24.50),
        ("Patterned Crew Socks", 7.50),
    ],
}

FIRST_NAMES = [
    "Oliver", "Amelia", "George", "Isla", "Arthur", "Ava", "Noah", "Sophia",
    "Liam", "Mia", "Ethan", "Charlotte", "Lucas", "Harper", "Mason", "Evelyn",
    "Henry", "Grace", "Leo", "Chloe", "Hugo", "Clara", "Oscar", "Hannah",
    "Felix", "Nora", "Julian", "Ella", "Samuel", "Lily",
]

LAST_NAMES = [
    "Smith", "Johnson", "Williams", "Brown", "Taylor", "Davies", "Wilson", "Evans",
    "Thomas", "Roberts", "Walker", "Wright", "Thompson", "White", "Hall", "Green",
    "Clark", "Lewis", "King", "Baker", "Muller", "Schmidt", "Bernard", "Dubois",
    "Garcia", "Lopez", "Jansen", "Visser", "Murphy", "Kelly",
]


def _pick_country_variant(clean_country: str, rng: np.random.Generator, messy_prob: float) -> str:
    variants = COUNTRY_VARIANTS[clean_country]
    if rng.random() < messy_prob:
        return str(rng.choice(variants[1:]))
    return clean_country


def _format_messy_date(dt_obj: dt.datetime, fmt_choice: int) -> str:
    if fmt_choice == 0:
        return dt_obj.strftime("%d/%m/%Y %H:%M")
    if fmt_choice == 1:
        return dt_obj.strftime("%Y/%m/%d")
    return dt_obj.strftime("%m-%d-%Y")


def generate_customers(n_customers: int, rng: np.random.Generator) -> tuple[pd.DataFrame, dict[str, str]]:
    """Create synthetic customers with inconsistent countries, mixed signup dates, and duplicates."""
    canonical_countries = list(COUNTRY_VARIANTS.keys())
    assigned_clean = rng.choice(canonical_countries, size=n_customers, p=COUNTRY_WEIGHTS)
    base_signup = dt.date(2023, 1, 1)

    rows = []
    customer_country_map: dict[str, str] = {}
    for idx in range(1, n_customers + 1):
        cid = f"CUST{idx:04d}"
        first = FIRST_NAMES[int(rng.integers(0, len(FIRST_NAMES)))]
        last = LAST_NAMES[int(rng.integers(0, len(LAST_NAMES)))]
        full_name = f"{first} {last}"
        email = f"{first.lower()}.{last.lower()}.{idx}@example.com"
        clean_country = str(assigned_clean[idx - 1])
        customer_country_map[cid] = clean_country

        raw_country = _pick_country_variant(clean_country, rng, messy_prob=0.22)
        signup_dt = base_signup + dt.timedelta(days=int(rng.integers(0, 365)))
        if rng.random() < 0.08:
            signup_str = signup_dt.strftime("%d/%m/%Y")
        elif rng.random() < 0.05:
            signup_str = signup_dt.strftime("%Y/%m/%d")
        else:
            signup_str = signup_dt.strftime("%Y-%m-%d")

        rows.append(
            {
                "CustomerID": cid,
                "CustomerName": full_name,
                "Email": email,
                "Country": raw_country,
                "SignupDate": signup_str,
            }
        )

    df = pd.DataFrame(rows)
    # Inject duplicate customer rows
    dup_indices = rng.choice(df.index, size=15, replace=False)
    df = pd.concat([df, df.loc[dup_indices]], ignore_index=True)
    return df, customer_country_map


def generate_products(rng: np.random.Generator) -> pd.DataFrame:
    """Create synthetic product catalog with a few duplicate product rows."""
    rows = []
    stock_num = 1001
    for category, items in PRODUCT_CATALOG.items():
        for desc, price in items:
            rows.append(
                {
                    "StockCode": f"STK{stock_num}",
                    "Description": desc,
                    "Category": category,
                    "UnitPrice": round(float(price), 2),
                }
            )
            stock_num += 1

    df = pd.DataFrame(rows)
    dup_indices = rng.choice(df.index, size=5, replace=False)
    df = pd.concat([df, df.loc[dup_indices]], ignore_index=True)
    return df


def generate_transactions(
    customer_country_map: dict[str, str],
    products_df: pd.DataFrame,
    rng: np.random.Generator,
) -> pd.DataFrame:
    """Generate realistic orders plus injected dirty records."""
    unique_products = products_df.drop_duplicates(subset=["StockCode"]).reset_index(drop=True)
    customer_ids = list(customer_country_map.keys())
    rng.shuffle(customer_ids)

    ref_end = dt.datetime(2025, 12, 31, 18, 0, 0)
    start_date = dt.datetime(2024, 1, 1, 9, 0, 0)
    total_span_days = (ref_end - start_date).days

    # Assign behavioral profiles so RFM segments form naturally
    n = len(customer_ids)
    profiles = (
        ["champion"] * int(0.18 * n)
        + ["loyal"] * int(0.22 * n)
        + ["potential"] * int(0.22 * n)
        + ["at_risk"] * int(0.20 * n)
    )
    profiles += ["lost"] * (n - len(profiles))
    rng.shuffle(profiles)

    tx_rows = []
    invoice_counter = 100001

    for cid, profile in zip(customer_ids, profiles):
        clean_country = customer_country_map[cid]
        if profile == "champion":
            n_orders = int(rng.integers(8, 17))
            last_recency = int(rng.integers(1, 35))
            earliest_days_ago = int(rng.integers(320, total_span_days))
            qty_low, qty_high = 3, 14
            items_low, items_high = 2, 5
        elif profile == "loyal":
            n_orders = int(rng.integers(5, 10))
            last_recency = int(rng.integers(20, 85))
            earliest_days_ago = int(rng.integers(260, total_span_days))
            qty_low, qty_high = 2, 10
            items_low, items_high = 1, 4
        elif profile == "potential":
            n_orders = int(rng.integers(1, 4))
            last_recency = int(rng.integers(3, 55))
            earliest_days_ago = int(rng.integers(last_recency + 5, 220))
            qty_low, qty_high = 1, 6
            items_low, items_high = 1, 3
        elif profile == "at_risk":
            n_orders = int(rng.integers(4, 9))
            last_recency = int(rng.integers(95, 240))
            earliest_days_ago = int(rng.integers(350, total_span_days))
            qty_low, qty_high = 2, 9
            items_low, items_high = 1, 4
        else:  # lost
            n_orders = int(rng.integers(1, 4))
            last_recency = int(rng.integers(260, 650))
            earliest_days_ago = int(rng.integers(last_recency + 5, total_span_days))
            qty_low, qty_high = 1, 5
            items_low, items_high = 1, 3

        if n_orders == 1:
            order_days_ago = [last_recency]
        else:
            other_days = sorted(
                rng.integers(last_recency + 1, max(last_recency + 2, earliest_days_ago), size=n_orders - 1).tolist()
            )
            order_days_ago = [last_recency] + other_days

        for days_ago in order_days_ago:
            inv_no = f"INV{invoice_counter}"
            invoice_counter += 1
            order_dt = ref_end - dt.timedelta(
                days=int(days_ago),
                hours=int(rng.integers(0, 10)),
                minutes=int(rng.integers(0, 60)),
                seconds=int(rng.integers(0, 60)),
            )

            if rng.random() < 0.03:
                date_str = _format_messy_date(order_dt, int(rng.integers(0, 3)))
            else:
                date_str = order_dt.strftime("%Y-%m-%d %H:%M:%S")

            n_items = int(rng.integers(items_low, items_high + 1))
            chosen_idx = rng.choice(unique_products.index, size=n_items, replace=False)
            raw_country = _pick_country_variant(clean_country, rng, messy_prob=0.18)

            for p_idx in chosen_idx:
                prod = unique_products.loc[p_idx]
                tx_rows.append(
                    {
                        "InvoiceNo": inv_no,
                        "StockCode": prod["StockCode"],
                        "Description": prod["Description"],
                        "Quantity": int(rng.integers(qty_low, qty_high + 1)),
                        "InvoiceDate": date_str,
                        "UnitPrice": float(prod["UnitPrice"]),
                        "CustomerID": cid,
                        "Country": raw_country,
                    }
                )

    df = pd.DataFrame(tx_rows)

    # 1. Inject missing CustomerIDs (~450 rows)
    missing_cid_idx = rng.choice(df.index, size=450, replace=False)
    df.loc[missing_cid_idx, "CustomerID"] = np.nan

    # 2. Inject negative quantities / refunds (~320 rows)
    available_idx = df.index.difference(missing_cid_idx)
    refund_idx = rng.choice(available_idx, size=320, replace=False)
    df.loc[refund_idx, "Quantity"] = -rng.integers(1, 12, size=len(refund_idx))
    c_mask = rng.random(len(refund_idx)) < 0.5
    df.loc[refund_idx[c_mask], "InvoiceNo"] = "C" + df.loc[refund_idx[c_mask], "InvoiceNo"].astype(str)

    # 3. Inject unparseable bad date formats (~85 rows)
    available_idx = available_idx.difference(refund_idx)
    bad_date_idx = rng.choice(available_idx, size=85, replace=False)
    bad_dates = ["INVALID_DATE", "2025-13-45", "31/02/2025", "N/A", ""]
    df.loc[bad_date_idx, "InvoiceDate"] = rng.choice(bad_dates, size=len(bad_date_idx))

    # 4. Inject duplicate rows (~280 rows)
    dup_idx = rng.choice(df.index, size=280, replace=False)
    df = pd.concat([df, df.loc[dup_idx]], ignore_index=True)

    # Shuffle deterministically
    df = df.sample(frac=1.0, random_state=SEED).reset_index(drop=True)
    return df


def _col_letter(col_idx: int) -> str:
    result = ""
    while col_idx > 0:
        col_idx, rem = divmod(col_idx - 1, 26)
        result = chr(65 + rem) + result
    return result


def write_xlsx(path: Path, sheets: list[tuple[str, list[str], list[list[object]]]]) -> None:
    """Write a styled multi-sheet OOXML .xlsx file using Python standard library."""
    content_types = [
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">',
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>',
        '<Default Extension="xml" ContentType="application/xml"/>',
        '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>',
        '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>',
    ]
    for i in range(1, len(sheets) + 1):
        content_types.append(
            f'<Override PartName="/xl/worksheets/sheet{i}.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        )
    content_types.append("</Types>")

    root_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
        'Target="xl/workbook.xml"/>'
        "</Relationships>"
    )

    wb_sheets = []
    wb_rels = []
    for i, (sheet_name, _, _) in enumerate(sheets, start=1):
        wb_sheets.append(f'<sheet name="{escape(sheet_name[:31])}" sheetId="{i}" r:id="rId{i}"/>')
        wb_rels.append(
            f'<Relationship Id="rId{i}" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
            f'Target="worksheets/sheet{i}.xml"/>'
        )
    wb_rels.append(
        f'<Relationship Id="rId{len(sheets) + 1}" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" '
        'Target="styles.xml"/>'
    )

    workbook_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        f'<sheets>{"".join(wb_sheets)}</sheets>'
        "</workbook>"
    )
    workbook_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        f'{"".join(wb_rels)}'
        "</Relationships>"
    )

    styles_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<fonts count="2">'
        '<font><sz val="11"/><name val="Calibri"/></font>'
        '<font><b/><sz val="11"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font>'
        '</fonts>'
        '<fills count="3">'
        '<fill><patternFill patternType="none"/></fill>'
        '<fill><patternFill patternType="gray125"/></fill>'
        '<fill><patternFill patternType="solid"><fgColor rgb="FF1F4E78"/><bgColor indexed="64"/></patternFill></fill>'
        '</fills>'
        '<borders count="2">'
        '<border><left/><right/><top/><bottom/><diagonal/></border>'
        '<border><left style="thin"><color rgb="FFD9D9D9"/></left>'
        '<right style="thin"><color rgb="FFD9D9D9"/></right>'
        '<top style="thin"><color rgb="FFD9D9D9"/></top>'
        '<bottom style="thin"><color rgb="FFD9D9D9"/></bottom><diagonal/></border>'
        '</borders>'
        '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
        '<cellXfs count="3">'
        '<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
        '<xf numFmtId="0" fontId="1" fillId="2" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1"/>'
        '<xf numFmtId="0" fontId="0" fillId="0" borderId="1" xfId="0" applyBorder="1" applyAlignment="1">'
        '<alignment vertical="top" wrapText="1"/></xf>'
        '</cellXfs>'
        "</styleSheet>"
    )

    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", "".join(content_types))
        zf.writestr("_rels/.rels", root_rels)
        zf.writestr("xl/workbook.xml", workbook_xml)
        zf.writestr("xl/_rels/workbook.xml.rels", workbook_rels_xml)
        zf.writestr("xl/styles.xml", styles_xml)

        for idx, (_, headers, rows) in enumerate(sheets, start=1):
            all_rows = [headers] + rows
            col_widths = [len(str(h)) for h in headers]
            for r in rows:
                for c_i, val in enumerate(r):
                    col_widths[c_i] = max(col_widths[c_i], min(55, len(str(val))))

            cols_xml = "".join(
                f'<col min="{c_i}" max="{c_i}" width="{min(58, w + 4)}" customWidth="1"/>'
                for c_i, w in enumerate(col_widths, start=1)
            )

            row_xml_parts = []
            for r_i, row_vals in enumerate(all_rows, start=1):
                style_id = "1" if r_i == 1 else "2"
                cells = []
                for c_i, val in enumerate(row_vals, start=1):
                    ref = f"{_col_letter(c_i)}{r_i}"
                    if isinstance(val, (int, float)) and not isinstance(val, bool) and r_i > 1:
                        cells.append(f'<c r="{ref}" s="{style_id}"><v>{val}</v></c>')
                    else:
                        text = escape(str(val))
                        cells.append(
                            f'<c r="{ref}" t="inlineStr" s="{style_id}"><is><t>{text}</t></is></c>'
                        )
                row_xml_parts.append(f'<row r="{r_i}">{"".join(cells)}</row>')

            sheet_xml = (
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
                '<sheetViews><sheetView workbookViewId="0">'
                '<pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/>'
                '</sheetView></sheetViews>'
                f'<cols>{cols_xml}</cols>'
                f'<sheetData>{"".join(row_xml_parts)}</sheetData>'
                "</worksheet>"
            )
            zf.writestr(f"xl/worksheets/sheet{idx}.xml", sheet_xml)


def build_data_dictionary(raw_files: dict[str, Path], out_path: Path) -> None:
    """Inspect raw CSV files and create docs/Data_Dictionary.xlsx."""
    descriptions = {
        ("customers.csv", "CustomerID"): ("TEXT (PK)", "Unique customer identifier (CUST0001..). Deduplicated in cleaning."),
        ("customers.csv", "CustomerName"): ("TEXT", "Customer full name."),
        ("customers.csv", "Email"): ("TEXT", "Synthetic contact email address."),
        ("customers.csv", "Country"): ("TEXT", "Customer country; raw file has messy aliases standardized in cleaning."),
        ("customers.csv", "SignupDate"): ("DATE (YYYY-MM-DD)", "Account registration date; mixed date formats standardized."),
        ("products.csv", "StockCode"): ("TEXT (PK)", "Unique product SKU identifier (STK1001..). Deduplicated in cleaning."),
        ("products.csv", "Description"): ("TEXT", "Product name/description."),
        ("products.csv", "Category"): ("TEXT", "Product category (6 retail categories)."),
        ("products.csv", "UnitPrice"): ("REAL (> 0)", "Catalog unit price in base currency."),
        ("transactions.csv", "InvoiceNo"): ("TEXT", "Invoice identifier; C-prefixed invoices represent refunds/cancellations."),
        ("transactions.csv", "StockCode"): ("TEXT (FK)", "Product SKU referencing products.StockCode."),
        ("transactions.csv", "Description"): ("TEXT", "Product description at time of order."),
        ("transactions.csv", "Quantity"): ("INTEGER (> 0)", "Units purchased; negative quantities indicate refunds and are excluded."),
        ("transactions.csv", "InvoiceDate"): ("DATETIME (YYYY-MM-DD HH:MM:SS)", "Order timestamp; mixed formats standardized, invalid dates dropped."),
        ("transactions.csv", "UnitPrice"): ("REAL (> 0)", "Unit price charged on the line item."),
        ("transactions.csv", "CustomerID"): ("TEXT (FK)", "Customer identifier referencing customers.CustomerID; nulls dropped."),
        ("transactions.csv", "Country"): ("TEXT", "Order country; inconsistent variants standardized in cleaning."),
    }

    summary_headers = [
        "Table / File",
        "Relative Path",
        "Raw Row Count",
        "Column Count",
        "Primary Key",
        "Description",
        "Injected Raw Quality Issues",
    ]
    summary_rows = []

    dict_headers = [
        "File",
        "Column Name",
        "Raw Pandas Dtype",
        "Clean Target Type",
        "Null Count",
        "Unique Count",
        "Sample Values",
        "Description & Cleaning Rule",
    ]
    dict_rows = []

    file_meta = {
        "customers.csv": ("CustomerID", "Customer master table", "Duplicate rows, inconsistent country names, mixed signup date formats"),
        "products.csv": ("StockCode", "Product catalog dimension", "Duplicate product rows"),
        "transactions.csv": (
            "Composite (InvoiceNo, StockCode)",
            "Retail order line items",
            "Duplicate rows, missing CustomerIDs, negative quantities (refunds), bad date formats, inconsistent country names",
        ),
    }

    for fname, fpath in raw_files.items():
        df = pd.read_csv(fpath, dtype=str, keep_default_na=False)
        df_typed = pd.read_csv(fpath)
        pk, desc, issues = file_meta[fname]
        summary_rows.append([fname, f"data/raw/{fname}", int(len(df)), int(len(df.columns)), pk, desc, issues])

        for col in df.columns:
            null_count = int(df_typed[col].isna().sum())
            non_null = df_typed[col].dropna().astype(str)
            unique_count = int(non_null.nunique())
            samples = ", ".join(non_null.drop_duplicates().head(3).tolist())
            target_type, col_desc = descriptions[(fname, col)]
            dict_rows.append(
                [
                    fname,
                    col,
                    str(df_typed[col].dtype),
                    target_type,
                    null_count,
                    unique_count,
                    samples,
                    col_desc,
                ]
            )

    country_headers = ["Raw Variant", "Standardized Country"]
    country_rows = []
    for clean_name, variants in COUNTRY_VARIANTS.items():
        for v in variants:
            if v != clean_name:
                country_rows.append([v, clean_name])

    write_xlsx(
        out_path,
        [
            ("Summary", summary_headers, summary_rows),
            ("Data_Dictionary", dict_headers, dict_rows),
            ("Country_Mapping", country_headers, country_rows),
        ],
    )


def main() -> None:
    random.seed(SEED)
    rng = np.random.default_rng(SEED)

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    DOCS_DIR.mkdir(parents=True, exist_ok=True)

    customers_df, customer_country_map = generate_customers(n_customers=1000, rng=rng)
    products_df = generate_products(rng=rng)
    transactions_df = generate_transactions(customer_country_map, products_df, rng=rng)

    customers_path = RAW_DIR / "customers.csv"
    products_path = RAW_DIR / "products.csv"
    transactions_path = RAW_DIR / "transactions.csv"

    customers_df.to_csv(customers_path, index=False)
    products_df.to_csv(products_path, index=False)
    transactions_df.to_csv(transactions_path, index=False)

    dict_path = DOCS_DIR / "Data_Dictionary.xlsx"
    build_data_dictionary(
        {
            "customers.csv": customers_path,
            "products.csv": products_path,
            "transactions.csv": transactions_path,
        },
        dict_path,
    )

    print(f"Generated {customers_path}: {len(customers_df)} rows")
    print(f"Generated {products_path}: {len(products_df)} rows")
    print(f"Generated {transactions_path}: {len(transactions_df)} rows")
    print(f"Generated {dict_path}")


if __name__ == "__main__":
    main()
