import json
import unittest
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

try:
    from agents.jd.jd_voice_contract import validate_jd_voice
    from agents.jd.message_formatter import format_jd_message
    from services.analytics.hourly_velocity import DB_PATH, evaluate_hourly_velocity
    from services.analytics.insight_synthesizer import synthesize_jd_insight
    from services.analytics.meat_depletion_timer import project_runout_time_est
    from services.analytics.schemas import JDMessageContext
except ModuleNotFoundError as _exc:  # agents/ and services/ are private (gitignored); absent in CI
    raise unittest.SkipTest(f"private module unavailable: {_exc}")

NY_TZ = ZoneInfo("America/New_York")
HOURLY_ACTUALS_PATH = Path(__file__).resolve().parent.parent / "analytics" / "hourly_actuals.json"


class TestJDAnalyticsEngine(unittest.TestCase):
    def test_runout_time_projection_math(self):
        # 12:30 PM EST + (11.5 cooked lbs / 5.75 lbs/hr = 2.0 hrs) -> 2:30 PM EST
        now_dt = datetime(2026, 11, 12, 12, 30, tzinfo=NY_TZ)
        est = project_runout_time_est(now_dt, remaining_cooked_lbs=11.5, hourly_depletion_rate_lbs=5.75)
        self.assertEqual(est, "2:30 PM EST")
        self.assertEqual(project_runout_time_est(now_dt, remaining_cooked_lbs=0.0, hourly_depletion_rate_lbs=5.0), "now")

    def test_monday_closed_guard(self):
        payload = synthesize_jd_insight(target_date="2026-11-16", target_hour=12)
        self.assertTrue(payload.is_closed)
        self.assertEqual(payload.top_priority_category, "closed")
        self.assertIsNone(payload.boss_alert_tag)
        msg = format_jd_message(JDMessageContext(payload=payload))
        self.assertIn("closed", msg.lower())
        self.assertEqual(validate_jd_voice(msg), [])

    def test_meat_runout_priority_and_boss_alert(self):
        # 40 lbs brisket drawn out of 57.5 lbs planned by 1:00 PM EST (expected 50% = 28.75 lbs -> 1.39x burn)
        payload = synthesize_jd_insight(
            target_date="2026-11-12",
            target_hour=13,
            planned_override_lbs={"brisket": 57.5, "pork_butt": 28.2, "pork_ribs": 47.0},
            drawn_override_lbs={"brisket": 40.0, "pork_butt": 5.0, "pork_ribs": 8.0},
        )
        self.assertEqual(payload.top_priority_category, "meat_runout")
        self.assertIsNotNone(payload.boss_alert_tag)
        self.assertIn("[Boss Alert: Brisket Run-Out Risk", payload.boss_alert_tag)
        msg = format_jd_message(JDMessageContext(payload=payload, opener_seed=1))
        self.assertIn("[Boss Alert:", msg)
        self.assertIn("thinner", msg.lower())
        self.assertNotIn("thicker", msg.lower())
        self.assertIn("Full Food Cost", msg)
        self.assertEqual(validate_jd_voice(msg), [])

    def test_high_food_cost_boss_alert_outranks_sales_pace(self):
        # Even on a sales_pace outlier hour, Full Food Cost > 36% MUST trigger [Boss Alert:]
        payload = synthesize_jd_insight(
            target_date="2026-11-14",
            target_hour=12,
            planned_override_lbs={"brisket": 80.0, "pork_butt": 40.0, "pork_ribs": 60.0},
            drawn_override_lbs={"brisket": 10.0, "pork_butt": 5.0, "pork_ribs": 6.0},
            food_cost_override_pct=38.5,
        )
        self.assertEqual(payload.top_priority_category, "food_cost")
        self.assertIsNotNone(payload.boss_alert_tag)
        self.assertIn("38.5%", payload.boss_alert_tag)
        msg = format_jd_message(JDMessageContext(payload=payload))
        self.assertIn("[Boss Alert: Full Food Cost at 38.5%", msg)
        self.assertEqual(validate_jd_voice(msg), [])

    @unittest.skipUnless(
        DB_PATH.exists() and DB_PATH.stat().st_size > 0 and HOURLY_ACTUALS_PATH.exists(),
        "Local Clover DB or hourly_actuals.json not present",
    )
    def test_locked_order_parity_against_hourly_actuals_and_ambient_realism(self):
        actuals = json.loads(HOURLY_ACTUALS_PATH.read_text(encoding="utf-8")).get("days", {})

        # Non-circular check on 2026-11-13 6:00 PM EST (previously inflated by $3.8k of 'open' orders)
        if "2026-11-13" in actuals:
            canonical_hr18 = float(actuals["2026-11-13"]["buckets"][18]["sales_usd"])
            vel = evaluate_hourly_velocity(target_date="2026-11-13", target_hour=18)
            self.assertAlmostEqual(vel["current_hour_revenue_usd"], canonical_hr18, delta=0.05)

        sample_slots = [
            ("2026-11-12", 12), ("2026-11-12", 13), ("2026-11-13", 12), ("2026-11-13", 18),
            ("2026-11-14", 12), ("2026-11-14", 13), ("2026-11-14", 17), ("2026-11-15", 12),
            ("2026-11-11", 12), ("2026-11-10", 12),
        ]
        categories_seen = []
        for idx, (d_str, hr) in enumerate(sample_slots):
            # Pin a deterministic prep plan so the check does not depend on today's live forecast
            payload = synthesize_jd_insight(
                target_date=d_str, target_hour=hr,
                planned_override_lbs={"brisket": 160.0, "pork_butt": 90.0, "pork_ribs": 140.0},
            )
            categories_seen.append(payload.top_priority_category)

            # Verify exact penny parity against canonical hourly_actuals.json when date exists
            if d_str in actuals:
                canon_rev = float(actuals[d_str]["buckets"][hr]["sales_usd"])
                self.assertAlmostEqual(payload.current_hour_revenue_usd, canon_rev, delta=0.05)

            msg = format_jd_message(JDMessageContext(payload=payload, is_ambient_checkin=True, opener_seed=idx))
            self.assertNotIn("NaN", msg)
            self.assertNotIn("-0%", msg)
            self.assertEqual(validate_jd_voice(msg), [], f"Banned jargon in message: {msg}")
            if payload.day_to_date_revenue_usd > 0:
                self.assertIn("pacing at $", msg)
                self.assertIn("Full Food Cost", msg)

        # Ensure false-alarm fatigue is eliminated: not all slots trigger meat_runout
        self.assertIn("ambient_pacing", categories_seen, f"Expected ambient check-ins, saw only: {categories_seen}")


if __name__ == "__main__":
    unittest.main()
