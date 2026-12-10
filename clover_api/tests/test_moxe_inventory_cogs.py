import os
import stat
import unittest
from pathlib import Path

from scripts.moxe_inventory_cogs_engine import (
    USAGE_CSV,
    DETAIL_CSV,
    REPORTS_DIR,
    parse_pack_units,
    run_engine,
)


class TestMoxeInventoryCogsEngine(unittest.TestCase):
    def test_pack_size_parser_anchors(self):
        # Known US Foods pack anchors from SPEC.md & DESIGN.md
        self.assertEqual(parse_pack_units("2/250 EA")["units_per_case"], 500.0)   # #6805857 3-Lb Tray
        self.assertEqual(parse_pack_units("150 EA")["units_per_case"], 150.0)     # #1136410 3-Cmpt Clamshell
        self.assertEqual(parse_pack_units("12/60 EA")["units_per_case"], 720.0)   # #8438826 24-Oz PET Cup
        self.assertEqual(parse_pack_units("4/250 EA")["units_per_case"], 1000.0)  # #4577810 XL Nitrile Gloves
        self.assertEqual(parse_pack_units("10/50 EA")["units_per_case"], 500.0)   # #9823631 8-Oz Deli Cup
        self.assertEqual(parse_pack_units("24/250 EA")["units_per_case"], 6000.0) # #8869828 Napkin

    @unittest.skipUnless(USAGE_CSV.exists() and DETAIL_CSV.exists(), "Local MOXE CSVs not present in CI")
    def test_completeness_and_security_sensors(self):
        res = run_engine()
        comp = res["completeness"]
        self.assertEqual(comp["unique_skus"], 176)
        self.assertEqual(comp["unique_invoices"], 157)
        self.assertEqual(comp["delivery_lines"], 3060)
        self.assertEqual(comp["unmapped_skus"], 0)

        # Sum of SKUs across 4 buckets must equal 176
        total_bucket_skus = sum(b["sku_count"] for b in res["buckets_non_price"].values())
        self.assertEqual(total_bucket_skus, 176)

        # Security sensor: all generated report files must have 0600 permissions
        for p_str in res["paths"].values():
            p = Path(p_str)
            self.assertTrue(p.exists())
            mode = stat.S_IMODE(os.stat(p).st_mode)
            self.assertEqual(mode, 0o600, f"Expected 0600 on {p}, found {oct(mode)}")

        # Public SPA zero-leak sensor
        base_dir = Path(__file__).resolve().parent.parent.parent
        for pub_rel in ("app.js", "index.html", "clover_api/analytics/payloads.js"):
            txt = (base_dir / pub_rel).read_text(encoding="utf-8")
            self.assertNotIn("YRBBQ_Detail_Data", txt)
            self.assertNotIn("YRBBQ_Product_Usage", txt)
            self.assertNotIn("four_bucket_cogs_report", txt)

    def test_complete_menu_cogs_coverage(self):
        import csv
        import json
        from scripts.verify_cogs_with_clover import EXPLICIT_MAP, COGS_CSV, CLOVER_CATALOG_JSON

        if not COGS_CSV.exists() or not CLOVER_CATALOG_JSON.exists():
            self.skipTest("Local COGS or Clover catalog files not present")

        with open(COGS_CSV, "r", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 137)

        with open(CLOVER_CATALOG_JSON, "r", encoding="utf-8") as f:
            cat = json.load(f)
        mapped_lower = {v.lower() for v in EXPLICIT_MAP.values()}
        unmapped = {k.lower() for k in cat.keys()} - mapped_lower
        self.assertEqual(unmapped, set(), f"Unmapped Clover catalog items: {unmapped}")

        for p in (
            COGS_CSV,
            COGS_CSV.parent / "yellow_rose_bbq_complete_cogs_model.csv",
            COGS_CSV.parent / "yellow_rose_bbq_clover_audit.csv",
            COGS_CSV.parent / "yellow_rose_bbq_cogs.xlsx",
            COGS_CSV.parent / "yellow_rose_bbq_recipe_cogs_breakdown.csv",
            COGS_CSV.parent / "yellow_rose_bbq_recipe_ingredients_detail.csv",
        ):
            if p.exists():
                self.assertEqual(stat.S_IMODE(os.stat(p).st_mode), 0o600)

        from scripts.recipe_cogs_engine import build_recipe_cogs_tables
        summary_rows, detail_rows = build_recipe_cogs_tables()
        self.assertEqual(len(summary_rows), 34)
        self.assertEqual(len(detail_rows), 151)
        for r in summary_rows:
            self.assertNotIn("HGC", r["Recipe_Name"])
            self.assertNotIn("Dine Happy", r["Recipe_Name"])

    def test_synthetic_four_bucket_cogs_ci(self):
        """CI-safe synthetic 4-bucket COGS fixture test without private US Foods CSVs."""
        import pandas as pd
        from scripts.moxe_inventory_cogs_engine import classify_cogs_bucket, compute_four_bucket_cogs, parse_money

        self.assertEqual(parse_money("$1,234.56"), 1234.56)
        self.assertEqual(classify_cogs_bucket("BEEF", "Brisket Choice"), "Bucket 1: Proteins")
        self.assertEqual(classify_cogs_bucket("DAIRY", "Cheddar Cheese"), "Bucket 2: Sides / Grocery / Dairy / Produce")
        self.assertEqual(classify_cogs_bucket("DISPOSABLES", "8 oz Deli Cup"), "Bucket 3: Paper & To-Go Packaging")
        self.assertEqual(classify_cogs_bucket("DISPOSABLES", "Hardwood Charcoal"), "Bucket 4: Pit & Kitchen Consumables")

        df_usage = pd.DataFrame([
            {"Product Number": "1001", "Product Description": "Beef Brisket", "Class": "BEEF", "Dollars": "$500.00", "Pack": "4/16 LB", "Cases": 5, "Net Weight Shipped": 320.0},
            {"Product Number": "2001", "Product Description": "Elbow Macaroni", "Class": "DRY", "Dollars": "$100.00", "Pack": "2/10 LB", "Cases": 2, "Net Weight Shipped": 40.0},
            {"Product Number": "3001", "Product Description": "8 oz Deli Cup", "Class": "DISPOSABLES", "Dollars": "$80.00", "Pack": "10/50 EA", "Cases": 2, "Net Weight Shipped": 10.0},
            {"Product Number": "4001", "Product Description": "Hardwood Charcoal", "Class": "DISPOSABLES", "Dollars": "$60.00", "Pack": "40 LB", "Cases": 2, "Net Weight Shipped": 80.0},
        ])
        df_detail = pd.DataFrame(columns=["Product Number", "Invoice Number", "Invoice Date", "Dollars"])
        res = compute_four_bucket_cogs(df_usage, df_detail, [])
        self.assertIsInstance(res, dict)


if __name__ == "__main__":
    unittest.main()
