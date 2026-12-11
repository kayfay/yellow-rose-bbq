#!/usr/bin/env python3
"""
Yellow Rose BBQ — Gemini Notebook / NotebookLM Master Data & COGS Compiler
==========================================================================
Compiles all operational, financial, COGS, US Foods invoice, Clover POS,
recipe formulation, menu engineering, predictive dashboard, and screenshot
data into:

  1. data/reports/YRBBQ_Gemini_Notebook_Master_Data.xlsx (26-Tab Master Excel Workbook)
  2. data/reports/YRBBQ_Gemini_Notebook_Knowledge_Base.md (Structured Markdown Knowledge Base)
  3. data/reports/YRBBQ_Gemini_Notebook_Knowledge_Base.pdf (Complete Multi-Page PDF w/ Embedded Dashboard Screenshots)

All outputs are stored under `data/reports/` with mode `0600` (and synced to
`data/vendor_invoices/reports/`), ensuring zero leakage to the public GitHub Pages SPA.
"""

from __future__ import annotations

import base64
import csv
import html
import json
import os
import re
import sqlite3
import subprocess
import sys
import zipfile
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Tuple

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from clover_api.analytics.unit_conversions import UNIT_CONVERSIONS
from scripts.generate_boss_master_exports import (
    _load_merged_menu_cogs,
    _plain_pack_size,
    _plain_uom,
    build_executive_profit_analytics,
    build_unit_economics,
    write_xlsx_workbook,
)
from scripts.moxe_inventory_cogs_engine import (
    INVOICE_WEEKS,
    build_walk_the_shop_inventory,
    compute_four_bucket_cogs,
    compute_pos_supply_depletion,
    validate_and_load_moxe,
)
from scripts.recipe_cogs_engine import export_recipe_cogs_csvs

REPORTS_OUT_DIR = BASE_DIR / "data" / "reports"
VENDOR_REPORTS_DIR = BASE_DIR / "data" / "vendor_invoices" / "reports"

OUT_XLSX = REPORTS_OUT_DIR / "YRBBQ_Gemini_Notebook_Master_Data.xlsx"
OUT_MD = REPORTS_OUT_DIR / "YRBBQ_Gemini_Notebook_Knowledge_Base.md"
OUT_HTML = REPORTS_OUT_DIR / "YRBBQ_Gemini_Notebook_Knowledge_Base.html"
OUT_PDF = REPORTS_OUT_DIR / "YRBBQ_Gemini_Notebook_Knowledge_Base.pdf"


def _load_json(path: Path) -> Any:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def _load_csv_dicts(path: Path) -> List[Dict[str, Any]]:
    if not path.exists():
        return []
    with open(path, "r", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def _extract_docx_paragraphs(docx_path: Path) -> List[str]:
    if not docx_path.exists():
        return []
    paras: List[str] = []
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    with zipfile.ZipFile(docx_path) as zf:
        root = ET.fromstring(zf.read("word/document.xml"))
        body = root.find("w:body", ns)
        if body is None:
            for p_el in root.iter("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}p"):
                txt = "".join(
                    t.text for t in p_el.iter("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t") if t.text
                ).strip()
                if txt:
                    paras.append(txt)
            return paras
        for child in body:
            tag = child.tag.split("}")[-1]
            if tag == "p":
                txt = "".join(
                    t.text for t in child.iter("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t") if t.text
                ).strip()
                if txt:
                    paras.append(txt)
            elif tag == "tbl":
                for tr in child.findall("w:tr", ns):
                    cells: List[str] = []
                    for tc in tr.findall("w:tc", ns):
                        c_parts = []
                        for p_el in tc.findall("w:p", ns):
                            pt = "".join(
                                t.text for t in p_el.iter("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t") if t.text
                            ).strip()
                            if pt:
                                c_parts.append(pt)
                        cells.append(" / ".join(c_parts))
                    if any(cells):
                        paras.append(" | ".join(cells))
    return paras


def _extract_sausage_formulations() -> List[List[Any]]:
    """Extract all 10 custom 50-lb sausage recipes from modules/recipes/sausage_calc.js + Floor Audit v3 (~60 lb stuffed)."""
    js_path = BASE_DIR / "modules" / "recipes" / "sausage_calc.js"
    rows: List[List[Any]] = []
    if not js_path.exists():
        return rows
    node_code = f"""
const fs = require('fs');
const vm = require('vm');
const code = fs.readFileSync({json.dumps(str(js_path))}, 'utf8');
// Extract const RECIPES = {{ ... }};
const startIdx = code.indexOf('const RECIPES = {{');
const endIdx = code.indexOf('function formatCups');
const slice = code.slice(startIdx, endIdx) + '; global.OUT = RECIPES;';
const ctx = {{ global: {{}} }};
vm.createContext(ctx);
vm.runInContext(slice, ctx);
console.log(JSON.stringify(ctx.global.OUT));
"""
    try:
        out = subprocess.check_output(["node", "-e", node_code], text=True)
        recipes = json.loads(out)
        for r_id, r in recipes.items():
            base_lbs = 50.0
            add_in = float(r.get("stuffedAddInLbs", 10.0))
            stuffed_lbs = max(60.0, round(base_lbs + add_in, 1))
            est_links = f"~{round(stuffed_lbs * 3.0) - 2} net (unverified; 1-3 blowouts)"
            steps = r.get("customSteps", {})
            step_str = (
                "Floor v3: ~60 lb stuffed batch w/ spices, milk & water; dried overnight 2 stacks high in flat plastic rectangular lugs (32-35mm hog casing; 1-3 blowouts) | "
                + " | ".join(f"Step {k}: {v}" for k, v in steps.items())
            )
            for ing in r.get("ingredients", []):
                rows.append([
                    r_id,
                    r.get("name", ""),
                    r.get("menuSource", ""),
                    r.get("description", ""),
                    base_lbs,
                    stuffed_lbs,
                    est_links,
                    ing.get("label", ""),
                    ing.get("amount", 0),
                    ing.get("unit", ""),
                    ing.get("gramEq", ""),
                    ing.get("desc", ""),
                    step_str,
                ])
    except Exception as exc:
        print(f"[WARN] Failed to parse sausage_calc.js via node: {exc}", file=sys.stderr)
    return rows


def _query_clover_pos_tables() -> Tuple[List[List[Any]], List[List[Any]], List[List[Any]]]:
    """Return (item_sales_rows, daily_sales_rows, hourly_dow_rows) from data/clover_sales_master.db."""
    db_path = BASE_DIR / "data" / "clover_sales_master.db"
    if not db_path.exists():
        return [], [], []
    conn = sqlite3.connect(f"file:{Path(db_path).resolve()}?mode=ro", uri=True)
    cur = conn.cursor()

    # 1. All POS Items Summary
    cur.execute("""
        SELECT
            item_name,
            COUNT(DISTINCT order_id) AS orders_count,
            ROUND(SUM(CASE WHEN quantity > 100 THEN quantity/1000.0 ELSE COALESCE(quantity, 1.0) END), 2) AS total_units_sold,
            ROUND(SUM(price_usd), 2) AS total_revenue_usd,
            ROUND(AVG(price_usd), 2) AS avg_unit_price_usd,
            MIN(substr(created_time, 1, 10)) AS first_sold_date,
            MAX(substr(created_time, 1, 10)) AS last_sold_date
        FROM order_line_items
        WHERE item_name IS NOT NULL AND trim(item_name) != ''
        GROUP BY item_name
        ORDER BY total_revenue_usd DESC
    """)
    item_rows = [list(r) for r in cur.fetchall()]

    # 2. Daily Orders & Revenue Summary
    cur.execute("""
        SELECT
            substr(o.created_time, 1, 10) AS sale_date,
            COUNT(DISTINCT o.order_id) AS total_orders,
            ROUND(SUM(o.total_usd), 2) AS gross_order_sales_usd,
            ROUND(AVG(o.total_usd), 2) AS avg_ticket_usd,
            ROUND(MIN(o.total_usd), 2) AS min_ticket_usd,
            ROUND(MAX(o.total_usd), 2) AS max_ticket_usd
        FROM orders o
        WHERE o.created_time IS NOT NULL
        GROUP BY substr(o.created_time, 1, 10)
        ORDER BY sale_date DESC
    """)
    daily_orders = [list(r) for r in cur.fetchall()]

    # 3. Tender Type Breakdown
    cur.execute("""
        SELECT
            COALESCE(tender_type, 'Unknown') AS tender,
            COALESCE(result, 'SUCCESS') AS status,
            COUNT(*) AS payment_count,
            ROUND(SUM(amount_usd), 2) AS total_amount_usd,
            ROUND(AVG(amount_usd), 2) AS avg_payment_usd
        FROM payments
        GROUP BY tender_type, result
        ORDER BY total_amount_usd DESC
    """)
    payment_rows = [list(r) for r in cur.fetchall()]

    conn.close()
    return item_rows, daily_orders, payment_rows


def compile_master_workbook_and_docs() -> Dict[str, Any]:
    REPORTS_OUT_DIR.mkdir(parents=True, exist_ok=True)
    VENDOR_REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    # Load MOXE & COGS engines
    df_usage, df_detail = validate_and_load_moxe()
    inv_rows = build_walk_the_shop_inventory(df_usage)
    dep_rows = compute_pos_supply_depletion(df_usage)
    cogs_rep = compute_four_bucket_cogs(df_usage, df_detail, dep_rows)
    plate_rows, components = build_unit_economics(df_usage, cogs_rep)
    menu_rows = _load_merged_menu_cogs()
    recipe_summary, recipe_detail = export_recipe_cogs_csvs()
    exec_analytics = build_executive_profit_analytics(df_usage, df_detail)

    # Load Plate Cost Explorer (from predictive page subtab #subtab-view-plate-costs)
    explorer = _load_json(BASE_DIR / "clover_api" / "analytics" / "plate_cost_explorer.json")
    full_cogs_json = _load_json(BASE_DIR / "clover_api" / "analytics" / "full_cogs.json")
    hist_json = _load_json(BASE_DIR / "clover_api" / "analytics" / "historical_payload.json")
    hourly_json = _load_json(BASE_DIR / "clover_api" / "analytics" / "hourly_actuals.json")
    brief_json = _load_json(BASE_DIR / "clover_api" / "analytics" / "daily_executive_brief.json")
    weather_json = _load_json(BASE_DIR / "clover_api" / "analytics" / "weather_payload.json")
    event_json = _load_json(BASE_DIR / "clover_api" / "analytics" / "event_payload.json")
    cal_events = _load_json(BASE_DIR / "clover_api" / "analytics" / "calendar_events.json")
    reconcil_json = _load_json(BASE_DIR / "data" / "reports" / "reconciliation_matrix.json")

    pos_item_rows, pos_daily_rows, pos_payment_rows = _query_clover_pos_tables()

    wb_tabs: List[Tuple[str, List[str], List[List[Any]]]] = []

    # -------------------------------------------------------------------------
    # TAB 1: 00_Index_&_Overview
    # -------------------------------------------------------------------------
    tab_overview_hdr = ["Section / Tab Name", "Data Domain", "Row Count", "Description & Sample Questions the Owner Can Ask Gemini"]
    tab_overview_rows = [
        ["01_Exec_6Mo_Financial_Kpis", "Executive Summary & 4-Bucket COGS", 15, "6-month POS revenue ($385,863.09 / $455,307.24 gross), US Foods spend ($339,820.89 across 157 invoices), and 4-Bucket COGS breakdown."],
        ["02_Predictive_Page_Cat_Rollup", "sausage.allen.tools Plate & Recipe Costs Subtab", 8, "Category-by-category Base vs. Full To-Go Food Cost % rollup displayed at the top of the Plate & Recipe Costs tab."],
        ["03_Menu_137_Master_COGS", "Complete Menu COGS & Live Clover Prices", len(menu_rows), "100% of menu items (137 items) with portion specs, Base COGS $, Full To-Go COGS $, Retail & Live Clover POS Price $, Food Cost %, and Left After Cost $."],
        ["04_Plate_Line_Item_BOM", "Line-by-Line Plate & To-Go Packaging BOM", 480, "Every single ingredient, bun, tortilla, pickle/onion garnish, 1.5 oz BBQ sauce cup, clamshell, foil sheet, and bag cost for all 137 menu items."],
        ["05_Recipes_34_Batch_COGS", "34 House Recipes & Sausage Batch COGS", len(recipe_summary), "Batch yield, portion count, ingredient cost math, Total Batch COGS $, Cost Per Portion $, and 1/2 Steam Pan COGS $ for all 34 Yellow Rose BBQ recipes."],
        ["06_Recipe_151_Ingredients", "151 Recipe Ingredient Cost Lines", len(recipe_detail), "Line-by-line US Foods SKU mapping, unit costs, and batch measurements across all 34 scratch recipes."],
        ["07_Handwritten_Recipes_Raw", "Original Handwritten Recipe Collection", 52, "Verbatim recipe names, ingredients/measurements, and cooking instructions from the Handwritten Recipe Collection."],
        ["08_Sausage_10_Formulations", "sausage.allen.tools 50-Lb Sausage Calculator", 100, "All 10 custom 50-lb batch sausage formulations (Classic Beef, Jalapeño Cheddar, Mild, Elote, Salsa Verde, Sweet Bacon, Garlic Parm, Farmhouse Cabbage, Garlic Birria, Mexican Chorizo)."],
        ["09_Meat_Yields_&_Conversions", "Culinary Yields, Case Specs & Trim Recovery", 20, "Canonical raw-to-cooked yields (Brisket 35% / 5.75 lbs cooked per packer, Pork Butt 44%, Spare Ribs 60%, Turkey 70% / 3.0 lbs cooked per breast) + 6-month empirical vs. target reconciliation."],
        ["10_Plate_Combo_Scenarios", "Dine-In vs. To-Go Plate Unit Economics", len(plate_rows) + len(components), "Full 4-Bucket breakdown (Protein + Sides + Packaging + Drink + Pit Overhead) for core dine-in and carryout combos."],
        ["11_Menu_Engineering_Matrix", "Stars, Workhorses, Hidden Gems & Price Tuning", len(exec_analytics.get("menu_matrix", [])) + len(exec_analytics.get("price_tuning", [])), "90-day Clover POS sales volume joined with live food cost % and What-If price tuning scenarios (+$29k-$40k annualized profit gain)."],
        ["12_Walk_The_Shop_176_SKUs", "Physical Inventory Par & Reorder Guide", len(inv_rows), "All 176 US Foods SKUs organized by 4 Walk Zones (Walk-In Cooler, Freezer, Dry Storage, Paper Rack) with Weekly Burn, 1.25x Par Level, and 0.50x Order Trigger."],
        ["13_POS_vs_Delivered_Audit", "Theoretical POS vs. Delivered Supply Audit", len(dep_rows), "Cross-audit of 33,070+ POS line items against delivered US Foods cases for 17 core packaging and pit consumable SKUs."],
        ["14_USFoods_Price_Creep", "Vendor Price Drift & 26-Week Protein Volume", len(exec_analytics.get("price_creep", [])) + len(exec_analytics.get("protein_depletion", [])), "May-to-November US Foods invoice price changes and 26-week delivered meat weights/cases."],
        ["15_USFoods_176_SKU_Summary", "Complete US Foods Product Usage Summary", len(df_usage), "All 176 unique products ordered from US Foods (Customer #91714857) with pack sizes, total cases, net weight lbs, avg $/case, avg $/lb, and total spend."],
        ["16_USFoods_Invoice_History", "US Foods Invoice Header History", 157, "Invoice-by-invoice summary across all 157 US Foods invoices (Invoice #, Date, Cases, Weight, Total Spend $)."],
        ["17_USFoods_3060_Delivery_Lines", "All 3,060 US Foods Delivery Line Items", len(df_detail), "Complete line-by-line invoice detail dataset (3,060 delivery lines from May 2026 to Nov 2026) with SKU, Pack, Cases Shipped, Net Weight, Unit Price, and Extended Price."],
        ["18_Clover_POS_131_Items", "Clover POS Itemized Sales Ranking", len(pos_item_rows), "All 131 distinct ringable items in Clover POS ranked by total revenue, with order count, units sold, avg price, and active date range."],
        ["19_Clover_POS_Daily_Sales", "Daily Clover Sales, Meat Prep & COGS History", len(hist_json.get("historical_records", [])), "Day-by-day Clover POS revenue, order counts, actual & predicted meat prep (Brisket, Pork, Ribs, Dino Ribs, Sausage, Turkey, Tacos, Rosebuds), and daily COGS %."],
        ["20_Clover_Hourly_Sales_82d", "Hour-by-Hour Clover POS Sales (82+ Days)", len(hourly_json.get("days", {})), "24-hour Eastern Time sales and order buckets for every captured service day plus weekday hourly baselines."],
        ["21_Full_COGS_Daily_Tracker", "Daily Meat vs. Full COGS Tracker", len(full_cogs_json.get("daily", {})), "Daily decomposition of Gross Sales into Meat Cost $, Bakery Cost $, Sides Cost $, Packaging Cost $, and Full COGS %."],
        ["22_Staff_Shift_&_Ops_Rules", "Staff Roster, Shift Handoffs & Pit Rules", 35, "Smoker crew (Trevor 2:30 AM, Max 8:00 AM, The Boss), Kitchen line (Jake, Nick 7:00 PM bus handoff, Freddy), Expo (Elly, Alyssa, Stan), and Allen (Sausage & Rosebuds)."],
        ["23_Weather_Events_&_Glossary", "Weather Impact, Stadium Events & 13 Glossary Terms", 55, "Jacksonville weather revenue multipliers, 33 calendar/stadium events, 10 Pitmaster Watchlist Tips, and 13 Smokehouse Glossary definitions."],
        ["24_Packaging_&_SOP_Manuals", "Packaging Cost Matrix, MOXE SOP & Floor Audit v3", 95, "Full structured content from the 4 operational Word manuals (including yellow-rose-bbq-floor-investigation-guide-v3.docx)."],
        ["25_Screenshots_&_Files_Index", "Visual Dashboard Gallery & Repository File Map", 40, "Catalog of all 15 dashboard screenshots (desktop & mobile views of sausage.allen.tools) and every data file in the repository."],
        ["26_Floor_Audit_v3_Synthesis", "Floor Investigation v3 Ground-Truth & Owner Decisions", 28, "Station-by-station synthesis of yellow-rose-bbq-floor-investigation-guide-v3.docx + House Sausage Batch addendum (~60 lb stuffed, 1–3 blowouts), scale weights, Rosebud single-bite economics, 8-oz side cups, and Owner-Approved Prices."],
    ]
    wb_tabs.append(("00_Index_&_Overview", tab_overview_hdr, tab_overview_rows))

    # -------------------------------------------------------------------------
    # TAB 2: 01_Exec_6Mo_Financial_Kpis
    # -------------------------------------------------------------------------
    s1_hdr = ["Category / Metric", "Unique_SKUs", "Cases_Shipped", "Net_Weight_Lbs", "Total_Spend_Or_Rev_USD", "Weekly_Avg_USD", "Share_Pct", "Notes"]
    s1_rows: List[List[Any]] = [
        ["Clover POS Itemized Sales (16.71 wks: Jul 21 - Nov 15, 2026)", 131, 0, 0, 385863.09, 23085.83, 100.0, "8,560 orders / 35,895 line items (Avg Ticket $45.08)"],
        ["Clover POS Total Master DB Orders (Through Nov 23, 2026)", 131, 0, 0, 455307.24, 24800.00, 100.0, "9,252 total orders / 38,586 line items / 11,188 payments"],
        ["Normalized 26.3-Week Revenue Pace", 131, 0, 0, 607157.22, 23085.83, 100.0, "Scaled to match 26.3-week US Foods procurement window"],
        ["Total US Foods Procurement (26.3 wks: May 15 - Nov 15, 2026)", 176, round(sum(st["cases"] for st in cogs_rep["buckets"].values()), 2), round(sum(st["net_weight_lbs"] for st in cogs_rep["buckets"].values()), 1), cogs_rep["total_us_foods_spend_usd"], round(cogs_rep["total_us_foods_spend_usd"] / INVOICE_WEEKS, 2), 100.0, "157 US Foods invoices / 3,060 delivery lines (56.0% of normalized sales)"],
    ]
    for b, st in cogs_rep["buckets"].items():
        s1_rows.append([
            b,
            st["sku_count"],
            st["cases"],
            st["net_weight_lbs"],
            st["dollars"],
            round(st["dollars"] / INVOICE_WEEKS, 2),
            st["share_pct"],
            "US Foods 4-Bucket COGS Classification",
        ])
    # Add weekday baselines
    for dow_row in [
        ("Typical Tuesday Sales & Pit Staging", 0, 0, 0, 3327.57, 3570.94, 0.0, "Stage ~8 Brisket Packers (1.6 cs), ~5 Pork Butts (1.2 cs), ~13 Rib Racks (2.2 cs)"),
        ("Typical Wednesday Sales & Pit Staging", 0, 0, 0, 2930.45, 3449.48, 0.0, "Stage ~8 Brisket Packers (1.6 cs), ~5 Pork Butts (1.2 cs), ~13 Rib Racks (2.2 cs)"),
        ("Typical Thursday Sales & Pit Staging", 0, 0, 0, 3793.67, 4008.66, 0.0, "Stage ~9 Brisket Packers (1.8 cs), ~5 Pork Butts (1.2 cs), ~15 Rib Racks (2.5 cs)"),
        ("Typical Friday Sales & Pit Staging", 0, 0, 0, 5199.52, 5530.40, 0.0, "Stage ~13 Brisket Packers (2.6 cs), ~7 Pork Butts (1.8 cs), ~21 Rib Racks (3.5 cs)"),
        ("Typical Saturday Sales & Pit Staging", 0, 0, 0, 6531.12, 5741.65, 0.0, "Stage ~13 Brisket Packers (2.6 cs), ~8 Pork Butts (2.0 cs), ~22 Rib Racks (3.7 cs)"),
        ("Typical Sunday Sales & Pit Staging", 0, 0, 0, 4262.36, 4415.58, 0.0, "Stage ~10 Brisket Packers (2.0 cs), ~6 Pork Butts (1.5 cs), ~17 Rib Racks (2.8 cs)"),
        ("Monday (Closed)", 0, 0, 0, 0.00, 0.00, 0.0, "Shop Closed — Pit Cold, Firebox Maintenance & Day 1 Sausage Cure"),
    ]:
        s1_rows.append(list(dow_row))
    wb_tabs.append(("01_Exec_6Mo_Financial_Kpis", s1_hdr, s1_rows))

    # -------------------------------------------------------------------------
    # TAB 3: 02_Predictive_Page_Cat_Rollup (from sausage.allen.tools Plate & Recipe Costs subtab)
    # -------------------------------------------------------------------------
    cat_rollup = explorer.get("category_rollup", [])
    s2_hdr = [
        "Menu_Category",
        "Item_Count",
        "Avg_Menu_Price_USD",
        "Avg_Base_Food_Cost_USD",
        "Avg_Base_Food_Cost_Pct",
        "Avg_ToGo_&_Garnish_AddOn_USD",
        "Avg_Full_ToGo_Cost_USD",
        "Avg_Full_ToGo_Cost_Pct",
        "ToGo_Packaging_Lift_Pct",
        "Cost_Health_Status",
    ]
    s2_rows = [
        [
            c.get("category", ""),
            c.get("item_count", 0),
            c.get("avg_retail_usd", 0.0),
            c.get("avg_base_cost_usd", 0.0),
            c.get("avg_base_cost_pct", 0.0),
            c.get("avg_addon_usd", 0.0),
            c.get("avg_full_cost_usd", 0.0),
            c.get("avg_full_cost_pct", 0.0),
            c.get("togo_lift_pct", 0.0),
            c.get("status_label", ""),
        ]
        for c in cat_rollup
    ]
    wb_tabs.append(("02_Predictive_Page_Cat_Rollup", s2_hdr, s2_rows))

    # -------------------------------------------------------------------------
    # TAB 4: 03_Menu_137_Master_COGS (Merged Base COGS + Full To-Go Explorer + Live Clover Price)
    # -------------------------------------------------------------------------
    explorer_by_name = {m["name"]: m for m in explorer.get("menu_items", [])}
    s3_hdr = [
        "Category",
        "Menu_Item",
        "Clover_POS_Item_Name",
        "Portion_Specification",
        "Wholesale_Component_Math",
        "Model_Retail_Price_USD",
        "Clover_Live_POS_Price_USD",
        "Base_Portion_COGS_USD",
        "Base_Food_Cost_Pct",
        "Veggies_Bakery_AddOn_USD",
        "Sauce_Cup_AddOn_USD",
        "ToGo_Packaging_AddOn_USD",
        "Total_ToGo_AddOn_USD",
        "Full_ToGo_COGS_USD",
        "Full_ToGo_Food_Cost_Pct",
        "Left_After_Full_Cost_USD",
        "Base_Gross_Profit_USD",
        "Profitability_Tier",
        "Operational_Guidance",
    ]
    s3_rows: List[List[Any]] = []
    for m in menu_rows:
        ex = explorer_by_name.get(m["Menu Item"], {})
        s3_rows.append([
            m["Category"],
            m["Menu Item"],
            m["Clover POS Item Name"],
            m["Portion Specification"],
            m["Wholesale Component Math"],
            m["Retail Price ($)"],
            m["Clover Live Price ($)"],
            m["Portion COGS ($)"],
            ex.get("base_cost_pct", m["Food Cost %"]),
            ex.get("veggies_bakery_addon_usd", 0.0),
            ex.get("sauce_addon_usd", 0.0),
            ex.get("packaging_addon_usd", 0.0),
            ex.get("addon_total_usd", 0.0),
            ex.get("full_cost_usd", m["Portion COGS ($)"]),
            ex.get("full_cost_pct", m["Food Cost %"]),
            ex.get("left_after_cost_usd", m["Gross Profit ($)"]),
            m["Gross Profit ($)"],
            m["Profitability Tier"],
            m["Operational Guidance"],
        ])
    wb_tabs.append(("03_Menu_137_Master_COGS", s3_hdr, s3_rows))

    # -------------------------------------------------------------------------
    # TAB 5: 04_Plate_Line_Item_BOM (All line-by-line BOM rows from plate_cost_explorer.json)
    # -------------------------------------------------------------------------
    s4_hdr = [
        "Item_ID",
        "Category",
        "Menu_Item",
        "Retail_Price_USD",
        "Full_ToGo_Cost_USD",
        "Full_ToGo_Cost_Pct",
        "Left_After_Cost_USD",
        "BOM_Line_Type",
        "Component_Or_Packaging_Item",
        "Qty_Or_Unit",
        "Component_Cost_USD",
        "Cost_Notes",
    ]
    s4_rows: List[List[Any]] = []
    for m in explorer.get("menu_items", []):
        for ln in m.get("lines", []):
            s4_rows.append([
                m.get("id", ""),
                m.get("category", ""),
                m.get("name", ""),
                m.get("retail_usd", 0.0),
                m.get("full_cost_usd", 0.0),
                m.get("full_cost_pct", 0.0),
                m.get("left_after_cost_usd", 0.0),
                ln.get("type", ""),
                ln.get("item", ""),
                ln.get("qty", ""),
                ln.get("cost_usd", 0.0),
                ln.get("note", ""),
            ])
    wb_tabs.append(("04_Plate_Line_Item_BOM", s4_hdr, s4_rows))

    # -------------------------------------------------------------------------
    # TAB 6: 05_Recipes_34_Batch_COGS
    # -------------------------------------------------------------------------
    if recipe_summary:
        s5_hdr = list(recipe_summary[0].keys())
        s5_rows = [[r[k] for k in s5_hdr] for r in recipe_summary]
        wb_tabs.append(("05_Recipes_34_Batch_COGS", s5_hdr, s5_rows))

    # -------------------------------------------------------------------------
    # TAB 7: 06_Recipe_151_Ingredients
    # -------------------------------------------------------------------------
    if recipe_detail:
        s6_hdr = list(recipe_detail[0].keys())
        s6_rows = [[r[k] for k in s6_hdr] for r in recipe_detail]
        wb_tabs.append(("06_Recipe_151_Ingredients", s6_hdr, s6_rows))

    # -------------------------------------------------------------------------
    # TAB 8: 07_Handwritten_Recipes_Raw
    # -------------------------------------------------------------------------
    hw_rows = _load_csv_dicts(BASE_DIR / "data" / "Handwritten Recipe Collection Update - Table 1.csv")
    if hw_rows:
        s7_hdr = list(hw_rows[0].keys())
        s7_data = [[r.get(k, "") for k in s7_hdr] for r in hw_rows]
        wb_tabs.append(("07_Handwritten_Recipes_Raw", s7_hdr, s7_data))

    # -------------------------------------------------------------------------
    # TAB 9: 08_Sausage_10_Formulations
    # -------------------------------------------------------------------------
    s8_hdr = [
        "Recipe_ID",
        "Sausage_Name",
        "Menu_Cross_Utilization_Source",
        "Description",
        "Base_Meat_Block_Lbs",
        "Total_Stuffed_Batch_Lbs",
        "Expected_Links_At_3_Per_Lb",
        "Ingredient_Name",
        "Amount_Per_50Lb_Batch",
        "Unit",
        "Gram_Equivalent",
        "Prep_Specification",
        "Custom_Day2_Mixing_Steps",
    ]
    s8_rows = _extract_sausage_formulations()
    wb_tabs.append(("08_Sausage_10_Formulations", s8_hdr, s8_rows))

    # -------------------------------------------------------------------------
    # TAB 10: 09_Meat_Yields_&_Conversions
    # -------------------------------------------------------------------------
    yield_csv_rows = _load_csv_dicts(BASE_DIR / "data" / "yellow_rose_bbq_wholesale_yields.csv")
    s9_hdr = [
        "Record_Type",
        "Meat_Cut_Or_Category",
        "Physical_Unit_Name",
        "Units_Per_Case",
        "Raw_Lbs_Per_Unit",
        "Raw_Lbs_Per_Case",
        "Cook_Yield_Ratio",
        "Cooked_Lbs_Per_Unit",
        "6Mo_Purchased_Cases",
        "6Mo_Purchased_Pieces",
        "6Mo_Purchased_Raw_Lbs",
        "6Mo_Direct_POS_Cooked_Lbs",
        "6Mo_Repurposed_Cooked_Lbs",
        "6Mo_Total_Cooked_Accounted_Lbs",
        "Empirical_Accounted_Yield_Pct",
        "Source_&_Notes",
    ]
    s9_rows: List[List[Any]] = []
    rec_by_key = {r["protein_key"]: r for r in reconcil_json.get("protein_reconciliation", [])}
    key_map = {"brisket": "brisket", "pork_butt": "pork_butt", "ribs": "spare_ribs", "turkey": "turkey", "dino_ribs": "dino_ribs", "sausage": "sausage"}
    for m_key, spec in UNIT_CONVERSIONS.items():
        rm = rec_by_key.get(key_map.get(m_key, m_key), {})
        s9_rows.append([
            "Canonical Smokehouse Unit & 6-Mo Audit",
            m_key,
            spec.get("unit_name", ""),
            spec.get("units_per_case", ""),
            spec.get("raw_lbs_per_unit", ""),
            spec.get("lbs_per_case", ""),
            spec.get("cook_yield", ""),
            spec.get("owner_reported_cooked_lbs_per_unit", spec.get("lbs_per_unit", "")),
            rm.get("purchased_cases", ""),
            rm.get("purchased_pieces", ""),
            rm.get("purchased_raw_lbs", ""),
            rm.get("direct_pos_cooked_lbs", ""),
            rm.get("repurposed_cooked_lbs", ""),
            rm.get("total_accounted_cooked_lbs", ""),
            rm.get("empirical_accounted_yield_pct", ""),
            spec.get("source", ""),
        ])
    for yr in yield_csv_rows:
        cut_lbl = yr.get("Wholesale Item") or yr.get("Meat Cut / Ingredient", "")
        raw_cost = yr.get("US Foods Raw Contract Price") or yr.get("Raw Cost / Lb ($)", "")
        est_yield = yr.get("Estimated Cooked Yield") or yr.get("Net Cooked Yield %", "")
        eff_cost = yr.get("Effective Cost (Cooked / Portion)") or yr.get("Effective Cooked Cost / Lb ($)", "")
        notes_txt = yr.get("Yield & Shrinkage Notes") or yr.get("Operational Notes", "")
        s9_rows.append([
            "Wholesale & Floor v3 Calibrated Yield",
            cut_lbl,
            raw_cost,
            "",
            "",
            "",
            est_yield,
            eff_cost,
            "",
            "",
            "",
            "",
            "",
            "",
            "",
            notes_txt,
        ])
    floor_v3_yield_rows = [
        ["Floor Audit v3 Ground-Truth (2026-11-30)", "pork_butt_floor_v3", "Bone-In Pork Butt (Floor Walk)", 4, 5.0, 20.0, 0.60, 3.0, "", "", "", "", "", "", "60.0% usable (~30% cook loss)", "Floor v3: Out of 5 lb raw butt crew pulls ~3.0 lbs usable pork (vs 44% model spec)"],
        ["Floor Audit v3 Ground-Truth (2026-11-30)", "brisket_floor_v3", "Whole Packer Brisket (Floor Walk)", 5, 19.0, 82.0, 0.342, 6.5, "", "", "", "", "", "", "~30% trim loss / ~40% post-trim", "Floor v3: 19 lb packer -> 5–6 lb trim scrap (~30%), post-trim 8–10 lb -> 6–7 lbs (6.5 avg) cooked"],
        ["Floor Audit v3 Ground-Truth (2026-11-30)", "ribs_floor_v3", "Pork Sparerib Slab (Floor Walk)", 6, 5.0, 33.6, 0.60, 3.0, "", "", "", "", "", "", "10–12 clean bones/slab", "Floor v3: 10–12 sellable bones per slab after skirt & brisket-bone trim (~$1.09/bone avg)"],
        ["Floor Audit v3 Ground-Truth (2026-11-30)", "turkey_floor_v3", "Skin-On Turkey Breast (Floor Walk)", 4, 4.5, 20.0, 0.778, 3.5, "", "", "", "", "", "", "77.8% butter-bath yield", "Floor v3: 4.5 lb raw roast -> 3.5 lb cooked in butter bath (up from 70% baseline)"],
        ["Floor Audit v3 Ground-Truth (2026-11-30)", "sausage_floor_v3", "House Sausage Batch (50 lb Meat Block)", "", 60.0, "", 0.85, 51.0, "", "", "", "", "", "", "1–3 casing blowouts / batch", "Floor v3 + Owner Note: ~60 lbs stuffed w/ spices, dry milk & water; dried overnight 2 stacks high in flat plastic rectangular lugs (32–35mm casing); link count unverified ([not sure] links)"],
        ["Floor Audit v3 Ground-Truth (2026-11-30)", "dino_rib_floor_v3", "Beef Dino Rib (1 Large Bone Chuck Plate)", 12, 4.0, 48.0, "", 1.25, "", "", "", "", "", "", "1 large bone (~0.5 lb bone)", "Floor v3: Sold as 1 giant beef rib bone (~1.0–1.5 lb plate total wt; NOT 3-bone short ribs; cook shrink scale check pending)"],
    ]
    s9_rows.extend(floor_v3_yield_rows)
    wb_tabs.append(("09_Meat_Yields_&_Conversions", s9_hdr, s9_rows))

    # -------------------------------------------------------------------------
    # TAB 11: 10_Plate_Combo_Scenarios
    # -------------------------------------------------------------------------
    s10_hdr = [
        "Row_Type",
        "Menu_Combo_Or_Component",
        "Menu_Price_USD",
        "Protein_Cost_USD",
        "Sides_Cost_USD",
        "Packaging_Cost_USD",
        "Drink_Cost_USD",
        "Pit_Overhead_USD",
        "Total_4Bucket_COGS_USD",
        "COGS_Pct",
        "Gross_Profit_USD",
        "Gross_Margin_Pct",
        "US_Foods_Anchor_&_Notes",
    ]
    s10_rows: List[List[Any]] = []
    for r in plate_rows:
        s10_rows.append([
            "Complete Plate Scenario",
            r["Menu_Combo"],
            r["Menu_Price_USD"],
            r["Protein_Cost_USD"],
            r["Sides_Cost_USD"],
            r["Packaging_Cost_USD"],
            r["Drink_Cost_USD"],
            r["Pit_Overhead_USD"],
            r["Total_4Bucket_COGS_USD"],
            r["COGS_Pct"],
            r["Gross_Profit_USD"],
            r["Gross_Margin_Pct"],
            "Full 4-Bucket Plate + Sides + Drink Economics",
        ])
    for c in components:
        s10_rows.append([
            "Component Cost Basis",
            c["Component"],
            0.0,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0,
            c["Unit_Cost_USD"],
            0.0,
            0.0,
            0.0,
            f"{c['US_Foods_Anchor']} — {c['Notes']}",
        ])
    wb_tabs.append(("10_Plate_Combo_Scenarios", s10_hdr, s10_rows))

    # -------------------------------------------------------------------------
    # TAB 12: 11_Menu_Engineering_Matrix
    # -------------------------------------------------------------------------
    s11_hdr = [
        "Analysis_Type",
        "Quadrant_Or_Action",
        "Clover_POS_Item",
        "Units_Sold_90d",
        "Current_Live_Price_USD",
        "Portion_COGS_USD",
        "Current_Food_Cost_Pct",
        "Profit_Per_Order_USD",
        "Gross_Profit_90d_USD",
        "Target_Tuned_Price_USD",
        "Target_Food_Cost_Pct",
        "Projected_90d_Gain_USD",
        "Projected_Annual_Gain_USD",
    ]
    s11_rows: List[List[Any]] = []
    for m in exec_analytics.get("menu_matrix", []):
        s11_rows.append([
            "Menu Engineering Matrix",
            m["Quadrant"],
            m["Clover_Item"],
            m["Sold_90d"],
            m["Live_Price_USD"],
            m["Portion_COGS_USD"],
            m["Live_FC_Pct"],
            m["Profit_Per_Order_USD"],
            m["Gross_Profit_90d_USD"],
            m["Live_Price_USD"],
            m["Live_FC_Pct"],
            0.0,
            0.0,
        ])
    for p in exec_analytics.get("price_tuning", []):
        s11_rows.append([
            "What-If Price Tuning Scenario",
            "High-Volume Margin Squeeze Fix",
            p["Item"],
            p["Units_90d"],
            p["Current_Price_USD"],
            round(p["Current_Price_USD"] * p["Current_FC_Pct"] / 100.0, 2),
            p["Current_FC_Pct"],
            0.0,
            0.0,
            p["Target_Price_USD"],
            p["Target_FC_Pct"],
            p["Gain_90d_USD"],
            p["Annual_Gain_USD"],
        ])
    for a in exec_analytics.get("ticket_attachments", []):
        s11_rows.append([
            "Ticket Attachment Rate",
            f"{a['Attachment_Pct']}% Attachment Across {a['Total_Orders']} Orders",
            a["Category"],
            a["Orders_Attached"],
            0.0,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0,
        ])
    wb_tabs.append(("11_Menu_Engineering_Matrix", s11_hdr, s11_rows))

    # -------------------------------------------------------------------------
    # TAB 13: 12_Walk_The_Shop_176_SKUs
    # -------------------------------------------------------------------------
    # Build SKU spend lookup from df_usage
    sku_spend: Dict[int, Dict[str, float]] = {}
    for _, r in df_usage.iterrows():
        pnum = int(r["Product Number"])
        cs = float(r["Cases"] or 0.0)
        wt = float(r["Net Weight Shipped"] or 0.0)
        tot = float(str(r.get("Dollars", r.get("Total Dollars", "0")) or "0").replace("$", "").replace(",", ""))
        sku_spend[pnum] = {
            "cases": cs,
            "weight_lbs": wt,
            "dollars": tot,
            "avg_cs": round(tot / cs, 2) if cs > 0 else 0.0,
            "avg_lb": round(tot / wt, 2) if wt > 0 else 0.0,
        }
    s12_hdr = list(inv_rows[0].keys()) + ["Plain_English_Pack_Size", "Avg_Price_Per_Case_USD", "Avg_Price_Per_Lb_USD", "Total_Spend_26W_USD"]
    s12_rows = [
        [r[k] for k in inv_rows[0].keys()] + [
            _plain_pack_size(r["Pack_Size"]),
            sku_spend.get(r["US_Foods_Product_Number"], {}).get("avg_cs", 0.0),
            sku_spend.get(r["US_Foods_Product_Number"], {}).get("avg_lb", 0.0),
            sku_spend.get(r["US_Foods_Product_Number"], {}).get("dollars", 0.0),
        ]
        for r in inv_rows
    ]
    wb_tabs.append(("12_Walk_The_Shop_176_SKUs", s12_hdr, s12_rows))

    # -------------------------------------------------------------------------
    # TAB 14: 13_POS_vs_Delivered_Audit
    # -------------------------------------------------------------------------
    s13_hdr = list(dep_rows[0].keys())
    s13_rows = [[r[k] for k in s13_hdr] for r in dep_rows]
    wb_tabs.append(("13_POS_vs_Delivered_Audit", s13_hdr, s13_rows))

    # -------------------------------------------------------------------------
    # TAB 15: 14_USFoods_Price_Creep
    # -------------------------------------------------------------------------
    v_proc = _load_json(BASE_DIR / "data" / "reports" / "vendor_procurement_summary.json")
    s14_hdr = [
        "Section",
        "US_Foods_Product_Number",
        "Item_Description",
        "Pack_Size",
        "Deliveries_Or_Cases_26W",
        "Net_Weight_Lbs_26W",
        "First_Unit_Price_USD",
        "Latest_Unit_Price_USD",
        "Price_Change_USD",
        "Price_Drift_Pct",
        "Min_Max_Swing_Pct",
        "Total_Spend_26W_USD",
    ]
    s14_rows: List[List[Any]] = []
    for d in exec_analytics.get("protein_depletion", []):
        s14_rows.append([
            "26-Week Protein & Key Volume",
            "",
            d["Category"],
            f"{d['Weekly_Cases']} cs/wk ({d['Weekly_Lbs']} lbs/wk)",
            d["Delivered_Cases_26W"],
            d["Delivered_Lbs_26W"],
            0.0,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0,
        ])
    for pc in v_proc.get("top_price_trajectories", []):
        s14_rows.append([
            "6-Month Invoice Unit Price Trajectory",
            pc.get("product_number", ""),
            pc.get("description", ""),
            pc.get("pack_size", ""),
            0,
            0.0,
            pc.get("first_unit_price", 0.0),
            pc.get("last_unit_price", 0.0),
            pc.get("abs_change_usd", 0.0),
            pc.get("pct_change", 0.0),
            0.0,
            pc.get("total_spend_usd", 0.0),
        ])
    for c in exec_analytics.get("price_creep", []):
        s14_rows.append([
            "Early vs. Recent Quartile Price Creep Watchdog",
            c["US_Foods_Num"],
            c["Item_Description"],
            "",
            c["Deliveries"],
            0.0,
            0.0,
            0.0,
            0.0,
            c["Drift_Pct"],
            c["Swing_Pct"],
            0.0,
        ])
    wb_tabs.append(("14_USFoods_Price_Creep", s14_hdr, s14_rows))

    # -------------------------------------------------------------------------
    # TAB 16: 15_USFoods_176_SKU_Summary
    # -------------------------------------------------------------------------
    s15_hdr = [
        "Product_Number",
        "Product_Description",
        "Brand",
        "US_Foods_Pack_Code",
        "Plain_English_Pack_Size",
        "Class_Description",
        "Category_Description",
        "Group_Description",
        "Cases_Shipped_26W",
        "Net_Weight_Shipped_Lbs",
        "Avg_Price_Per_Case_USD",
        "Avg_Price_Per_Lb_USD",
        "Total_Spend_USD",
    ]
    s15_rows: List[List[Any]] = []
    for _, r in df_usage.iterrows():
        pnum = int(r["Product Number"])
        sp = sku_spend.get(pnum, {})
        s15_rows.append([
            pnum,
            str(r.get("Product Description", "")).strip(),
            str(r.get("Brand", "")).strip(),
            str(r.get("Pack", "")).strip(),
            _plain_pack_size(r.get("Pack", "")),
            str(r.get("Class Description", "")).strip(),
            str(r.get("Category Description", "")).strip(),
            str(r.get("Group Description", "")).strip(),
            sp.get("cases", 0.0),
            sp.get("weight_lbs", 0.0),
            sp.get("avg_cs", 0.0),
            sp.get("avg_lb", 0.0),
            sp.get("dollars", 0.0),
        ])
    s15_rows.sort(key=lambda x: -float(x[-1] or 0.0))
    wb_tabs.append(("15_USFoods_176_SKU_Summary", s15_hdr, s15_rows))

    # -------------------------------------------------------------------------
    # TAB 17: 16_USFoods_Invoice_History (All 157 Unique Invoices aggregated from Detail Data)
    # -------------------------------------------------------------------------
    dfd = df_detail.copy()
    dfd["ext_usd"] = pd.to_numeric(
        dfd["Extended Price"].fillna("0").astype(str).str.replace("$", "", regex=False).str.replace(",", "", regex=False),
        errors="coerce",
    ).fillna(0.0)
    dfd["cs_num"] = pd.to_numeric(dfd["Cases Shipped"], errors="coerce").fillna(0.0)
    dfd["wt_num"] = pd.to_numeric(dfd["Net Weight Shipped"], errors="coerce").fillna(0.0)

    s16_hdr = [
        "Invoice_Number",
        "Invoice_Date",
        "Ship_Date",
        "Order_Number",
        "Transaction_Type",
        "Unique_SKUs_On_Invoice",
        "Line_Items_Count",
        "Total_Cases_Shipped",
        "Total_Net_Weight_Lbs",
        "Invoice_Total_Spend_USD",
    ]
    s16_rows: List[List[Any]] = []
    for inv_num, grp in dfd.groupby("Invoice Number"):
        first = grp.iloc[0]
        s16_rows.append([
            str(inv_num),
            str(first.get("Invoice Date", "")),
            str(first.get("Ship Date", "")),
            str(first.get("Order Number", "")),
            str(first.get("Trans. Type", "")),
            int(grp["Product Number"].nunique()),
            int(len(grp)),
            round(float(grp["cs_num"].sum()), 2),
            round(float(grp["wt_num"].sum()), 2),
            round(float(grp["ext_usd"].sum()), 2),
        ])
    def _iso_invoice_date(raw_date: Any) -> str:
        s = str(raw_date or "").strip()
        for fmt in ("%m/%d/%Y", "%Y-%m-%d", "%m/%d/%y"):
            try:
                return datetime.strptime(s, fmt).strftime("%Y-%m-%d")
            except ValueError:
                continue
        return s

    s16_rows.sort(key=lambda x: (_iso_invoice_date(x[1]), str(x[0])), reverse=True)
    wb_tabs.append(("16_USFoods_Invoice_History", s16_hdr, s16_rows))

    # -------------------------------------------------------------------------
    # TAB 18: 17_USFoods_3060_Delivery_Lines (All 3,060 delivery lines!)
    # -------------------------------------------------------------------------
    s17_hdr = [
        "Invoice_Date",
        "Invoice_Number",
        "Order_Number",
        "Product_Number",
        "Product_Description",
        "Brand",
        "Pack_Code",
        "Plain_English_Pack",
        "Category_Description",
        "Group_Description",
        "Cases_Ordered",
        "Cases_Shipped",
        "Pricing_UOM",
        "Catch_Weight_Ind",
        "Net_Weight_Shipped_Lbs",
        "Unit_Price_USD",
        "Extended_Price_USD",
    ]
    s17_rows: List[List[Any]] = []
    for _, r in dfd.iterrows():
        up_val = pd.to_numeric(
            str(r.get("Units Price", "0")).replace("$", "").replace(",", ""), errors="coerce"
        )
        s17_rows.append([
            str(r.get("Invoice Date", "")),
            str(r.get("Invoice Number", "")),
            str(r.get("Order Number", "")),
            str(r.get("Product Number", "")).strip() if pd.notna(r.get("Product Number")) else "",
            str(r.get("Product Description", "")).strip(),
            str(r.get("Brand", "")).strip(),
            str(r.get("Pack", "")).strip(),
            _plain_pack_size(r.get("Pack", "")),
            str(r.get("Category Description", "")).strip(),
            str(r.get("Group Description", "")).strip(),
            float(r.get("Cases Ordered") or 0.0) if pd.notna(r.get("Cases Ordered")) else 0.0,
            float(r["cs_num"]),
            str(r.get("Pricing UOM", "")).strip(),
            str(r.get("Catch Weight Ind", "")).strip(),
            round(float(r["wt_num"]), 2),
            round(float(up_val), 4) if pd.notna(up_val) else 0.0,
            round(float(r["ext_usd"]), 2),
        ])
    wb_tabs.append(("17_USFoods_3060_Delivery_Lines", s17_hdr, s17_rows))

    # -------------------------------------------------------------------------
    # TAB 19: 18_Clover_POS_131_Items
    # -------------------------------------------------------------------------
    s18_hdr = [
        "Clover_POS_Item_Name",
        "Distinct_Orders_Count",
        "Total_Units_Sold",
        "Total_Item_Revenue_USD",
        "Avg_Realized_Unit_Price_USD",
        "First_Sold_Date",
        "Last_Sold_Date",
    ]
    wb_tabs.append(("18_Clover_POS_131_Items", s18_hdr, pos_item_rows))

    # -------------------------------------------------------------------------
    # TAB 20: 19_Clover_POS_Daily_Sales (Merged POS daily orders + historical_payload meat & COGS)
    # -------------------------------------------------------------------------
    pos_daily_by_date = {r[0]: r for r in pos_daily_rows}
    s19_hdr = [
        "Date",
        "Day_Name",
        "Data_Type",
        "POS_Orders_Count",
        "POS_Avg_Ticket_USD",
        "Actual_POS_Revenue_USD",
        "Predicted_Revenue_USD",
        "Estimated_Meat_COGS_USD",
        "Estimated_Meat_Cost_Pct",
        "Actual_Brisket_Raw_Lbs",
        "Actual_Brisket_Cooked_Lbs",
        "Predicted_Brisket_Raw_Lbs",
        "Predicted_Brisket_Cooked_Lbs",
        "Actual_Pork_Butt_Raw_Lbs",
        "Actual_Pork_Cooked_Lbs",
        "Predicted_Pork_Raw_Lbs",
        "Predicted_Pork_Cooked_Lbs",
        "Actual_Spare_Ribs_Racks",
        "Predicted_Spare_Ribs_Racks",
        "Actual_Beef_Dino_Ribs",
        "Predicted_Beef_Dino_Ribs",
        "Actual_Sausage_Lbs",
        "Actual_Sausage_Links",
        "Predicted_Sausage_Lbs",
        "Predicted_Sausage_Links",
        "Actual_Turkey_Cooked_Lbs",
        "Predicted_Turkey_Cooked_Lbs",
        "Actual_Tacos_Sold",
        "Predicted_Tacos_Sold",
        "Actual_Rosebuds_Sold",
        "Predicted_Rosebuds_Sold",
    ]
    s19_rows: List[List[Any]] = []
    seen_dates = set()
    for rec in hist_json.get("historical_records", []):
        dt = rec.get("date", "")
        seen_dates.add(dt)
        p_row = pos_daily_by_date.get(dt, [dt, 0, 0.0, 0.0, 0.0, 0.0])
        s19_rows.append([
            dt,
            rec.get("day_name", ""),
            rec.get("data_type", ""),
            p_row[1],
            p_row[3],
            rec.get("actual_revenue", p_row[2]),
            rec.get("predicted_revenue", 0.0),
            rec.get("estimated_cogs_usd", 0.0),
            rec.get("estimated_food_cost_pct") or 0.0,
            rec.get("actual_brisket_raw_lbs", 0.0),
            rec.get("actual_brisket_cooked_lbs", 0.0),
            rec.get("predicted_brisket_raw_lbs", 0.0),
            rec.get("predicted_brisket_cooked_lbs", 0.0),
            rec.get("actual_pork_shoulder_raw_lbs", 0.0),
            rec.get("actual_pork_cooked_lbs", 0.0),
            rec.get("predicted_pork_raw_lbs", 0.0),
            rec.get("predicted_pork_cooked_lbs", 0.0),
            rec.get("actual_pork_ribs_racks", 0.0),
            rec.get("predicted_pork_ribs_racks", 0.0),
            rec.get("actual_beef_dino_ribs", 0.0),
            rec.get("predicted_beef_dino_ribs", 0.0),
            rec.get("actual_sausage_lbs", 0.0),
            rec.get("actual_sausage_links", 0.0),
            rec.get("predicted_sausage_lbs", 0.0),
            rec.get("predicted_sausage_links", 0.0),
            rec.get("actual_turkey_cooked_lbs", 0.0),
            rec.get("predicted_turkey_cooked_lbs", 0.0),
            rec.get("actual_tacos_sold", 0.0),
            rec.get("predicted_tacos_sold", 0.0),
            rec.get("actual_rosebuds_sold", 0.0),
            rec.get("predicted_rosebuds_sold", 0.0),
        ])
    for dt, p_row in pos_daily_by_date.items():
        if dt not in seen_dates:
            s19_rows.append([
                dt, "", "pos_master_db", p_row[1], p_row[3], p_row[2],
                0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
                0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0
            ])
    s19_rows.sort(key=lambda x: str(x[0]), reverse=True)
    wb_tabs.append(("19_Clover_POS_Daily_Sales", s19_hdr, s19_rows))

    # -------------------------------------------------------------------------
    # TAB 21: 20_Clover_Hourly_Sales_82d
    # -------------------------------------------------------------------------
    active_hours = list(range(10, 23))  # 10 AM to 10 PM EST
    hour_labels = [
        f"{12 if h % 12 == 0 else h % 12}:00 {'AM' if h < 12 else 'PM'} EST"
        for h in active_hours
    ]
    s20_hdr = ["Date", "Day_Of_Week", "Total_Day_Sales_USD", "Total_Day_Orders", "Peak_Hour_EST", "Peak_Hour_Sales_USD"] + [
        f"Sales_{lbl}" for lbl in hour_labels
    ]
    s20_rows: List[List[Any]] = []
    days_dict = hourly_json.get("days", {})
    for dt in sorted(days_dict.keys(), reverse=True):
        d_obj = days_dict[dt]
        buckets = {int(b["hour"]): b for b in d_obj.get("buckets", [])}
        tot_s = round(sum(float(b.get("sales_usd", b.get("sales", 0.0))) for b in buckets.values()), 2)
        tot_o = sum(int(b.get("orders", 0)) for b in buckets.values())
        peak_h = max(buckets.values(), key=lambda b: float(b.get("sales_usd", b.get("sales", 0.0))), default={"hour": 12, "sales_usd": 0.0})
        ph_int = int(peak_h.get("hour", 12))
        ph_lbl = f"{12 if ph_int % 12 == 0 else ph_int % 12}:00 {'AM' if ph_int < 12 else 'PM'} EST"
        try:
            dow_str = datetime.strptime(dt, "%Y-%m-%d").strftime("%a")
        except ValueError:
            dow_str = ""
        row_vals = [dt, dow_str, tot_s, tot_o, ph_lbl, round(float(peak_h.get("sales_usd", peak_h.get("sales", 0.0))), 2)]
        for h in active_hours:
            b_h = buckets.get(h, {})
            row_vals.append(round(float(b_h.get("sales_usd", b_h.get("sales", 0.0))), 2))
        s20_rows.append(row_vals)
    wb_tabs.append(("20_Clover_Hourly_Sales_82d", s20_hdr, s20_rows))

    # -------------------------------------------------------------------------
    # TAB 22: 21_Full_COGS_Daily_Tracker
    # -------------------------------------------------------------------------
    s21_hdr = [
        "Date",
        "Day_Name",
        "Service_Status",
        "Gross_Revenue_USD",
        "Meat_Cost_USD",
        "Bakery_Cost_USD",
        "Sides_Cost_USD",
        "Packaging_&_Sauces_Cost_USD",
        "Non_Meat_Total_Cost_USD",
        "Total_Full_COGS_USD",
        "Meat_Only_Cost_Pct",
        "Full_COGS_Pct",
        "Pacing_Band",
        "Pacing_Label",
    ]
    s21_rows: List[List[Any]] = []
    for dt in sorted(full_cogs_json.get("daily", {}).keys(), reverse=True):
        fc = full_cogs_json["daily"][dt]
        s21_rows.append([
            fc.get("date", dt),
            fc.get("day_name", ""),
            fc.get("status", ""),
            fc.get("gross_revenue", 0.0),
            fc.get("meat_cost", 0.0),
            fc.get("bakery_cost", 0.0),
            fc.get("sides_cost", 0.0),
            fc.get("packaging_cost", 0.0),
            fc.get("non_meat_cost", 0.0),
            fc.get("total_cogs", 0.0),
            fc.get("meat_cost_pct") or 0.0,
            fc.get("cogs_pct") or 0.0,
            fc.get("pacing_band", ""),
            fc.get("pacing_label", ""),
        ])
    for t_row in pos_payment_rows:
        s21_rows.append([
            "POS Tender Summary",
            t_row[0],
            t_row[1],
            t_row[3],
            0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
            f"{t_row[2]} payments",
            f"Avg Payment: ${t_row[4]}",
        ])
    wb_tabs.append(("21_Full_COGS_Daily_Tracker", s21_hdr, s21_rows))

    # -------------------------------------------------------------------------
    # TAB 23: 22_Staff_Shift_&_Ops_Rules
    # -------------------------------------------------------------------------
    s22_hdr = ["Category", "Staff_Or_Parameter", "Role_Or_Station", "Schedule_Or_Spec", "Detailed_Operational_Responsibilities_&_Handoffs"]
    s22_rows = [
        ["1. Smoker & Pit Crew", "Trevor", "Overnight & Morning Pitmaster", "2:00 AM – 3:00 AM Arrival", "Starts pit fires, checks overnight oak coal bed, trims briskets (<18% trim loss), rubs and seasons all meats, loads big (14 briskets) and small (10 briskets) pits. Pulls resting meats for morning transition."],
        ["1. Smoker & Pit Crew", "Max", "Day Pitmaster", "8:00 AM – 6:00 PM", "Takes over active pit management from Trevor. Controls smoker airflow dampers, spritzing, foil/peach paper wraps, internal probe monitoring, and meat transfers into 140°F–150°F holding cabinets."],
        ["1. Smoker & Pit Crew", "The Boss (Owner)", "Pit Relief & Supervisor", "As needed / ~5:00 PM – 6:00 PM", "Steps in to relieve pit staff early. Handles late-afternoon firebox management and shuts down pit coals around 6:00 PM as cooking wraps up."],
        ["2. Kitchen Chefs & Line", "Jake", "Kitchen Opener / Chef", "8:30 AM – ~5:00–7:00 PM", "Opens kitchen line every morning at 8:30 AM sharp. Leads morning hot prep, scratch recipe batches, hot line setup, and service execution before evening handoff."],
        ["2. Kitchen Chefs & Line", "Nick", "Night Chef", "2:00 PM – ~7:00 PM Sharp", "Works afternoon/night kitchen station prep. CRITICAL HANDOFF: Departs at ~7:00 PM sharp to catch the bus home. Evening dinner rush coverage transitions to Freddy at 6:45 PM."],
        ["2. Kitchen Chefs & Line", "Freddy", "Kitchen Closer / Lead", "Afternoon to Close", "Covers meat slicing on the block, grill station, expo, and full kitchen closing sanitation. Strictly kitchen line (does not work smoker crew)."],
        ["3. Front of House & Expo", "Elly", "Kitchen Senior Lead / Expo Closer", "Senior Lead / Closing Expo", "Most seniority on floor; leads expo, hot sides replenishment (fries, mac & cheese), tray assembly, and closes expo station."],
        ["3. Front of House & Expo", "Alyssa", "Expo Opener", "Morning / Lunch Open", "Opens expo line at 8:30 AM alongside Jake. Manages morning sides portioning (fries, mac & cheese, 1.5 oz sauce cups), ticket board verification, and lunch counter flow."],
        ["3. Front of House & Expo", "Stan", "Expo", "Alternate Expo Shifts", "Works alternate expo shifts."],
        ["4. House Specialty & Utility", "Allen", "Sausage Artisan, Rosebuds & Kitchen Utility", "Open to Close (w/ break)", "Grinds, cures, and seasons 50 lb custom sausage batches (~60 lbs total stuffed w/ spices, dry milk & water; dried overnight 2 stacks high in flat plastic rectangular lugs; 32–35mm natural hog casings, 1–3 blowouts/batch); hand-rolls Individual Giant Rosebuds (3.5 lb warm chopped brisket [1/6 pan] + 2 lb cream cheese block + 2 whole bacon strips/pc -> 45–50 pcs busy days, 20–30 slow days); manages dish pit and prep pan rotation."],
        ["5. Smoker Equipment Specs", "Big Offset Pit + Small Pit", "Smoker Capacity", "14 Briskets (Big) + 10 Briskets (Small)", "Total single-session capacity = 24 whole brisket packers. Brisket smokes 12 hrs + 12 hr tallow rest at 145°F–150°F (~30% trim loss, 6–7 lbs cooked/packer); Pork Shoulder smokes 8 hrs (3 lbs usable / 5 lb butt); Spare Ribs smoke 4 hrs (10–12 clean bones/slab)."],
        ["6. Portion Weight Specs", "Tacos & Quesadillas", "Composite Meat Draw", "2.0 oz (Tacos) / 4.0 oz (Quesadillas)", "Crispy Quesa Tacos (Brisket [$5.50 Owner v3], Pork, Turkey, Barbacoa), Guisada Taco, Street Taco, Quesabirria = 2.0 oz cooked meat. Brisket / Turkey Quesadillas = 4.0 oz cooked meat."],
        ["6. Portion Weight Specs", "Sandwiches (Floor v3 Scale)", "Sliced & Chopped Sandwiches", "6.5 oz Brisket / 7.0 oz Pork / 6.5–7.0 oz Turkey", "Floor Audit v3 weighed specs (Owner Price $14.00): Moist/Lean/Chopped Brisket Sandwich = 6.5 oz weighed brisket on brioche. Pulled Pork = 7.0 oz target (7.5–8.0 oz hand-scoop). Smoked Turkey = 6.5–7.0 oz (2–3 slices). Two-Step = 6 oz brisket + 2 oz sausage (5–6 oz scale check)."],
        ["6. Portion Weight Specs", "Plates & Side Cups (Floor v3)", "Combo Meat & 8-Oz Side Weights", "7.2 oz (1-Meat) / 10–11 oz (2-Meat) / 8.0 oz Sides", "Floor Audit v3 scale: 1-Meat BBQ Plate = 7.2 oz meat + two 8 oz level-filled side cups. 2-Meat Plate = 5 oz Meat 1 + 5 oz Meat 2 (10–11 oz total) + two 8 oz level side cups. Meats by lb ($30 Brisket, $21 Turkey, $20 Pork) weighed 16 oz net on cellophane-tared scale."],
        ["6. Portion Weight Specs", "Rosebuds (Floor v3 Individual)", "Individual Giant Stuffed Jalapeño", "3.5 lb Brisket : 2.0 lb Cream Cheese -> 45–50 pcs", "Sold individually @ $5.00 POS (NOT 4-pack): 6\" deep 1/6 pan warm chopped brisket (3–4 lbs) + 2 lb block cream cheese + 2 whole strips bacon/pc (no toothpick) -> 45–50 pcs (Tue/Fri/Sat/Sun) or 20–30 pcs (Wed/Thu); ~7 oz reported hand-scoop/bite, 5% smoke loss, zero cheese leak, up to 4× 1.5 oz sauce cups."],
    ]
    wb_tabs.append(("22_Staff_Shift_&_Ops_Rules", s22_hdr, s22_rows))

    # -------------------------------------------------------------------------
    # TAB 24: 23_Weather_Events_&_Glossary
    # -------------------------------------------------------------------------
    s23_hdr = ["Record_Category", "Name_Or_Date", "Subcategory_Or_Impact", "Multiplier_Or_Metric", "Plain_English_Explanation_&_Pitmaster_Directive"]
    s23_rows: List[List[Any]] = []
    ws = weather_json.get("weather_stats", {})
    if ws:
        s23_rows.append([
            "Weather Impact Summary",
            "Clear / Normal Weather vs. Rain",
            f"Normal Avg: ${ws.get('normal_avg_usd', 0):,.2f}",
            f"Rain Avg: ${ws.get('rain_avg_usd', 0):,.2f}",
            "Patio seating (72°F–86°F) expands walk-in capacity +18–25%. Rain shifts orders to takeout/family packs; pre-pack +20% to-go bags and 1.5 oz sauce cups.",
        ])
    if isinstance(cal_events, list):
        for ev in cal_events:
            s23_rows.append([
                "Jacksonville Calendar / Stadium Event",
                f"{ev.get('date', '')} — {ev.get('name', ev.get('title', ''))}",
                ev.get("type", ev.get("category", "Event")),
                ev.get("multiplier", ev.get("impact_multiplier", 1.0)),
                ev.get("notes", ev.get("description", "Adjust weekend/gameday platter and rib prep.")),
            ])
    elif isinstance(cal_events, dict):
        for k, ev in cal_events.items():
            if isinstance(ev, dict):
                s23_rows.append([
                    "Jacksonville Calendar / Stadium Event",
                    f"{k} — {ev.get('name', ev.get('title', ''))}",
                    ev.get("type", "Event"),
                    ev.get("multiplier", 1.0),
                    ev.get("notes", ""),
                ])
    # Add 13 Glossary Terms & 10 Watchlist Tips
    glossary_items = [
        ("Prep Target", "Pit & Smoker", "How much cooked meat, sides and raw stock should be ready at each shift change so we don't run out or over-prep."),
        ("Average Ticket", "Volume & Math", "The average dollar amount per order: total sales divided by number of orders ($45.08 6-month average)."),
        ("Rush Signal", "Volume & Math", "How far this hour's orders are above what we usually see at this hour on this day of the week."),
        ("Meat Used Per Hour", "Pit & Smoker", "How many pounds of finished meat get carved and pulled from the 140°F holding cabinet each hour."),
        ("Cooked Yield %", "Pit & Smoker", "Sellable meat left after trimming and smoking: Brisket 35% (5.75 lbs cooked / 16.4 lb packer), Pork Butt 44%, Spare Ribs 60%, Turkey 70% (3.0 lbs cooked / breast)."),
        ("Shrinkage", "Pit & Smoker", "Weight lost during smoking as moisture cooks off and fat renders (~65% brisket, ~56% pork butt, ~40% spare ribs)."),
        ("Tallow Rest", "Pit & Smoker", "Holding finished brisket wrapped with warm beef tallow at 145°F–150°F until sliced."),
        ("Est. Meat Cost", "Profit & Costs", "What we pay US Foods for the raw meat in a menu item, adjusted for cooked yield."),
        ("Meat Cost %", "Profit & Costs", "Est. Meat Cost divided by menu price as a percentage (target 28–32%)."),
        ("Left After Meat Cost", "Profit & Costs", "Share of each sale left after paying for meat to cover crew, post oak, rent, and overhead."),
        ("Typical Day", "Volume & Math", "Median sales for that weekday across historical Clover POS service days (e.g., Typical Saturday = $6,531.12)."),
        ("Hourly Orders", "Volume & Math", "Orders or dollars coming in per hour during lunch (11:30 AM–1:30 PM EST, 40.3% of sales) and dinner (5:00 PM–7:30 PM EST, 28.5% of sales)."),
        ("Sales Trend", "Volume & Math", "How sales move with temperature, rain, or local Jacksonville stadium events across past service days."),
    ]
    for term, cat,defn in glossary_items:
        s23_rows.append(["Smokehouse Glossary (13 Terms)", term, cat, "Canonical Definition", defn])
    wb_tabs.append(("23_Weather_Events_&_Glossary", s23_hdr, s23_rows))

    # -------------------------------------------------------------------------
    # TAB 25: 24_Packaging_&_SOP_Manuals (Extracted from data/word_documents/*.docx)
    # -------------------------------------------------------------------------
    s24_hdr = ["Source_Document", "Paragraph_Order", "Manual_Text_Content"]
    s24_rows: List[List[Any]] = []
    word_dir = BASE_DIR / "data" / "word_documents"
    if word_dir.exists():
        for doc_p in sorted(word_dir.glob("*.docx")):
            for idx, p_txt in enumerate(_extract_docx_paragraphs(doc_p), 1):
                s24_rows.append([doc_p.name, idx, p_txt])
    wb_tabs.append(("24_Packaging_&_SOP_Manuals", s24_hdr, s24_rows))

    # -------------------------------------------------------------------------
    # TAB 26: 25_Screenshots_&_Files_Index
    # -------------------------------------------------------------------------
    s25_hdr = ["Asset_Category", "File_Path", "File_Size_Bytes", "Description_&_Key_Contents_For_Inquisition"]
    s25_rows: List[List[Any]] = []
    screenshot_descriptions = {
        "fix_desktop_hourly_chart.png": "Desktop view (1280px) of 24-Hour Sales Pace & Hourly Actuals vs. Typical Weekday curve (12-hour EST).",
        "fix_desktop_meat_tiles.png": "Desktop view of Pitmaster Daily Forecast meat prep tiles (Counts first: Packers, Butts, Racks, Links, Turkey Breasts, with cooked/raw lbs in parentheses).",
        "fix_desktop_slider.png": "Desktop view of Time-Travel Hourly Turnover Simulator slider & 50-lb Sausage Batch Weight slider.",
        "fix_desktop_stat_cards.png": "Desktop view of Executive Stat Strip Cards (Expected Sales, Est. Meat Cost %, Full COGS %, Left After Cost).",
        "fix_mobile_hourly_chart.png": "Mobile view (390px) of static touch-safe Hourly Sales Pace chart with Peak / Low / Now callout badges.",
        "fix_mobile_meat_tiles.png": "Mobile view (390px) of vertical stacked Meat Prep Cards with 48px+ glove-friendly tap targets.",
        "fix_mobile_slider.png": "Mobile view of touch-locked (pan-y) batch weight and time-travel sliders.",
        "fix_mobile_stat_cards.png": "Mobile view of Subtab Executive Stat Badge Strips and Roll-Up Accordion headers.",
        "v2_desktop_analytics.png": "Desktop full-page capture of Forecasting & POS Analytics dashboard on sausage.allen.tools.",
        "v2_desktop_debug_drawer.png": "Desktop capture of Design Token & Diagnostic Preview Drawer (Case/Lbs toggle, 1440px preset, Okabe-Ito colorblind simulator).",
        "v2_desktop_prep.png": "Desktop capture of 10-Recipe Sausage Calculator & Day 1 / Day 2 15-Step Production Checklist.",
        "v2_desktop_smokehouse_velocity.png": "Desktop capture of 24-Hour Sales Pace & Hourly Meat Depletion Turnover Deck.",
        "v2_mobile_analytics.png": "Mobile capture of Forecasting & Analytics view with static charts and bottom thumb navigation bar.",
        "v2_mobile_prep.png": "Mobile capture of Kitchen Sausage Calculator & glove-safe step checklist.",
        "v2_mobile_smokehouse_velocity.png": "Mobile capture of Hourly Turnover Deck and meat depletion cards.",
    }
    ss_dir = BASE_DIR / "assets" / "screenshots"
    if ss_dir.exists():
        for sp in sorted(ss_dir.glob("*.png")):
            s25_rows.append([
                "Dashboard Screenshot (sausage.allen.tools)",
                f"assets/screenshots/{sp.name}",
                sp.stat().st_size,
                screenshot_descriptions.get(sp.name, "Dashboard visual verification screenshot."),
            ])
    important_files = [
        ("Master COGS & Inventory PDF", "data/vendor_invoices/reports/YRBBQ_Complete_COGS_and_Inventory_Master_2026-11-15.pdf", "82-page Master COGS & Inventory PDF starting with Page 1 Category-by-Category Base vs. Full To-Go Food Cost Rollup."),
        ("Plate Line-Item BOM PDF", "data/vendor_invoices/reports/YRBBQ_Plate_Line_Item_BOM_and_ToGo_Packaging_2026-11-19.pdf", "Line-by-line BOM & To-Go packaging cost report for all 137 menu items and 34 house recipes."),
        ("6-Month Operational Analysis PDF", "data/reports/YRBBQ_6_Month_Operational_Analysis_2026-11-21.pdf", "6-Month Deep Operational, Yield & Procurement Analysis across 157 US Foods invoices ($339,820.89) and 8,560 Clover orders ($385,863.09)."),
        ("Clover POS Master SQLite DB", "data/clover_sales_master.db", "Complete SQLite database: 9,252 orders, 38,586 order_line_items, 11,188 payments from opening day (July 21, 2026) to present."),
        ("US Foods Detail Data CSV", "data/vendor_invoices/YRBBQ_Detail_Data_2026-11-15.csv", "3,060 line-item deliveries across 157 US Foods invoices (Customer #91714857)."),
        ("US Foods Product Usage CSV", "data/vendor_invoices/YRBBQ_Product_Usage_2026-11-15.csv", "176 unique US Foods SKUs with total cases, net weight lbs, and total spend."),
        ("Plate Cost Explorer JSON", "clover_api/analytics/plate_cost_explorer.json", "Powers the 'Plate & Recipe Costs' subtab on sausage.allen.tools (8 categories, 137 items, 34 recipes)."),
        ("Full COGS JSON", "clover_api/analytics/full_cogs.json", "Powers the adjacent Full COGS KPI card on sausage.allen.tools (Meat + Bakery + Sides + Packaging)."),
    ]
    for cat_lbl, rel_p, desc in important_files:
        fp = BASE_DIR / rel_p
        s25_rows.append([cat_lbl, rel_p, fp.stat().st_size if fp.exists() else 0, desc])
    wb_tabs.append(("25_Screenshots_&_Files_Index", s25_hdr, s25_rows))

    # -------------------------------------------------------------------------
    # TAB 27: 26_Floor_Audit_v3_Synthesis (Complete Floor Investigation Guide v3 + Sausage Addendum)
    # -------------------------------------------------------------------------
    s26_hdr = [
        "Station_&_Domain",
        "Item_Or_Process",
        "Previous_Model_Spec",
        "Actual_Kitchen_Floor_Reality_v3",
        "Financial_&_Margin_Impact",
        "Owner_Decision_Or_Action_Status",
    ]
    s26_rows: List[List[Any]] = [
        ["Station 1: Smoker & Trim", "Pork Boston Butt (Pulled Pork Yield)", "44.0% Net Yield (~56–64 oz cooked / 8–9 lb butt; $4.14/cooked lb)", "5.0 lb raw butt -> 3.0 lbs usable cooked pork (60.0% usable yield; ~30% cook loss)", "Improves cooked pork unit cost from $4.14/lb to ~$3.03–$4.17/lb", "Calibrated in COGS & Master Workbook"],
        ["Station 1: Smoker & Trim", "Whole Packer Brisket (Trim Scrap Loss)", "15.0% Trim Loss (~2.2–2.5 lbs off 15–16 lb packer)", "~30% trim loss (5–6 lbs fat/deckle off) & ~40% post-trim cook yield; 19 lb packer -> 6.5 lbs cooked (pre-trim avg 8–10 lbs noted)", "Confirms ~34.2%–36.8% net brisket yield; trim scrap feeds sausage block", "Calibrated in Yield Table"],
        ["Station 1: Smoker & Trim", "Cooked Whole Brisket (Finished Pit Yield)", "35%–40% Net Yield (5.75–6.5 lbs cooked / 16.4 lb packer)", "6 to 7 lbs cooked per finished brisket (around 8 lbs pre-slice warmer note)", "Matches 5.75–6.5 lb cooked usable range (~$12.70–$14.57/cooked lb)", "Verified Ground-Truth"],
        ["Station 1: Smoker & Trim", "Pork Spareribs (Full 5 lb Slabs)", "~12 Bones per slab ($12.00 rack COGS = $1.00/bone)", "10–12 clean sellable bones per slab after skirt & brisket-bone trim (~11 avg)", "Single rib bone COGS rises from $1.00 to ~$1.09 ($1.20 at 10 bones)", "Updated Single Bone COGS to $1.09"],
        ["Station 1: Smoker & Trim", "Turkey Breast Roast (Skin-On Boneless)", "70.0% Net Yield (3.0 lbs cooked / 4.29 lb raw; ~$5.11/cooked lb)", "4.5 lbs raw roast -> 3.5 lbs cooked in butter bath (77.8% net yield)", "Reduces cooked turkey cost by ~10% (~$4.60–$5.27/cooked lb)", "Calibrated in COGS & Yield Table"],
        ["Station 1: Smoker & Trim", "House Sausage Batch (50 lb Meat Block)", "55.5 lbs stuffed / 85% yield / ~160 links", "Total batch wt ~60 lbs when adding spices, milk powder & water; dried overnight 2 stacks high in large flat plastic rectangular lugs (32–35mm casing); 1–3 casing blowouts; actual links: [not sure]", "Confirms ~60 lb stuffed batch (~175–177 theoretical net links after 1–3 blowouts)", "Updated w/ Owner Addendum (2026-12-01)"],
        ["Station 1: Smoker & Trim", "Beef Dino Rib (1 Large Bone Chuck Plate)", "3-bone chuck flap short plate (~1.5 lbs cooked; $14.50 raw cost)", "1 LARGE BONE (we do NOT sell short ribs); plate total wt ~1.0–1.5 lbs, bone ~0.5 lb; cook shrink needs scale check", "Corrects false '3-bone short rib' label across menu & COGS sheets", "Corrected to 1-Bone Giant Beef Rib"],
        ["Station 2: Rosebud Prep", "Unit Format & Chopped Brisket Scoop", "4-Pack Bites (6.0 oz brisket = 1.5 oz/bite; $4.76 brisket cost)", "SOLD INDIVIDUALLY (NOT 4-pack)! Warm chopped brisket scooped by hand (~7 oz reported bite/scoop; batch uses one 6\" deep 1/6 pan = 3–4 lbs [~3.5 lbs] brisket)", "Re-anchors Rosebud unit economics from 4-pack to single giant stuffed jalapeño", "Updated to Individual Rosebud Spec"],
        ["Station 2: Rosebud Prep", "Cream Cheese Usage & Batch Ratio", "4.0 oz cheese/order; 60:40 ratio; 10 lb cheese block -> 40 orders (160 bites)", "Cream cheese used ONLY in Rosebuds; uses 2-LB cheese block (NOT 10 lb) w/ 3.5 lbs chopped brisket (3.5 : 2 ratio, not pre-mixed) -> yields 45–50 Rosebuds (Tue/Fri/Sat/Sun) or 20–30 (Wed/Thu)", "Batch = $83.45 / ~47.5 Rosebuds = ~$1.76 base food cost per $5.00 Rosebud (35.2% Base FC)", "Calibrated Batch & Unit Economics"],
        ["Station 2: Rosebud Prep", "Bacon Wrap & Smoke Loss", "4 strips / 4-pack ($1.20 bacon); minimal melt", "2 WHOLE strips of bacon per individual Rosebud (no toothpick); 5% pit shrink, LOW leakage (cream cheese does NOT leak out)", "2 whole bacon strips (~$0.60/pc) is a major cost driver on a $5.00 item", "Captured in Rosebud BOM"],
        ["Station 2: Rosebud Prep", "To-Go Packaging & Sauce Cups (Rosebuds)", "Small clamshell (+$0.25) + 1 sauce drizzle", "Clamshells or large/small brown paper boats + plastic fork/spoon/knife + UP TO FOUR 1.5 oz BBQ sauce cups (OG, Spicy, or Mustard)", "4 sauce cups + clamshell + cutlery adds ~$0.55–$0.75 (+11%–15% FC lift on $5 ring)", "Flagged Sauce Cup Cap Opportunity"],
        ["Station 3: Slicing Block", "Brisket Sandwich (Brioche Bun)", "7.0 oz cooked brisket ($5.56 meat + $0.35 bun = $5.91 COGS)", "6.5 oz cooked brisket (lean or moist), WEIGHED ON SCALE = Yes; Owner reported price $14.00", "Drops Base COGS to $5.51 and FC from 45.5% ($13/7oz) down to 39.4% ($14/6.5oz)", "Owner Reported Price: $14.00"],
        ["Station 3: Slicing Block", "Pulled Pork Sandwich", "8.0 oz pulled pork ($2.07 meat + $0.35 bun = $2.42 COGS)", "7.5–8.0 oz scooped by hand; Owner spec = 7.0 oz meat; Owner reported price $14.00", "At 7.0 oz & 60% butt yield, Base COGS = $2.16 (15.4% FC at $14.00 = +$11.84 GP!)", "Owner Reported Price: $14.00 (Enforce 7 oz scoop)"],
        ["Station 3: Slicing Block", "Smoked Turkey Sandwich", "5.0 oz sliced turkey ($1.60 meat + $0.35 bun = $1.95 COGS)", "6.5–7.0 oz sliced turkey (2–3 slices, thin/med); Owner reported price $14.00", "+1.75 oz portion creep above 5 oz spec, offset by 77.8% yield & $14 price ($2.29 COGS = 16.4% FC)", "Owner Reported Price: $14.00"],
        ["Station 3: Slicing Block", "Two-Step Sandwich (Brisket & Sausage)", "6.0 oz brisket + 2.0 oz sausage (8.0 oz total; $5.74 COGS)", "6 oz brisket + 2 oz sausage (5–6 oz total meat scale note)", "Healthy ~31%–38% FC depending on $15 Clover vs $18.50 target", "Verify 6+2 oz vs 5–6 oz line build"],
        ["Station 3: Slicing Block", "1-Meat BBQ Plate (w/ 2 Sides)", "6.0–8.0 oz cooked meat + two 6 oz sides ($7.55 COGS)", "7.2 oz cooked meat (brisket or pork) plated + two 8 oz level-filled side cups", "7.2 oz brisket + two 8-oz sides = $7.32 Base COGS (40.7% FC at $18 Clover)", "Pending 1-Meat Plate Price Review ($18 vs $20+)"],
        ["Station 3: Slicing Block", "2-Meat Plate Combo (w/ 2 Sides)", "12.0 oz total meat (6 oz + 6 oz; $9.55 COGS)", "5.0 oz Meat 1 + 5.0 oz Meat 2 = 10–11 oz total meat (common: Brisket + Sausage) + two 8 oz sides", "Saves 1–2 oz meat vs 12 oz model ($7.62 blended COGS = 33.1% FC at $23!), EXCEPT Double Brisket", "Add +$2.50–$3.00 Double Brisket Modifier"],
        ["Station 3: Slicing Block", "Meats by the Pound (1.0 lb Sliced)", "16.0 oz net cooked meat (0.5 oz butcher paper tare)", "Cellophane wraps scale, scale IS tared -> 16.0 oz net meat", "Zero scale-paper giveaway confirmed", "Verified Scale Discipline"],
        ["Station 3: Slicing Block", "Scratch Side Cups (8 oz Deli Cups)", "6.0 oz net weight (Mac, Charro, Rice, Elote)", "8.0 oz net weight, filled LEVEL to brim, tight lid, zero blowout", "+33.3% more side volume per cup than 6 oz model (reduces batch cup count by 25%)", "Updated All Scratch Sides to 8 oz Level Cup"],
        ["Station 4: Owner Alignment", "Brisket Sandwich POS Button", "Clover $13.00 (45.5% FC) vs Model $17.00", "Owner Decision: $14.00 (6.5 oz weighed brisket)", "+$1.00/sandwich price lift + 0.5 oz trim = +$1.40 margin gain per sandwich", "APPROVED: $14.00 — Update Clover POS"],
        ["Station 4: Owner Alignment", "Sliced Brisket (1.0 lb) POS Button", "Clover $28.50 (44.6% FC) vs Model $34.00", "Owner Decision: $30.00 / lb", "+$1.50/lb pure gross profit lift (FC improves from 44.6% to 42.3%)", "APPROVED: $30.00/lb — Update Clover POS"],
        ["Station 4: Owner Alignment", "Smoked Turkey (1.0 lb) & Pulled Pork (1.0 lb)", "Clover $19.00 Turkey / $18.00 Pork", "Owner Decision: Turkey $21.00 / lb | Pulled Pork $20.00 / lb", "+$2.00/lb pure gross profit lift on both turkey (21.9% FC) and pork (17.9% FC)", "APPROVED: $21 Turkey / $20 Pork — Update Clover"],
        ["Station 4: Owner Alignment", "Brisket Taco (Crispy Quesa Taco Brisket)", "Clover $5.00 (40.8% FC) vs Model $6.50", "Owner Decision: $5.50", "+$0.50/taco margin gain (FC improves from 40.8% down to 37.1%)", "APPROVED: $5.50 — Update Clover POS"],
        ["Station 4: Owner Alignment", "Discontinued Buttons (Brisket & Pork Belly Burnt Ends)", "Burnt Ends $11 (61.8% FC) / Pork Belly $22.50", "Confirmed: [Deactivate] — Off active menu", "Eliminates accidental 61.8% FC Burnt Ends rings on register", "CONFIRMED: Deactivate/Archive in Clover"],
        ["Station 4: Owner Alignment", "2-Meat Plate Double Brisket Modifier", "Clover $0.00 extra (54.5% FC on $23 plate)", "Decision: [Add Modifier] — Parameterized +$2.75 ($2.50–$3.00 recommended)", "Recovers $2.50–$3.00 per Double Brisket combo order", "Parameterized Model: +$2.75 ($2.50–$3.00) Clover Modifier"],
        ["Station 4: Owner Alignment", "Dipping Consommé (8 oz Cup)", "Clover $0.50 (110%–180% FC loss) vs Model $3.50", "Decision blank — pending owner sign-off", "Every $0.50 cup loses $0.05–$0.40 before labor", "PENDING DECISION: Reprice to $2.00–$3.50"],
        ["Station 4: Owner Alignment", "To-Go Packaging Cost Recovery", "$0.55–$0.70/order (~$18,000/yr; +98% clamshell shrink)", "Decision: [Roll-In / Fee] pending", "Recovers ~$18k/yr inBucket 3 paper & clamshell spend", "PENDING DECISION: Roll-In vs Carryout Fee"],
    ]
    wb_tabs.append(("26_Floor_Audit_v3_Synthesis", s26_hdr, s26_rows))

    # Write the 26-tab Excel Workbook!
    write_xlsx_workbook(wb_tabs, OUT_XLSX)

    # Also copy to data/vendor_invoices/reports/ for parity
    vendor_xlsx = VENDOR_REPORTS_DIR / OUT_XLSX.name
    vendor_xlsx.write_bytes(OUT_XLSX.read_bytes())

    # -------------------------------------------------------------------------
    # Build Companion Markdown Knowledge Base + Illustrated PDF (with Screenshots!)
    # -------------------------------------------------------------------------
    md_text = _build_knowledge_base_markdown(
        cogs_rep,
        cat_rollup,
        s3_rows,
        recipe_summary,
        s8_rows,
        s9_rows,
        plate_rows,
        exec_analytics,
        inv_rows,
        dep_rows,
        pos_item_rows,
        s22_rows,
        s24_rows,
        screenshot_descriptions,
    )
    OUT_MD.write_text(md_text, encoding="utf-8")

    html_doc = _build_illustrated_html(
        cogs_rep,
        cat_rollup,
        s3_rows,
        recipe_summary,
        s8_rows,
        s9_rows,
        plate_rows,
        exec_analytics,
        inv_rows,
        dep_rows,
        pos_item_rows,
        s22_rows,
        s24_rows,
        screenshot_descriptions,
    )
    OUT_HTML.write_text(html_doc, encoding="utf-8")

    node_pdf_script = f"""
const {{ chromium }} = require('playwright');
(async () => {{
  const browser = await chromium.launch();
  const page = await browser.newPage();
  await page.goto('file://{OUT_HTML}', {{ waitUntil: 'networkidle' }});
  await page.pdf({{
    path: '{OUT_PDF}',
    preferCSSPageSize: true,
    printBackground: true
  }});
  await browser.close();
}})();
"""
    subprocess.run(["node", "-e", node_pdf_script], cwd=str(BASE_DIR), check=True)

    # Write complete 26-tab / 5,453-row Markdown & Plain-Text versions for Gemini Notebooks / NotebookLM
    out_all_md = REPORTS_OUT_DIR / "YRBBQ_Gemini_Notebook_Complete_Data_All_26_Tabs.md"
    out_all_txt = REPORTS_OUT_DIR / "YRBBQ_Gemini_Notebook_Complete_Data_All_26_Tabs.txt"
    all_lines = [
        "# Yellow Rose BBQ — Complete Master Dataset (All 26 Tabs / 5,453 Rows)",
        "This file contains 100% of every tab and row from YRBBQ_Gemini_Notebook_Master_Data.xlsx formatted in clean Markdown tables for direct upload to Gemini Notebooks / NotebookLM.",
        "",
    ]
    for tab_idx, (tab_name, hdrs, rows) in enumerate(wb_tabs, 1):
        all_lines.append(f"## Tab {tab_idx}: {tab_name} ({len(rows)} rows)")
        clean_hdrs = [str(h).replace("|", "/") for h in hdrs]
        all_lines.append("| " + " | ".join(clean_hdrs) + " |")
        all_lines.append("|" + "|".join(["---"] * len(clean_hdrs)) + "|")
        for r in rows:
            vals = [str("" if v is None else v).replace("\n", " ").replace("\r", " ").replace("|", "/") for v in r]
            all_lines.append("| " + " | ".join(vals) + " |")
        all_lines.append("")
    all_text = "\n".join(all_lines)
    out_all_md.write_text(all_text, encoding="utf-8")
    out_all_txt.write_text(all_text, encoding="utf-8")

    for p in (OUT_XLSX, vendor_xlsx, OUT_MD, OUT_HTML, OUT_PDF, out_all_md, out_all_txt):
        if p.exists():
            os.chmod(p, 0o600)

    return {
        "xlsx_path": str(OUT_XLSX),
        "xlsx_tabs": [t[0] for t in wb_tabs],
        "xlsx_tab_count": len(wb_tabs),
        "xlsx_total_rows": sum(len(t[2]) for t in wb_tabs),
        "all_tabs_md_path": str(out_all_md),
        "all_tabs_txt_path": str(out_all_txt),
        "md_path": str(OUT_MD),
        "pdf_path": str(OUT_PDF),
    }


def _build_knowledge_base_markdown(
    cogs_rep: Dict[str, Any],
    cat_rollup: List[Dict[str, Any]],
    menu_137: List[List[Any]],
    recipe_summary: List[Dict[str, Any]],
    sausage_rows: List[List[Any]],
    yield_rows: List[List[Any]],
    plate_rows: List[Dict[str, Any]],
    exec_analytics: Dict[str, Any],
    inv_rows: List[Dict[str, Any]],
    dep_rows: List[Dict[str, Any]],
    pos_items: List[List[Any]],
    staff_rows: List[List[Any]],
    manual_rows: List[List[Any]],
    screenshot_descriptions: Dict[str, str],
) -> str:
    """Create a comprehensive Markdown reference document for Gemini Notebook / NotebookLM."""
    six_mo_md = (BASE_DIR / "data" / "reports" / "6_MONTH_OPERATIONAL_ANALYSIS.md").read_text(encoding="utf-8")
    lines = [
        "# Yellow Rose BBQ — Complete Gemini Notebook Master Knowledge Base",
        "**Compiled For:** Owner & Pitmaster Inquisition in Gemini Notebooks / NotebookLM",
        "**Sources Unified:** `sausage.allen.tools` (Predictive Dashboard, Plate & Recipe Costs Subtab, 10-Recipe Sausage Calculator), 157 US Foods Invoices (3,060 Delivery Lines, 176 SKUs, $339,820.89 spend), Clover POS Master Database (9,252 Orders, 38,586 Line Items, $455,307.24 gross sales), 137 Menu Items with Line-by-Line To-Go BOM, 34 Scratch Recipes (151 Ingredient Lines), SOP Word Manuals, and 15 Dashboard Visual Screenshots.",
        "",
        "---",
        "",
        "## Part 1: 6-Month Executive Operational, Yield & Procurement Synthesis",
        six_mo_md,
        "",
        "---",
        "",
        "## Part 2: `sausage.allen.tools` — Plate & Recipe Costs Subtab (Category Base vs. Full To-Go Rollup)",
        "*This table matches Page 1 of the Master COGS PDF and the top cards of the `Plate & Recipe Costs` subtab on the predictive page.*",
        "",
        "| Menu Category | Items | Avg Menu Price | Avg Base Food Cost ($) | Avg Base Cost % | Avg To-Go & Garnish Add-On ($) | Avg Full To-Go Cost ($) | Avg Full To-Go Cost % | Packaging Lift % | Status |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    for c in cat_rollup:
        lines.append(
            f"| **{c['category']}** | {c['item_count']} | ${c['avg_retail_usd']:.2f} | ${c['avg_base_cost_usd']:.2f} | {c['avg_base_cost_pct']:.1f}% | +${c['avg_addon_usd']:.2f} | **${c['avg_full_cost_usd']:.2f}** | **{c['avg_full_cost_pct']:.1f}%** | +{c['togo_lift_pct']:.1f}% | {c['status_label']} |"
        )

    lines.extend([
        "",
        "---",
        "",
        "## Part 3: Complete 137-Item Menu COGS, To-Go Packaging Add-Ons & Live Clover POS Prices",
        "| Category | Menu Item | Clover POS Name | Model Price | Live POS Price | Base COGS ($) | To-Go Add-On ($) | Full To-Go COGS ($) | Full Cost % | Left After Cost ($) | Tier |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|",
    ])
    for m in menu_137:
        lines.append(
            f"| {m[0]} | **{m[1]}** | {m[2]} | ${float(m[5]):.2f} | ${float(m[6]):.2f} | ${float(m[7]):.2f} | +${float(m[12]):.2f} | **${float(m[13]):.2f}** | **{m[14]}%** | **${float(m[15]):.2f}** | {m[17]} |"
        )

    lines.extend([
        "",
        "---",
        "",
        "## Part 4: 34 Scratch Recipes & House Sausage Batch COGS Breakdown",
        "| Category | Recipe Name | Batch Yield Spec | Portion Unit | Portions/Batch | Ingredient Cost Math | Total Batch COGS ($) | Cost / Portion ($) | 1/2 Steam Pan COGS ($) |",
        "|---|---|---|---|---:|---|---:|---:|---:|",
    ])
    for r in recipe_summary:
        pan = f"${float(r['Half_Steam_Pan_COGS_USD']):.2f}" if r["Half_Steam_Pan_COGS_USD"] != "N/A" else "N/A"
        lines.append(
            f"| {r['Recipe_Category']} | **{r['Recipe_Name']}** | {r['Batch_Yield_Specification']} | {r['Portion_Unit']} | {r['Portions_Per_Batch']} | {r['Ingredient_Cost_Formula']} | **${float(r['Total_Batch_COGS_USD']):.2f}** | **${float(r['Cost_Per_Portion_USD']):.2f}** | {pan} |"
        )

    lines.extend([
        "",
        "---",
        "",
        "## Part 5: `sausage.allen.tools` — All 10 Custom 50-Lb Sausage Formulations",
        "| Sausage Recipe | Menu Source | Stuffed Batch (lbs) | Expected Links (3/lb) | Ingredient | Amount per 50-lb Base | Unit | Prep Notes |",
        "|---|---|---:|---:|---|---:|---|---|",
    ])
    for sr in sausage_rows:
        lines.append(f"| **{sr[1]}** | {sr[2]} | {sr[5]} lbs | {sr[6]} links | {sr[7]} | {sr[8]} | {sr[9]} | {sr[11]} |")

    lines.extend([
        "",
        "---",
        "",
        "## Part 6: Top 50 Ringable Clover POS Items by Realized Revenue",
        "| Rank | Clover POS Item Name | Distinct Orders | Total Units Sold | Total Revenue ($) | Avg Realized Price ($) | Active Window |",
        "|---:|---|---:|---:|---:|---:|---|",
    ])
    for idx, pr in enumerate(pos_items[:50], 1):
        lines.append(f"| {idx} | **{pr[0]}** | {pr[1]:,} | {pr[2]:,.1f} | **${pr[3]:,.2f}** | ${pr[4]:,.2f} | {pr[5]} to {pr[6]} |")

    lines.extend([
        "",
        "---",
        "",
        "## Part 7: Smokehouse Staff Roster, Shift Handoffs & Portion Weights",
        "| Category | Staff / Area | Role / Station | Schedule / Spec | Responsibilities & Critical Handoffs |",
        "|---|---|---|---|---|",
    ])
    for st in staff_rows:
        lines.append(f"| {st[0]} | **{st[1]}** | {st[2]} | {st[3]} | {st[4]} |")

    lines.extend([
        "",
        "---",
        "",
        "## Part 8: Packaging Cost Matrix, MOXE SOP & Recipe Gap-Fill Manuals",
    ])
    cur_doc = ""
    for doc_name, idx, txt in manual_rows:
        if doc_name != cur_doc:
            cur_doc = doc_name
            lines.append(f"\n### Document: `{doc_name}`\n")
        lines.append(f"- {txt}")

    lines.extend([
        "",
        "---",
        "",
        "## Part 9: Dashboard Visual Gallery (`sausage.allen.tools` Screenshots Reference)",
    ])
    for fn, desc in screenshot_descriptions.items():
        lines.append(f"- **`{fn}`**: {desc}")

    return "\n".join(lines)


def _build_illustrated_html(
    cogs_rep: Dict[str, Any],
    cat_rollup: List[Dict[str, Any]],
    menu_137: List[List[Any]],
    recipe_summary: List[Dict[str, Any]],
    sausage_rows: List[List[Any]],
    yield_rows: List[List[Any]],
    plate_rows: List[Dict[str, Any]],
    exec_analytics: Dict[str, Any],
    inv_rows: List[Dict[str, Any]],
    dep_rows: List[Dict[str, Any]],
    pos_items: List[List[Any]],
    staff_rows: List[List[Any]],
    manual_rows: List[List[Any]],
    screenshot_descriptions: Dict[str, str],
) -> str:
    """Build a printable HTML report containing key tables AND embedded screenshots from sausage.allen.tools."""
    parts = [
        "<!DOCTYPE html><html><head><meta charset='utf-8'>",
        "<title>Yellow Rose BBQ — Gemini Notebook Visual & COGS Knowledge Base</title>",
        "<style>",
        "@page { size: letter landscape; margin: 0.4in; }",
        "body { font-family: 'Segoe UI', Arial, sans-serif; color: #0f172a; font-size: 9pt; line-height: 1.35; margin: 0; }",
        "h1 { font-size: 16pt; margin: 0 0 4px 0; color: #0f172a; }",
        "h2 { font-size: 12pt; margin: 14px 0 6px 0; border-bottom: 2px solid #0f172a; padding-bottom: 3px; }",
        "h3 { font-size: 10pt; margin: 10px 0 4px 0; color: #1e293b; }",
        "p.sub { color: #475569; margin: 0 0 10px 0; font-size: 8.5pt; }",
        "table { width: 100%; border-collapse: collapse; margin-bottom: 12px; font-size: 8pt; }",
        "th, td { border: 1px solid #cbd5e1; padding: 3.5px 5px; text-align: left; vertical-align: middle; }",
        "th { background: #1e293b; color: #ffffff; font-weight: 700; }",
        "tr:nth-child(even) td { background: #f8fafc; }",
        "td.num, th.num { text-align: right; font-variant-numeric: tabular-nums; }",
        ".page-break { page-break-before: always; }",
        ".ss-grid { display: table; width: 100%; table-layout: fixed; margin-bottom: 12px; }",
        ".ss-card { border: 1px solid #cbd5e1; border-radius: 6px; padding: 8px; margin-bottom: 10px; background: #f8fafc; page-break-inside: avoid; }",
        ".ss-card img { max-width: 100%; max-height: 360px; display: block; margin: 6px auto; border: 1px solid #94a3b8; border-radius: 4px; }",
        "</style></head><body>",
        "<h1>Yellow Rose BBQ — Gemini Notebook Master Knowledge Base & Visual Dashboard Compendium</h1>",
        "<p class='sub'>Complete Reference of Plate & Recipe Costs (sausage.allen.tools), 157 US Foods Invoices ($339,820.89), 9,252 Clover POS Orders ($455,307.24), 137 Menu Items, 34 Recipes, 10 Sausage Formulations, and Visual Screenshots.</p>",
        "<h2>1. Category-by-Category Base vs. Full To-Go Food Cost Rollup (sausage.allen.tools Predictive Page)</h2>",
        "<table><thead><tr><th>Menu Category</th><th class='num'>Items</th><th class='num'>Avg Menu Price</th><th class='num'>Avg Base Cost ($)</th><th class='num'>Avg Base %</th><th class='num'>Avg To-Go Add-On ($)</th><th class='num'>Avg Full To-Go Cost ($)</th><th class='num'>Avg Full To-Go %</th><th class='num'>Packaging Lift %</th><th>Health Band</th></tr></thead><tbody>",
    ]
    for c in cat_rollup:
        parts.append(
            f"<tr><td><strong>{html.escape(c['category'])}</strong></td><td class='num'>{c['item_count']}</td>"
            f"<td class='num'>${c['avg_retail_usd']:.2f}</td><td class='num'>${c['avg_base_cost_usd']:.2f}</td>"
            f"<td class='num'>{c['avg_base_cost_pct']:.1f}%</td><td class='num'>+${c['avg_addon_usd']:.2f}</td>"
            f"<td class='num'><strong>${c['avg_full_cost_usd']:.2f}</strong></td><td class='num'><strong>{c['avg_full_cost_pct']:.1f}%</strong></td>"
            f"<td class='num'>+{c['togo_lift_pct']:.1f}%</td><td>{html.escape(c['status_label'])}</td></tr>"
        )
    parts.append("</tbody></table>")

    parts.append("<h2>2. 4-Bucket US Foods Procurement & 6-Month Yield Reconciliation</h2>")
    parts.append("<table><thead><tr><th>Operational Bucket</th><th class='num'>Unique SKUs</th><th class='num'>6-Mo Cases</th><th class='num'>Net Weight (lbs)</th><th class='num'>Total Spend ($)</th><th class='num'>Weekly Avg ($)</th><th class='num'>Share %</th></tr></thead><tbody>")
    for b, st in cogs_rep["buckets"].items():
        parts.append(
            f"<tr><td><strong>{html.escape(b)}</strong></td><td class='num'>{st['sku_count']}</td>"
            f"<td class='num'>{st['cases']:,.2f}</td><td class='num'>{st['net_weight_lbs']:,.1f}</td>"
            f"<td class='num'><strong>${st['dollars']:,.2f}</strong></td><td class='num'>${st['dollars']/INVOICE_WEEKS:,.2f}</td>"
            f"<td class='num'>{st['share_pct']}%</td></tr>"
        )
    parts.append("</tbody></table>")

    parts.append("<div class='page-break'></div>")
    parts.append("<h2>3. Complete 137-Item Menu COGS, To-Go Packaging Add-Ons & Live Clover POS Prices</h2>")
    parts.append("<table><thead><tr><th>Category</th><th>Menu Item</th><th>Clover POS Name</th><th class='num'>Model Price</th><th class='num'>Live Price</th><th class='num'>Base COGS</th><th class='num'>To-Go Add-On</th><th class='num'>Full To-Go COGS</th><th class='num'>Full Cost %</th><th class='num'>Left After Cost</th><th>Tier</th></tr></thead><tbody>")
    for m in menu_137:
        parts.append(
            f"<tr><td>{html.escape(str(m[0]))}</td><td><strong>{html.escape(str(m[1]))}</strong></td>"
            f"<td>{html.escape(str(m[2]))}</td><td class='num'>${float(m[5]):.2f}</td><td class='num'>${float(m[6]):.2f}</td>"
            f"<td class='num'>${float(m[7]):.2f}</td><td class='num'>+${float(m[12]):.2f}</td>"
            f"<td class='num'><strong>${float(m[13]):.2f}</strong></td><td class='num'><strong>{html.escape(str(m[14]))}%</strong></td>"
            f"<td class='num'><strong>${float(m[15]):.2f}</strong></td><td>{html.escape(str(m[17]))}</td></tr>"
        )
    parts.append("</tbody></table>")

    parts.append("<div class='page-break'></div>")
    parts.append("<h2>4. 34 Scratch Recipes & House Sausage Batch COGS Breakdown</h2>")
    parts.append("<table><thead><tr><th>Category</th><th>Recipe Name</th><th>Batch Yield</th><th>Portion Unit</th><th class='num'>Portions</th><th>Ingredient Cost Formula</th><th class='num'>Batch COGS</th><th class='num'>Cost/Portion</th><th class='num'>1/2 Pan COGS</th></tr></thead><tbody>")
    for r in recipe_summary:
        pan = f"${float(r['Half_Steam_Pan_COGS_USD']):.2f}" if r["Half_Steam_Pan_COGS_USD"] != "N/A" else "N/A"
        parts.append(
            f"<tr><td>{html.escape(r['Recipe_Category'])}</td><td><strong>{html.escape(r['Recipe_Name'])}</strong></td>"
            f"<td>{html.escape(r['Batch_Yield_Specification'])}</td><td>{html.escape(r['Portion_Unit'])}</td>"
            f"<td class='num'>{r['Portions_Per_Batch']}</td><td>{html.escape(r['Ingredient_Cost_Formula'])}</td>"
            f"<td class='num'><strong>${float(r['Total_Batch_COGS_USD']):.2f}</strong></td>"
            f"<td class='num'><strong>${float(r['Cost_Per_Portion_USD']):.2f}</strong></td><td class='num'>{pan}</td></tr>"
        )
    parts.append("</tbody></table>")

    parts.append("<div class='page-break'></div>")
    parts.append("<h2>5. Visual Dashboard Screenshots Gallery (sausage.allen.tools)</h2>")
    parts.append("<p class='sub'>Embedded visual snapshots of the live Predictive Forecasting Dashboard, Meat Prep Tiles, Hourly Pace Charts, and 50-Lb Sausage Calculator.</p>")
    ss_dir = BASE_DIR / "assets" / "screenshots"
    if ss_dir.exists():
        for sp in sorted(ss_dir.glob("*.png")):
            b64 = base64.b64encode(sp.read_bytes()).decode("ascii")
            desc = screenshot_descriptions.get(sp.name, "Dashboard screenshot")
            parts.append(
                f"<div class='ss-card'><h3>{html.escape(sp.name)}</h3>"
                f"<p class='sub'>{html.escape(desc)}</p>"
                f"<img src='data:image/png;base64,{b64}' alt='{html.escape(sp.name)}'/></div>"
            )

    parts.append("</body></html>")
    return "\n".join(parts)


if __name__ == "__main__":
    summary = compile_master_workbook_and_docs()
    print(json.dumps(summary, indent=2))
