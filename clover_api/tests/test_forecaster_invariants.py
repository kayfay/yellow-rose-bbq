import unittest
from datetime import datetime, timezone

from clover_api.tz_utils import SHOP_TZ, utc_naive_to_local, utc_to_et_date_str
from scripts.meat_forecast import MultiMeatForecaster


BANNED_JARGON = (
    "multimeatforecaster",
    "variance",
    "safety buffer",
    "model evaluation",
    "dow base",
    "z-score",
    "sigma",
    "cogs",
    "velocity",
    "elasticity",
    "stadium lift",
)


class TestForecasterAndDstInvariants(unittest.TestCase):
    def test_monday_closed_zero_prep(self):
        f = MultiMeatForecaster()
        res = f.predict_day("Monday")
        self.assertTrue(res["is_closed"])
        self.assertEqual(res["pork"]["butts"], 0)
        self.assertEqual(res["brisket"]["packers"], 0)

    def test_weekday_directives_have_zero_banned_jargon(self):
        f = MultiMeatForecaster()
        for dow in ("Tue", "Wed", "Thu", "Fri", "Sat", "Sun"):
            res = f.predict_day(dow)
            self.assertEqual(res.get("schema_version"), "2.0")
            pork_dir = res["pork"].get("kitchen_directive", "").lower()
            for term in BANNED_JARGON:
                self.assertNotIn(term, pork_dir)
            self.assertLessEqual(res["pork"]["cushion_butts"], 1)
        # Weekend scales freely with no hard cap
        sat = f.predict_day("Sat", revenue=6000.0)
        self.assertGreaterEqual(sat["pork"]["butts"], 5)

    def test_dst_boundaries_spring_forward_and_fall_back(self):
        # 2026-03-08 06:30 UTC -> 01:30 EST (before 2 AM spring-forward)
        # 2026-03-08 07:30 UTC -> 03:30 EDT (after 2 AM spring-forward)
        pre_spring = utc_naive_to_local("2026-03-08 06:30:00")
        post_spring = utc_naive_to_local("2026-03-08 07:30:00")
        self.assertEqual(utc_to_et_date_str("2026-03-08 06:30:00"), "2026-03-08")
        self.assertEqual(pre_spring.hour, 1)
        self.assertEqual(post_spring.hour, 3)

        # 2026-11-01 05:30 UTC -> 01:30 EDT (before fall-back)
        # 2026-11-01 06:30 UTC -> 01:30 EST (after fall-back)
        pre_fall = utc_naive_to_local("2026-11-01 05:30:00")
        post_fall = utc_naive_to_local("2026-11-01 06:30:00")
        self.assertEqual(utc_to_et_date_str("2026-11-01 05:30:00"), "2026-11-01")
        self.assertEqual(pre_fall.hour, 1)
        self.assertEqual(post_fall.hour, 1)
        self.assertIsNotNone(SHOP_TZ)

    def test_monday_closed_zero_revenue_and_prep_in_dashboard(self):
        import json
        from pathlib import Path
        dash_path = Path(__file__).resolve().parent.parent / "analytics" / "dashboard_payload.json"
        if not dash_path.exists():
            self.skipTest("dashboard_payload.json not generated")
        dash = json.loads(dash_path.read_text(encoding="utf-8"))
        mondays = [r for r in dash.get("forecast", {}).get("forecast_records", []) if r.get("day_name") == "Mon"]
        self.assertGreater(len(mondays), 0)
        for m in mondays:
            self.assertTrue(m.get("is_closed"))
            self.assertEqual(m.get("predicted_revenue"), 0.0)
            self.assertEqual(m.get("brisket_raw_lbs"), 0.0)
            self.assertEqual(m.get("pork_shoulder_raw_lbs"), 0.0)
            self.assertEqual(m.get("turkey_cooked_lbs"), 0.0)
            self.assertEqual(m.get("rosebuds_sold"), 0)


if __name__ == "__main__":
    unittest.main()
