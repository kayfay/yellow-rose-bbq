import os
import re
import unittest

from clover_api.analytics.dow_baselines import compute_dow_baselines
from clover_api.analytics.unit_conversions import UNIT_CONVERSIONS


class TestDowBaselinesAndUnitParity(unittest.TestCase):
    def test_excludes_pre_opening_monday_partial_and_spikes(self):
        # 5 Tuesdays after Jul 21 + 1 pre-opening + 1 Monday + 1 catering spike
        records = [
            {"date": "2026-07-14", "revenue": 3000, "pork_cooked_lbs": 50.0},  # pre-opening
            {"date": "2026-08-03", "revenue": 3000, "pork_cooked_lbs": 50.0},  # Monday
            {"date": "2026-08-04", "revenue": 2500, "pork_cooked_lbs": 8.0},   # Tue
            {"date": "2026-08-11", "revenue": 2600, "pork_cooked_lbs": 9.0},   # Tue
            {"date": "2026-08-18", "revenue": 2700, "pork_cooked_lbs": 9.5},   # Tue
            {"date": "2026-08-25", "revenue": 2800, "pork_cooked_lbs": 10.0},  # Tue
            {"date": "2026-09-01", "revenue": 9500, "pork_cooked_lbs": 35.0},  # Tue spike (>2x)
        ]
        res = compute_dow_baselines(records)
        tue = res["weekdays"]["Tue"]
        self.assertFalse(tue["limited_history"])
        self.assertEqual(tue["qualifying_days"], 4)
        self.assertAlmostEqual(tue["baselines"]["pork_cooked"], 9.25)
        self.assertAlmostEqual(tue["median_revenue"], 2650.0)

        # Wednesday has <4 days -> limited_history fallback
        wed = res["weekdays"]["Wed"]
        self.assertTrue(wed["limited_history"])
        self.assertEqual(wed["qualifying_days"], 0)

    def test_js_and_python_unit_conversion_parity(self):
        root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        js_path = os.path.join(root, "modules", "forecaster", "catering_calc.js")
        with open(js_path, encoding="utf-8") as f:
            js = f.read()
        self.assertAlmostEqual(UNIT_CONVERSIONS["pork_butt"]["lbs_per_unit"], 3.52)
        self.assertIn("3.52", js)
        self.assertIn("5.75", js)
        self.assertIn("3.36", js)
        self.assertIn("3.0", js)


if __name__ == "__main__":
    unittest.main()
