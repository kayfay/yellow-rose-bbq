import tempfile
import unittest
from pathlib import Path

from clover_api.analytics.cost_engine import (
    _csv_sort_key,
    _estimate_meat_cost_from_forecast_record,
    build_daily_full_cogs_record,
    load_recipe_bom,
)


class TestCostEngine(unittest.TestCase):
    def test_spices_rubs_and_pit_consumables_key_parity(self):
        bom = load_recipe_bom()
        ratios = bom.get("non_meat_ratios_by_category", {})
        self.assertIn("spices_rubs_per_order", ratios)
        self.assertIn("pit_consumables_per_plate", ratios)

        rec = build_daily_full_cogs_record(
            date_str="2026-12-01",
            day_name="Tue",
            gross_revenue=4000.0,
            meat_cost=850.0,
            est_orders=80.0,
            bom=bom,
            is_closed=False,
        )
        self.assertEqual(rec["status"], "ok")
        self.assertGreater(rec["spices_rubs_cost"], 0.0)
        self.assertGreater(rec["pit_consumables_cost"], 0.0)
        self.assertGreaterEqual(rec["cogs_pct"], rec["meat_cost_pct"])

    def test_closed_monday_zero_cogs(self):
        bom = load_recipe_bom()
        rec = build_daily_full_cogs_record(
            date_str="2026-11-30",
            day_name="Mon",
            gross_revenue=0.0,
            meat_cost=0.0,
            est_orders=0.0,
            bom=bom,
            is_closed=True,
        )
        self.assertEqual(rec["status"], "closed")
        self.assertEqual(rec["total_cogs"], 0.0)

    def test_turkey_fallback_yield_conversion(self):
        cost = _estimate_meat_cost_from_forecast_record(
            {"turkey_cooked_lbs": 7.78},
            {"turkey": 3.58},
        )
        self.assertAlmostEqual(cost, round((7.78 / 0.778) * 3.58, 2), places=2)

    def test_csv_sort_key_prefers_parsed_invoice_date(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            p1 = Path(tmpdir) / "older_date_newer_mtime.csv"
            p2 = Path(tmpdir) / "newer_date_older_mtime.csv"
            p1.write_text("Invoice Date,Product Description\n2026-08-01,Brisket\n", encoding="utf-8")
            p2.write_text("Invoice Date,Product Description\n2026-09-15,Brisket\n", encoding="utf-8")
            ordered = sorted([p1, p2], key=_csv_sort_key, reverse=True)
            self.assertEqual(ordered[0], p2)

    def test_preopening_stockup_exclusion_documented(self):
        """Pre-opening stock-up (~$140.4k) is excluded from operational daily COGS %."""
        bom = load_recipe_bom()
        rec = build_daily_full_cogs_record(
            date_str="2026-12-01",
            day_name="Tue",
            gross_revenue=4500.0,
            meat_cost=950.0,
            est_orders=90.0,
            bom=bom,
            is_closed=False,
        )
        self.assertLess(rec["cogs_pct"], 45.0)


if __name__ == "__main__":
    unittest.main()
