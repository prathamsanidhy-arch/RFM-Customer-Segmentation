"""Validate the generated PBIP project (JSON, TMDL, relationships, PBIR visuals, and KPI parity)."""

from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
REPORTS_DIR = ROOT_DIR / "reports"
PROJECT_NAME = "RFM_Customer_Segmentation"

PBIP_FILE = REPORTS_DIR / f"{PROJECT_NAME}.pbip"
MODEL_DIR = REPORTS_DIR / f"{PROJECT_NAME}.SemanticModel"
REPORT_DIR = REPORTS_DIR / f"{PROJECT_NAME}.Report"


def parse_tmdl_tables(tables_dir: Path) -> dict[str, dict[str, set[str]]]:
    """Parse table, column, and measure names from TMDL files."""
    schema: dict[str, dict[str, set[str]]] = {}
    for tmdl_path in sorted(tables_dir.glob("*.tmdl")):
        text = tmdl_path.read_text(encoding="utf-8")
        lines = text.splitlines()
        table_name = None
        cols: set[str] = set()
        measures: set[str] = set()

        for line in lines:
            assert not line.startswith(" "), f"Unexpected leading space indentation in {tmdl_path}: {line!r}"
            m_tbl = re.match(r"^table\s+'?([^']+?)'?\s*$", line)
            if m_tbl:
                table_name = m_tbl.group(1)
                continue
            m_col = re.match(r"^\tcolumn\s+'?([^']+?)'?\s*$", line)
            if m_col:
                cols.add(m_col.group(1))
                continue
            m_meas = re.match(r"^\tmeasure\s+'?([^'=]+?)'?\s*=", line)
            if m_meas:
                measures.add(m_meas.group(1).strip())
                continue

        assert table_name is not None, f"No table declaration found in {tmdl_path}"
        assert tmdl_path.stem == table_name, f"Filename {tmdl_path.name} != table {table_name}"
        schema[table_name] = {"columns": cols, "measures": measures}
    return schema


def validate_pbip_and_model() -> tuple[dict[str, dict[str, set[str]]], list[dict[str, str]]]:
    """Validate .pbip, .SemanticModel TMDL files, and relationships."""
    assert PBIP_FILE.exists(), f"Missing {PBIP_FILE}"
    pbip = json.loads(PBIP_FILE.read_text(encoding="utf-8"))
    assert pbip.get("version") == "1.0"
    assert "$schema" in pbip and "pbipProperties" in pbip["$schema"]
    rel_report_path = pbip["artifacts"][0]["report"]["path"]
    assert (PBIP_FILE.parent / rel_report_path).resolve() == REPORT_DIR.resolve()

    pbism = json.loads((MODEL_DIR / "definition.pbism").read_text(encoding="utf-8"))
    assert pbism.get("version") == "4.0"
    assert (MODEL_DIR / ".platform").exists()

    def_dir = MODEL_DIR / "definition"
    db_text = (def_dir / "database.tmdl").read_text(encoding="utf-8")
    assert "compatibilityLevel:" in db_text

    model_text = (def_dir / "model.tmdl").read_text(encoding="utf-8")
    ref_tables = re.findall(r"^ref table\s+(.+)$", model_text, flags=re.MULTILINE)
    tmdl_schema = parse_tmdl_tables(def_dir / "tables")
    assert set(ref_tables) == set(tmdl_schema.keys()), f"ref table mismatch: {ref_tables} vs {list(tmdl_schema.keys())}"

    # Verify M CSV file paths actually exist on disk
    for tmdl_path in (def_dir / "tables").glob("*.tmdl"):
        content = tmdl_path.read_text(encoding="utf-8")
        for csv_ref in re.findall(r'File\.Contents\("([^"]+)"\)', content):
            assert Path(csv_ref).exists(), f"Missing CSV referenced in {tmdl_path.name}: {csv_ref}"

    # Verify relationships
    rel_text = (def_dir / "relationships.tmdl").read_text(encoding="utf-8")
    rel_blocks = [b.strip() for b in rel_text.split("\n\n") if b.strip()]
    parsed_rels: list[dict[str, str]] = []
    for block in rel_blocks:
        from_m = re.search(r"fromColumn:\s*([^\s.]+)\.([^\s]+)", block)
        to_m = re.search(r"toColumn:\s*([^\s.]+)\.([^\s]+)", block)
        assert from_m and to_m, f"Invalid relationship block:\n{block}"
        ft, fc = from_m.group(1), from_m.group(2)
        tt, tc = to_m.group(1), to_m.group(2)
        assert fc in tmdl_schema[ft]["columns"], f"Missing fromColumn {ft}.{fc}"
        assert tc in tmdl_schema[tt]["columns"], f"Missing toColumn {tt}.{tc}"
        cross = re.search(r"crossFilteringBehavior:\s*(\S+)", block)
        fc_card = re.search(r"fromCardinality:\s*(\S+)", block)
        tc_card = re.search(r"toCardinality:\s*(\S+)", block)
        parsed_rels.append(
            {
                "from": f"{ft}[{fc}]",
                "to": f"{tt}[{tc}]",
                "cardinality": f"{fc_card.group(1) if fc_card else 'many'}:{tc_card.group(1) if tc_card else 'one'}",
                "crossFilter": cross.group(1) if cross else "oneDirection",
            }
        )

    assert len(parsed_rels) == 4, f"Expected 4 relationships, got {len(parsed_rels)}"
    print(f"TMDL validated: {len(tmdl_schema)} tables, {len(parsed_rels)} relationships, {len(tmdl_schema['_Measures']['measures'])} measures.")
    return tmdl_schema, parsed_rels


def validate_pbir_report(tmdl_schema: dict[str, dict[str, set[str]]]) -> dict[str, object]:
    """Validate PBIR files, visual bounding boxes, field references, and drill-through config."""
    pbir = json.loads((REPORT_DIR / "definition.pbir").read_text(encoding="utf-8"))
    assert pbir.get("version") == "4.0"
    model_rel = pbir["datasetReference"]["byPath"]["path"]
    assert (REPORT_DIR / model_rel).resolve() == MODEL_DIR.resolve()
    assert (REPORT_DIR / ".platform").exists()

    def_dir = REPORT_DIR / "definition"
    version_meta = json.loads((def_dir / "version.json").read_text(encoding="utf-8"))
    assert version_meta.get("version") == "2.0.0"

    report_json = json.loads((def_dir / "report.json").read_text(encoding="utf-8"))
    custom_theme_name = report_json["themeCollection"]["customTheme"]["name"]
    theme_path = REPORT_DIR / "StaticResources" / "RegisteredResources" / custom_theme_name
    assert theme_path.exists(), f"Missing theme file: {theme_path}"
    json.loads(theme_path.read_text(encoding="utf-8"))

    pages_meta = json.loads((def_dir / "pages" / "pages.json").read_text(encoding="utf-8"))
    page_ids = pages_meta["pageOrder"]
    assert len(page_ids) == 3

    page_summaries = []
    total_visuals = 0

    for pid in page_ids:
        pdir = def_dir / "pages" / pid
        pjson = json.loads((pdir / "page.json").read_text(encoding="utf-8"))
        w, h = pjson["width"], pjson["height"]
        assert w == 1280 and h == 720

        if pjson["displayName"] == "Customer Detail":
            assert pjson["pageBinding"]["type"] == "Drillthrough"
            flt = pjson["filterConfig"]["filters"][0]
            assert flt["howCreated"] == "Drillthrough"
            assert flt["field"]["Column"]["Expression"]["SourceRef"]["Entity"] == "Dim_RFM_Segments"
            assert flt["field"]["Column"]["Property"] == "customer_id"

        visual_boxes = []
        vis_types = []
        for vpath in sorted((pdir / "visuals").glob("*/visual.json")):
            total_visuals += 1
            vjson = json.loads(vpath.read_text(encoding="utf-8"))
            pos = vjson["position"]
            assert 0 <= pos["x"] and pos["x"] + pos["width"] <= w + 0.5, f"Visual out of X bounds in {vpath}"
            assert 0 <= pos["y"] and pos["y"] + pos["height"] <= h + 0.5, f"Visual out of Y bounds in {vpath}"
            visual_boxes.append((vpath.parent.name, pos["x"], pos["y"], pos["x"] + pos["width"], pos["y"] + pos["height"]))

            vis = vjson["visual"]
            vis_types.append(vis["visualType"])

            # Verify every Column and Measure reference exists in TMDL
            qstate = vis.get("query", {}).get("queryState", {})
            for role_name, role_obj in qstate.items():
                for proj in role_obj.get("projections", []):
                    fld = proj["field"]
                    if "Column" in fld:
                        ent = fld["Column"]["Expression"]["SourceRef"]["Entity"]
                        prop = fld["Column"]["Property"]
                        assert ent in tmdl_schema and prop in tmdl_schema[ent]["columns"], (
                            f"Unknown column {ent}.{prop} in {pjson['displayName']} ({role_name})"
                        )
                    elif "Measure" in fld:
                        ent = fld["Measure"]["Expression"]["SourceRef"]["Entity"]
                        prop = fld["Measure"]["Property"]
                        assert ent in tmdl_schema and prop in tmdl_schema[ent]["measures"], (
                            f"Unknown measure {ent}.{prop} in {pjson['displayName']} ({role_name})"
                        )

        # Check pairwise non-overlap of visual boxes
        for i in range(len(visual_boxes)):
            n1, x1a, y1a, x1b, y1b = visual_boxes[i]
            for j in range(i + 1, len(visual_boxes)):
                n2, x2a, y2a, x2b, y2b = visual_boxes[j]
                overlap_x = min(x1b, x2b) - max(x1a, x2a)
                overlap_y = min(y1b, y2b) - max(y1a, y2a)
                assert overlap_x <= 0 or overlap_y <= 0, (
                    f"Overlapping visuals on {pjson['displayName']}: {n1} and {n2}"
                )

        page_summaries.append(
            {
                "page_id": pid,
                "displayName": pjson["displayName"],
                "visual_count": len(visual_boxes),
                "visual_types": vis_types,
            }
        )

    print(f"PBIR validated: {len(page_summaries)} pages, {total_visuals} visuals, 0 overlaps, all TMDL refs valid.")
    return {"pages": page_summaries, "total_visuals": total_visuals}


def validate_dax_kpi_parity() -> dict[str, object]:
    """Independently simulate the exact Power BI DAX measures on the CSV tables and compare with reports/kpis.json."""
    cust = pd.read_csv(ROOT_DIR / "data" / "clean" / "customers.csv")
    prod = pd.read_csv(ROOT_DIR / "data" / "clean" / "products.csv")
    tx = pd.read_csv(ROOT_DIR / "data" / "clean" / "transactions.csv")
    rfm = pd.read_csv(REPORTS_DIR / "sql_outputs" / "01_customer_rfm_segments.csv", dtype={"rfm_code": str})
    kpis = json.loads((REPORTS_DIR / "kpis.json").read_text(encoding="utf-8"))

    # Simulate exact DAX definitions on the Power BI model
    total_revenue = round(float(tx["TotalAmount"].sum()), 2)
    total_orders = int(tx["InvoiceNo"].nunique())
    active_customers = int(tx["CustomerID"].nunique())
    total_units = int(tx["Quantity"].sum())
    aov = round(total_revenue / total_orders, 2)
    clv = round(total_revenue / active_customers, 2)
    repeat_customers = int((rfm["frequency"] >= 2).sum())
    repeat_rate = round(100.0 * repeat_customers / len(rfm), 2)

    assert len(cust) == 1000 and len(prod) == 120 and len(tx) == 15028 and len(rfm) == 996
    assert abs(total_revenue - kpis["overview"]["total_revenue"]) < 0.01
    assert total_orders == kpis["overview"]["total_orders"]
    assert active_customers == kpis["overview"]["active_rfm_customers"]
    assert total_units == kpis["overview"]["total_units_sold"]
    assert abs(aov - kpis["overview"]["avg_order_value"]) < 0.01
    assert abs(clv - kpis["overview"]["avg_customer_lifetime_value"]) < 0.01
    assert repeat_customers == kpis["overview"]["repeat_customers"]
    assert abs(repeat_rate - kpis["overview"]["repeat_customer_rate_pct"]) < 0.01

    # Simulate bidirectional Customer <-> RFM -> Fact_Transactions filter for each segment
    tx_seg = tx.merge(cust[["CustomerID"]], on="CustomerID").merge(
        rfm[["customer_id", "segment", "recency_days", "frequency", "monetary"]],
        left_on="CustomerID",
        right_on="customer_id",
        how="inner",
    )
    seg_results = []
    for seg_expected in kpis["segments"]:
        seg_name = seg_expected["segment"]
        rfm_sub = rfm[rfm["segment"] == seg_name]
        tx_sub = tx_seg[tx_seg["segment"] == seg_name]
        c_cnt = int(tx_sub["CustomerID"].nunique())
        rev = round(float(tx_sub["TotalAmount"].sum()), 2)
        assert c_cnt == seg_expected["customer_count"], f"{seg_name} count mismatch"
        assert abs(rev - seg_expected["total_revenue"]) < 0.01, f"{seg_name} revenue mismatch"
        assert len(rfm_sub) == c_cnt
        seg_results.append({"segment": seg_name, "customers": c_cnt, "revenue": rev})

    print("DAX-to-kpis.json simulation passed: 100% parity across all overview KPIs and 5 segments.")
    return {
        "total_revenue": total_revenue,
        "total_orders": total_orders,
        "active_customers": active_customers,
        "aov": aov,
        "clv": clv,
        "repeat_customers": repeat_customers,
        "repeat_rate": repeat_rate,
        "segments": seg_results,
    }


def main() -> None:
    tmdl_schema, rels = validate_pbip_and_model()
    pbir_info = validate_pbir_report(tmdl_schema)
    kpi_info = validate_dax_kpi_parity()
    summary = {
        "tables": list(tmdl_schema.keys()),
        "relationships": rels,
        "measures": sorted(tmdl_schema["_Measures"]["measures"]),
        "pbir": pbir_info,
        "kpi_parity": kpi_info,
    }
    out_json = REPORTS_DIR / "pbip_validation_snapshot.json"
    out_json.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"Saved validation snapshot to {out_json}")


if __name__ == "__main__":
    main()
