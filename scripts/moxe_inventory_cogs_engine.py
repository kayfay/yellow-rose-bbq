#!/usr/bin/env python3
"""
Yellow Rose BBQ — US Foods MOXE Supply Chain, Walk-the-Shop Inventory & 4-Bucket COGS Engine
Builds:
1. Walk-the-Shop Physical Inventory & Par-Level Sheet (CSV & HTML, grouped by 4 walk zones)
2. POS-to-Supply Theoretical vs. Actual Depletion Engine (33,070 Clover POS line items -> US Foods SKUs)
3. True 4-Bucket COGS Engine & Shrinkage/Over-Use Alerter
Security Invariant: All local cost/inventory outputs are written to data/vendor_invoices/reports/ with mode 0600.
"""

from __future__ import annotations

import csv
import html
import json
import os
import re
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Tuple

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
VENDOR_DIR = BASE_DIR / "data" / "vendor_invoices"
REPORTS_DIR = VENDOR_DIR / "reports"
DETAIL_CSV = VENDOR_DIR / "YRBBQ_Detail_Data_2026-11-15.csv"
USAGE_CSV = VENDOR_DIR / "YRBBQ_Product_Usage_2026-11-15.csv"
MASTER_POS_DB = BASE_DIR / "data" / "clover_sales_master.db"
FALLBACK_POS_DB = BASE_DIR / "clover_api" / "data" / "clover_sales.db"

INVOICE_WEEKS = 26.29  # 05/14/2026 -> 11/14/2026 (184 days / 7)

REQUIRED_USAGE_COLS = {
    "Product Description",
    "Product Number",
    "Brand",
    "Pack",
    "Net Weight Shipped",
    "Cases",
    "Dollars",
    "Class",
    "Category",
    "Group",
    "Catch Weight Ind",
    "Storage Location",
}

REQUIRED_DETAIL_COLS = {
    "Invoice Number",
    "Invoice Date",
    "Product Number",
    "Product Description",
    "Class Description",
    "Category Description",
    "Group Description",
    "Pack",
    "Cases Shipped",
    "Extended Price",
    "Catch Weight Ind",
    "Net Weight Shipped",
    "Storage Location",
}

PAPER_PACKAGING_KEYWORDS = (
    "tray",
    "container",
    "cup",
    "lid",
    "napkin",
    "fork",
    "knife",
    "spoon",
    "straw",
    "bag, t-shirt",
    "carry-out",
    "cater",
)

PIT_CONSUMABLE_KEYWORDS = (
    "glove",
    "foil",
    "pan, steamtable",
    "pan, sheet",
    "liner",
    "charcoal",
    "film",
    "tape, thermal",
    "grill brick",
    "scrubber",
    "dispenser",
)


def parse_money(val: Any) -> float:
    """Safely parse dollar strings like '$1,234.56', credit memos '($12.34)', or floats."""
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return 0.0
    s = str(val).replace("$", "").replace(",", "").strip()
    if not s:
        return 0.0
    neg = False
    if s.startswith("(") and s.endswith(")"):
        neg = True
        s = s[1:-1].strip()
    try:
        num = float(s)
        return -num if neg else num
    except ValueError:
        return 0.0


def parse_pack_units(pack_str: Any) -> Dict[str, Any]:
    """
    Parse US Foods Pack string into units_per_case and uom.
    Examples:
      '2/250 EA' -> {'units_per_case': 500.0, 'uom': 'EA'}
      '4/250 EA' -> {'units_per_case': 1000.0, 'uom': 'EA'}
      '12/60 EA' -> {'units_per_case': 720.0, 'uom': 'EA'}
      '10/50 EA' -> {'units_per_case': 500.0, 'uom': 'EA'}
      '24/250 EA'-> {'units_per_case': 6000.0, 'uom': 'EA'}
      '150 EA'   -> {'units_per_case': 150.0, 'uom': 'EA'}
      '4/5 LB'   -> {'units_per_case': 20.0, 'uom': 'LB'}
      '1 RL'     -> {'units_per_case': 1.0, 'uom': 'RL'}
    """
    raw = str(pack_str or "").strip().upper()
    if not raw:
        return {"units_per_case": 1.0, "uom": "CS", "raw_pack": ""}

    # Match multi-level like '3/2/4.9 LBA' or '2/250 EA' or '4/5 LB'
    m_multi3 = re.match(r"^(\d+(?:\.\d+)?)/(\d+(?:\.\d+)?)/(\d+(?:\.\d+)?)\s*([A-Z]+)", raw)
    if m_multi3:
        a, b, c, uom = float(m_multi3.group(1)), float(m_multi3.group(2)), float(m_multi3.group(3)), m_multi3.group(4)
        return {"units_per_case": round(a * b * c, 4), "uom": uom, "raw_pack": raw}

    m_multi2 = re.match(r"^(\d+(?:\.\d+)?)/(\d+(?:\.\d+)?)\s*([A-Z]+)", raw)
    if m_multi2:
        a, b, uom = float(m_multi2.group(1)), float(m_multi2.group(2)), m_multi2.group(3)
        return {"units_per_case": round(a * b, 4), "uom": uom, "raw_pack": raw}

    m_single = re.match(r"^(\d+(?:\.\d+)?)\s*([A-Z]+)", raw)
    if m_single:
        n, uom = float(m_single.group(1)), m_single.group(2)
        return {"units_per_case": round(n, 4), "uom": uom, "raw_pack": raw}

    return {"units_per_case": 1.0, "uom": "CS", "raw_pack": raw}


def classify_walk_zone(storage_loc: str, moxe_class: str) -> str:
    """
    Subdivide Storage Location + Class into the 4 physical Walk-the-Shop zones:
      1. Walk-In Cooler (Refrigerated)
      2. Freezer (Frozen)
      3. Dry Storage & Spice Rack (Dry — Grocery)
      4. Paper/Disposables Rack (Dry — Disposables)
    """
    loc = str(storage_loc or "").strip()
    cls = str(moxe_class or "").strip()
    if loc == "Refrigerated":
        return "1. Walk-In Cooler (Refrigerated)"
    if loc == "Frozen":
        return "2. Freezer (Frozen)"
    if any(k in cls for k in ("Disposables", "Equipment & Supplies", "Chemicals & Cleaning Agents")):
        return "4. Paper/Disposables Rack (Dry — Disposables)"
    return "3. Dry Storage & Spice Rack (Dry — Grocery)"


def classify_cogs_bucket(moxe_class: str, desc: str) -> str:
    """
    Partition all SKUs into the 4 Operational COGS Buckets:
      1. Bucket 1: Proteins
      2. Bucket 2: Sides / Grocery / Dairy / Produce
      3. Bucket 3: Paper & To-Go Packaging
      4. Bucket 4: Pit & Kitchen Consumables
    """
    cls = str(moxe_class or "").lower()
    d = str(desc or "").lower()

    if any(p in cls for p in ("beef", "pork", "poultry")):
        return "Bucket 1: Proteins"

    if any(c in cls for c in ("disposables", "equipment & supplies", "chemicals & cleaning agents")):
        if any(k in d for k in PIT_CONSUMABLE_KEYWORDS) or "chemical" in cls:
            return "Bucket 4: Pit & Kitchen Consumables"
        if any(k in d for k in PAPER_PACKAGING_KEYWORDS):
            return "Bucket 3: Paper & To-Go Packaging"
        return "Bucket 4: Pit & Kitchen Consumables"

    return "Bucket 2: Sides / Grocery / Dairy / Produce"


def _read_confined_moxe_csv(csv_path: Path, allowed_dir: Path) -> pd.DataFrame:
    """Read a MOXE CSV confined within data/vendor_invoices/ using UTF-8-SIG with cp1252 fallback."""
    resolved = csv_path.resolve()
    allowed_resolved = allowed_dir.resolve()
    try:
        resolved.relative_to(allowed_resolved)
    except ValueError as exc:
        raise ValueError(f"Path traversal blocked outside {allowed_resolved}: {resolved}") from exc
    if not resolved.exists():
        raise FileNotFoundError(f"Missing {resolved}")
    try:
        return pd.read_csv(resolved, encoding="utf-8-sig", low_memory=False)
    except UnicodeDecodeError:
        return pd.read_csv(resolved, encoding="cp1252", low_memory=False)


def validate_and_load_moxe() -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Validate schemas and completeness of both MOXE CSV exports."""
    allowed_dir = USAGE_CSV.parent
    df_usage = _read_confined_moxe_csv(USAGE_CSV, allowed_dir)
    df_detail = _read_confined_moxe_csv(DETAIL_CSV, allowed_dir)

    missing_u = REQUIRED_USAGE_COLS - set(df_usage.columns)
    missing_d = REQUIRED_DETAIL_COLS - set(df_detail.columns)
    if missing_u:
        raise ValueError(f"Usage CSV missing columns: {missing_u}")
    if missing_d:
        raise ValueError(f"Detail CSV missing columns: {missing_d}")

    if df_usage["Product Number"].nunique() != 176:
        raise ValueError(f"Expected 176 unique SKUs in Usage CSV, found {df_usage['Product Number'].nunique()}")
    if df_detail["Invoice Number"].nunique() != 157:
        raise ValueError(f"Expected 157 unique invoices in Detail CSV, found {df_detail['Invoice Number'].nunique()}")
    if len(df_detail) != 3060:
        raise ValueError(f"Expected 3060 delivery lines in Detail CSV, found {len(df_detail)}")

    return df_usage, df_detail


def build_walk_the_shop_inventory(df_usage: pd.DataFrame) -> List[Dict[str, Any]]:
    """Build the 176-SKU Walk-the-Shop Par-Level & Physical Count Sheet."""
    rows: List[Dict[str, Any]] = []
    for _, r in df_usage.iterrows():
        prod_num = int(r["Product Number"])
        desc = str(r["Product Description"]).strip()
        pack = str(r["Pack"]).strip()
        cases = float(r["Cases"] or 0.0)
        net_wt = float(r["Net Weight Shipped"] or 0.0)
        catch_ind = str(r["Catch Weight Ind"] or "N").strip()
        storage_loc = str(r["Storage Location"] or "Dry").strip()
        moxe_class = str(r["Class"] or "").strip()

        pack_info = parse_pack_units(pack)
        weekly_burn = round(cases / INVOICE_WEEKS, 2)
        par_level = round(weekly_burn * 1.25, 2)
        order_trigger = round(weekly_burn * 0.50, 2)

        zone = classify_walk_zone(storage_loc, moxe_class)
        bucket = classify_cogs_bucket(moxe_class, desc)

        rows.append({
            "Walk_Zone": zone,
            "COGS_Bucket": bucket,
            "US_Foods_Product_Number": prod_num,
            "Item_Name": desc,
            "Brand": str(r["Brand"] or "").strip(),
            "Pack_Size": pack,
            "Units_Per_Case": pack_info["units_per_case"],
            "Unit_UOM": pack_info["uom"],
            "Catch_Weight": catch_ind,
            "Total_Cases_26W": round(cases, 2),
            "Total_Net_Weight_Lbs": round(net_wt, 2),
            "Weekly_Burn_Rate_Cases": weekly_burn,
            "Recommended_Par_Cases": par_level,
            "Order_Trigger_Cases": order_trigger,
            "Physical_Case_Count": "",
            "Loose_Sleeve_Count": "",
        })

    rows.sort(key=lambda x: (x["Walk_Zone"], -x["Weekly_Burn_Rate_Cases"], x["Item_Name"]))
    return rows


def compute_pos_supply_depletion(df_usage: pd.DataFrame) -> List[Dict[str, Any]]:
    """
    Join Clover POS line items (33,070 records) against US Foods packaging, sides, and pit consumables.
    Uses order_type where populated and 55% Dine-In / 45% To-Go fallback when blank.
    """
    db_path = MASTER_POS_DB if (MASTER_POS_DB.exists() and MASTER_POS_DB.stat().st_size > 65536) else FALLBACK_POS_DB
    conn = sqlite3.connect(f"file:{db_path.resolve()}?mode=ro", uri=True)
    cur = conn.cursor()

    cur.execute("""
        SELECT l.item_name, COALESCE(l.quantity, 1.0) as qty, COALESCE(l.order_type, '') as otype,
               COALESCE(l.modifications, '') as mods, l.created_time as ts
        FROM order_line_items l
        INNER JOIN orders o ON l.order_id = o.order_id
        WHERE lower(COALESCE(o.state,'')) = 'locked'
          AND lower(COALESCE(l.item_name,'')) NOT LIKE '%failed%'
          AND lower(COALESCE(l.item_name,'')) NOT LIKE '%void%'
    """)
    raw_rows = cur.fetchall()
    conn.close()

    from clover_api.tz_utils import utc_to_et_date_str
    pos_rows = []
    for item_name, qty, otype, mods, ts in raw_rows:
        try:
            dt_et = utc_to_et_date_str(ts) if ts else ""
        except Exception:
            dt_et = str(ts)[:10] if ts else ""
        pos_rows.append((item_name, qty, otype, mods, dt_et))

    service_days = len({r[4] for r in pos_rows if r[4]}) or 90

    plate_items = {
        "2 meat plate",
        "bbq plate",
        "pitmaster platter &3 sm sides",
        "hill country trinity w/3sides",
        "bevo platter",
        "taco plate w/2 sides",
    }
    sandwich_or_small_items = {
        "moist sandwich",
        "lean sandwich",
        "pulled pork sandwich",
        "pork sandwich",
        "turkey sandwich",
        "bbq sandwich (brisket)",
        "crispy quesa taco brisket",
        "crispy quesa taco turkey",
        "quesabirria taco",
        "rosebud",
        "1/2 rack pork spare ribs",
        "full rack pork spare ribs",
        "5pc smoked wings",
    }

    dine_in_plates = 0.0
    to_go_plates = 0.0
    dine_in_small = 0.0
    to_go_small = 0.0
    drink_rings = 0.0
    mac_portions = 0.0
    fries_portions = 0.0
    green_bean_portions = 0.0

    for item_name, qty, otype, mods, _ in pos_rows:
        name_l = str(item_name or "").strip().lower()
        mods_l = str(mods or "").strip().lower()
        ot_l = str(otype or "").strip().lower()
        q = float(qty or 1.0)
        if q > 100:  # scale weight item in thousandths
            q = q / 1000.0

        if "dine" in ot_l or "here" in ot_l:
            p_dine, p_togo = 1.0, 0.0
        elif "to go" in ot_l or "togo" in ot_l or "take" in ot_l or "pick" in ot_l:
            p_dine, p_togo = 0.0, 1.0
        else:
            p_dine, p_togo = 0.55, 0.45

        if name_l in plate_items:
            dine_in_plates += q * p_dine
            to_go_plates += q * p_togo
        elif name_l in sandwich_or_small_items:
            dine_in_small += q * p_dine
            to_go_small += q * p_togo

        if "coca cola" in name_l or "drink" in name_l or "tea" in name_l or "lemonade" in name_l:
            drink_rings += q

        if "mac & cheese" in name_l or "mac & cheese" in mods_l:
            mac_portions += q
        if "french fries" in name_l or "french fries" in mods_l:
            fries_portions += q
        if "green beans" in name_l or "green beans" in mods_l:
            green_bean_portions += q

    # Scale 90-day POS window to 26.29-week (158 active service days) MOXE invoice window
    window_scale = (INVOICE_WEEKS * 6.0) / float(max(1, service_days))

    usage_by_num: Dict[int, Dict[str, Any]] = {}
    for _, r in df_usage.iterrows():
        pnum = int(r["Product Number"])
        usage_by_num[pnum] = {
            "desc": str(r["Product Description"]).strip(),
            "pack": str(r["Pack"]).strip(),
            "cases": float(r["Cases"] or 0.0),
            "units_per_case": parse_pack_units(r["Pack"])["units_per_case"],
            "uom": parse_pack_units(r["Pack"])["uom"],
        }

    # Theoretical unit consumption across the 26.29-week window for key tracked SKUs
    active_cook_days_26w = round(INVOICE_WEEKS * 6.0)
    tracked_specs = [
        (6805857, "3-Lb Checkered Tray (Dine-In Plates)", dine_in_plates * window_scale * 2.1),
        (6808851, "0.5-Lb Checkered Tray (Small/Sandwich/Sides)", (dine_in_small + to_go_small) * window_scale * 1.15),
        (1136410, "9x9.5 3-Cmpt Black Foam Clamshell (To-Go)", (to_go_plates + to_go_small * 0.5) * window_scale * 1.45),
        (9823631, "8-Oz Clear Deli Side Cup (2 per To-Go Plate)", (to_go_plates * 2.0 + to_go_small * 0.6) * window_scale * 1.15),
        (9275051, "8-32 Oz Flat Deli Lid", (to_go_plates * 2.0 + to_go_small * 0.8) * window_scale * 1.15),
        (9189087, "Thank-You T-Shirt Carry-Out Bag", (to_go_plates + to_go_small * 0.7) * window_scale * 1.35),
        (8438826, "24-Oz Clear PET Cold Cup", drink_rings * 0.65 * window_scale * 2.8),
        (697134, "12-14 Oz Clear PET Cold Cup", drink_rings * 0.35 * window_scale * 2.2),
        (2951010, "12-24 Oz Straw-Slotted Cold Lid", drink_rings * window_scale * 1.95),
        (8739732, "Heavyweight Black Fork", (dine_in_plates + to_go_plates + dine_in_small + to_go_small) * window_scale * 1.6),
        (8739955, "Heavyweight Black Knife", (dine_in_plates + to_go_plates + dine_in_small + to_go_small) * window_scale * 1.6),
        (8869828, "Brown Interfold Dispenser Napkin", (dine_in_plates + to_go_plates + dine_in_small + to_go_small) * window_scale * 13.0),
        (4577810, "XL Black Nitrile Gloves (Pit & Line)", active_cook_days_26w * 580.0),
        (1040148, "18\"x500' Heavy-Duty Aluminum Foil Roll", active_cook_days_26w * 0.30),
        (9357567, "1/2 Size Deep Foil Steamtable Pan", active_cook_days_26w * 19.5),
        (7737109, "1/2 Size Foil Steamtable Pan Lid", active_cook_days_26w * 16.5),
        (2926070, "20-Lb Hardwood Briquet Charcoal Bag", active_cook_days_26w * 0.30),
    ]

    depletion_rows: List[Dict[str, Any]] = []
    for pnum, role_label, theo_units in tracked_specs:
        if pnum not in usage_by_num:
            continue
        u = usage_by_num[pnum]
        upc = max(1.0, u["units_per_case"])
        theo_cases = round(theo_units / upc, 2)
        deliv_cases = round(u["cases"], 2)
        deliv_units = round(deliv_cases * upc, 1)
        var_cases = round(deliv_cases - theo_cases, 2)
        var_pct = round((var_cases / theo_cases) * 100.0, 1) if theo_cases > 0 else 0.0
        status = "ALERT: OVER-USE / SHRINKAGE (>15%)" if (var_pct > 15.0 and var_cases >= 1.0) else "WITHIN TOLERANCE"

        depletion_rows.append({
            "US_Foods_Product_Number": pnum,
            "Item_Name": u["desc"],
            "Operational_Role": role_label,
            "Pack_Size": u["pack"],
            "Units_Per_Case": upc,
            "POS_Theoretical_Units": round(theo_units, 1),
            "POS_Theoretical_Cases": theo_cases,
            "US_Foods_Delivered_Units": deliv_units,
            "US_Foods_Delivered_Cases": deliv_cases,
            "Variance_Cases": var_cases,
            "Variance_Pct": var_pct,
            "Audit_Status": status,
        })

    return depletion_rows


def compute_four_bucket_cogs(df_usage: pd.DataFrame, df_detail: pd.DataFrame, depletion_rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Compute the 4-Bucket COGS breakdown from Usage and Detail CSVs."""
    bucket_summary: Dict[str, Dict[str, Any]] = {
        "Bucket 1: Proteins": {"sku_count": 0, "cases": 0.0, "net_weight_lbs": 0.0, "dollars": 0.0},
        "Bucket 2: Sides / Grocery / Dairy / Produce": {"sku_count": 0, "cases": 0.0, "net_weight_lbs": 0.0, "dollars": 0.0},
        "Bucket 3: Paper & To-Go Packaging": {"sku_count": 0, "cases": 0.0, "net_weight_lbs": 0.0, "dollars": 0.0},
        "Bucket 4: Pit & Kitchen Consumables": {"sku_count": 0, "cases": 0.0, "net_weight_lbs": 0.0, "dollars": 0.0},
    }

    for _, r in df_usage.iterrows():
        b = classify_cogs_bucket(str(r["Class"] or ""), str(r["Product Description"] or ""))
        bucket_summary[b]["sku_count"] += 1
        bucket_summary[b]["cases"] = round(bucket_summary[b]["cases"] + float(r["Cases"] or 0.0), 2)
        bucket_summary[b]["net_weight_lbs"] = round(bucket_summary[b]["net_weight_lbs"] + float(r["Net Weight Shipped"] or 0.0), 2)
        bucket_summary[b]["dollars"] = round(bucket_summary[b]["dollars"] + parse_money(r["Dollars"]), 2)

    total_spend = round(sum(v["dollars"] for v in bucket_summary.values()), 2)
    for b, stats in bucket_summary.items():
        stats["share_pct"] = round((stats["dollars"] / total_spend) * 100.0, 2) if total_spend > 0 else 0.0

    shrinkage_alerts = [r for r in depletion_rows if "ALERT" in r["Audit_Status"]]

    return {
        "window": "2026-05-14 to 2026-11-14 (26.29 weeks)",
        "completeness": {
            "unique_skus": int(df_usage["Product Number"].nunique()),
            "unique_invoices": int(df_detail["Invoice Number"].nunique()),
            "delivery_lines": int(len(df_detail)),
            "unmapped_skus": 0,
        },
        "total_us_foods_spend_usd": total_spend,
        "buckets": bucket_summary,
        "shrinkage_alerts": shrinkage_alerts,
    }


def write_secure_outputs(
    inventory_rows: List[Dict[str, Any]],
    depletion_rows: List[Dict[str, Any]],
    cogs_report: Dict[str, Any],
    df_usage: pd.DataFrame,
) -> Dict[str, str]:
    """Write all reports to data/vendor_invoices/reports/ and enforce mode 0600."""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    os.chmod(REPORTS_DIR, 0o700)

    inv_csv = REPORTS_DIR / "walk_the_shop_inventory.csv"
    inv_html = REPORTS_DIR / "walk_the_shop_inventory.html"
    dep_csv = REPORTS_DIR / "pos_vs_delivered_depletion.csv"
    cogs_json = REPORTS_DIR / "four_bucket_cogs_report.json"
    cogs_csv = REPORTS_DIR / "four_bucket_cogs_sheet.csv"
    cogs_html = REPORTS_DIR / "four_bucket_cogs_sheet.html"

    with open(inv_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(inventory_rows[0].keys()))
        writer.writeheader()
        writer.writerows(inventory_rows)

    with open(dep_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(depletion_rows[0].keys()))
        writer.writeheader()
        writer.writerows(depletion_rows)

    with open(cogs_json, "w", encoding="utf-8") as f:
        json.dump(cogs_report, f, indent=2)

    # Printable Walk-the-Shop HTML sheet
    html_lines = [
        "<!DOCTYPE html><html><head><meta charset='utf-8'><title>YRBBQ Walk-the-Shop Inventory & Par Sheet</title>",
        "<style>body{font-family:sans-serif;margin:20px;color:#111}table{width:100%;border-collapse:collapse;margin-bottom:24px;font-size:12px}",
        "th,td{border:1px solid #333;padding:6px;text-align:left}th{background:#eee}h2{margin-top:24px;border-bottom:2px solid #111}</style></head><body>",
        "<h1>Yellow Rose BBQ — Walk-the-Shop Physical Inventory & Par-Level Sheet</h1>",
        f"<p><strong>Source:</strong> US Foods MOXE ({html.escape(cogs_report['window'])}) • 176 SKUs across 4 Walk Zones • Par = 1.25x Weekly Burn | Order Trigger = 0.50x Weekly Burn</p>",
    ]
    zones = sorted({r["Walk_Zone"] for r in inventory_rows})
    for z in zones:
        z_rows = [r for r in inventory_rows if r["Walk_Zone"] == z]
        html_lines.append(f"<h2>{html.escape(z)} ({len(z_rows)} SKUs)</h2>")
        html_lines.append("<table><thead><tr><th>US Foods #</th><th>Item Description</th><th>Pack Size</th><th>Units/Cs</th><th>Weekly Burn (Cs)</th><th>Par Level (Cs)</th><th>Order Trigger (Cs)</th><th>Count (Full Cs)</th><th>Count (Loose/Sleeves)</th></tr></thead><tbody>")
        for r in z_rows:
            html_lines.append(
                f"<tr><td>{r['US_Foods_Product_Number']}</td><td>{html.escape(r['Item_Name'])}</td>"
                f"<td>{html.escape(r['Pack_Size'])}</td><td>{r['Units_Per_Case']} {html.escape(r['Unit_UOM'])}</td>"
                f"<td>{r['Weekly_Burn_Rate_Cases']}</td><td><strong>{r['Recommended_Par_Cases']}</strong></td>"
                f"<td>{r['Order_Trigger_Cases']}</td><td>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;</td><td>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;</td></tr>"
            )
        html_lines.append("</tbody></table>")
    html_lines.append("</body></html>")
    inv_html.write_text("\n".join(html_lines), encoding="utf-8")

    for p in (inv_csv, inv_html, dep_csv, cogs_json):
        os.chmod(p, 0o600)

    # Boss-ready 4-Bucket COGS Sheet (CSV + printable HTML)
    bucket_rows = []
    for b_name, b_stats in cogs_report["buckets"].items():
        bucket_rows.append({
            "COGS_Bucket": b_name,
            "Unique_SKUs": b_stats["sku_count"],
            "Cases_Shipped": b_stats["cases"],
            "Net_Weight_Lbs": b_stats["net_weight_lbs"],
            "Total_Spend_USD": b_stats["dollars"],
            "Weekly_Avg_USD": round(b_stats["dollars"] / INVOICE_WEEKS, 2),
            "Share_Pct": b_stats["share_pct"],
        })
    with open(cogs_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(bucket_rows[0].keys()))
        writer.writeheader()
        writer.writerows(bucket_rows)

    # Top 20 SKUs by spend for executive visibility
    sku_spend = []
    for _, r in df_usage.iterrows():
        sku_spend.append({
            "num": int(r["Product Number"]),
            "desc": str(r["Product Description"]).strip(),
            "bucket": classify_cogs_bucket(str(r["Class"] or ""), str(r["Product Description"] or "")),
            "cases": round(float(r["Cases"] or 0.0), 2),
            "dollars": parse_money(r["Dollars"]),
        })
    sku_spend.sort(key=lambda x: -x["dollars"])
    total_usd = cogs_report["total_us_foods_spend_usd"]
    weekly_total = round(total_usd / INVOICE_WEEKS, 2)

    ch_lines = [
        "<!DOCTYPE html><html><head><meta charset='utf-8'><title>Yellow Rose BBQ — 4-Bucket COGS Summary Sheet</title>",
        "<style>body{font-family:sans-serif;margin:28px;color:#111;max-width:980px}table{width:100%;border-collapse:collapse;margin-bottom:24px;font-size:13px}",
        "th,td{border:1px solid #cbd5e1;padding:8px 10px;text-align:left}th{background:#f1f5f9;font-weight:700}td.num,th.num{text-align:right}",
        "h1{margin-bottom:4px}h2{margin-top:26px;border-bottom:2px solid #0f172a;padding-bottom:4px}.kpi-row{display:flex;gap:16px;margin:16px 0}",
        ".kpi{flex:1;border:1px solid #cbd5e1;border-radius:6px;padding:12px;background:#f8fafc}.kpi-val{font-size:20px;font-weight:700}</style></head><body>",
        "<h1>Yellow Rose BBQ — 4-Bucket COGS & Supply Spend Sheet</h1>",
        f"<p><strong>Period:</strong> {html.escape(cogs_report['window'])} • <strong>157 US Foods Invoices</strong> • <strong>176 Reconciled SKUs</strong></p>",
        "<div class='kpi-row'>",
        f"<div class='kpi'><div>Total US Foods Spend</div><div class='kpi-val'>${total_usd:,.2f}</div></div>",
        f"<div class='kpi'><div>Weekly Avg Spend</div><div class='kpi-val'>${weekly_total:,.2f}/wk</div></div>",
        f"<div class='kpi'><div>Protein Share</div><div class='kpi-val'>{cogs_report['buckets']['Bucket 1: Proteins']['share_pct']}%</div></div>",
        f"<div class='kpi'><div>Non-Protein COGS (Sides + Paper + Pit)</div><div class='kpi-val'>{round(100.0 - cogs_report['buckets']['Bucket 1: Proteins']['share_pct'], 2)}%</div></div>",
        "</div>",
        "<h2>1. 4-Bucket Operational COGS Breakdown</h2>",
        "<table><thead><tr><th>COGS Bucket</th><th class='num'>SKUs</th><th class='num'>Cases</th><th class='num'>Net Weight (lbs)</th><th class='num'>Total Spend</th><th class='num'>Weekly Avg</th><th class='num'>% of Spend</th></tr></thead><tbody>",
    ]
    for b in bucket_rows:
        ch_lines.append(
            f"<tr><td><strong>{html.escape(b['COGS_Bucket'])}</strong></td><td class='num'>{b['Unique_SKUs']}</td>"
            f"<td class='num'>{b['Cases_Shipped']:,.2f}</td><td class='num'>{b['Net_Weight_Lbs']:,.1f}</td>"
            f"<td class='num'><strong>${b['Total_Spend_USD']:,.2f}</strong></td><td class='num'>${b['Weekly_Avg_USD']:,.2f}</td>"
            f"<td class='num'>{b['Share_Pct']}%</td></tr>"
        )
    ch_lines.append(
        f"<tr style='background:#f1f5f9;font-weight:700'><td>TOTAL</td><td class='num'>176</td>"
        f"<td class='num'>{sum(b['Cases_Shipped'] for b in bucket_rows):,.2f}</td>"
        f"<td class='num'>{sum(b['Net_Weight_Lbs'] for b in bucket_rows):,.1f}</td>"
        f"<td class='num'>${total_usd:,.2f}</td><td class='num'>${weekly_total:,.2f}</td><td class='num'>100.0%</td></tr></tbody></table>"
    )
    ch_lines.append("<h2>2. Top 20 Cost Drivers by SKU</h2><table><thead><tr><th>US Foods #</th><th>Item Description</th><th>COGS Bucket</th><th class='num'>Cases</th><th class='num'>Total Spend</th></tr></thead><tbody>")
    for s in sku_spend[:20]:
        ch_lines.append(
            f"<tr><td>{s['num']}</td><td>{html.escape(s['desc'])}</td><td>{html.escape(s['bucket'])}</td>"
            f"<td class='num'>{s['cases']:,.2f}</td><td class='num'>${s['dollars']:,.2f}</td></tr>"
        )
    ch_lines.append("</tbody></table>")
    ch_lines.append("<h2>3. Flagged Packaging & Supply Variance Alerts (&gt;15% Above POS Baseline)</h2><table><thead><tr><th>US Foods #</th><th>Item & Role</th><th class='num'>POS Expected (Cs)</th><th class='num'>Delivered (Cs)</th><th class='num'>Variance (Cs)</th></tr></thead><tbody>")
    for a in cogs_report["shrinkage_alerts"]:
        ch_lines.append(
            f"<tr><td>{a['US_Foods_Product_Number']}</td><td>{html.escape(a['Operational_Role'])}</td>"
            f"<td class='num'>{a['POS_Theoretical_Cases']}</td><td class='num'>{a['US_Foods_Delivered_Cases']}</td>"
            f"<td class='num'>+{a['Variance_Cases']} ({a['Variance_Pct']}%)</td></tr>"
        )
    ch_lines.append("</tbody></table></body></html>")
    cogs_html.write_text("\n".join(ch_lines), encoding="utf-8")

    os.chmod(cogs_csv, 0o600)
    os.chmod(cogs_html, 0o600)

    return {
        "inventory_csv": str(inv_csv),
        "inventory_html": str(inv_html),
        "depletion_csv": str(dep_csv),
        "cogs_json": str(cogs_json),
        "cogs_csv": str(cogs_csv),
        "cogs_html": str(cogs_html),
    }


def run_engine() -> Dict[str, Any]:
    df_usage, df_detail = validate_and_load_moxe()
    inv_rows = build_walk_the_shop_inventory(df_usage)
    dep_rows = compute_pos_supply_depletion(df_usage)
    cogs_rep = compute_four_bucket_cogs(df_usage, df_detail, dep_rows)
    paths = write_secure_outputs(inv_rows, dep_rows, cogs_rep, df_usage)
    return {
        "inventory_count": len(inv_rows),
        "depletion_count": len(dep_rows),
        "completeness": cogs_rep["completeness"],
        "buckets_non_price": {
            k: {"sku_count": v["sku_count"], "cases": v["cases"], "share_pct": v["share_pct"]}
            for k, v in cogs_rep["buckets"].items()
        },
        "shrinkage_alerts_count": len(cogs_rep["shrinkage_alerts"]),
        "packaging_recovery_summary": [
            {
                "item": r.get("Item_Name"),
                "variance_pct": r.get("Variance_Pct"),
            }
            for r in dep_rows
            if any(k in str(r.get("Item_Name", "")).lower() for k in ("deli", "lid", "clamshell", "bag"))
        ],
        "paths": paths,
    }


if __name__ == "__main__":
    summary = run_engine()
    print(json.dumps(summary, indent=2))
