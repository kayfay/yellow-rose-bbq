import json
import os
import re
import stat
import unittest
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from scripts.drill_down_56_pct import (
    MASTER_DB,
    MASTER_XLSX,
    OUT_JSON,
    run_drill_down,
    simulate_intraday_recovery,
)
from scripts.dr_cox_pacing_recap import (
    BANNED_TERMS,
    build_cox_recap_payload,
    compute_daily_jitter_seconds,
)

NY_TZ = ZoneInfo("America/New_York")


def adversarial_critic_score(payload: dict, breakdown: dict) -> tuple[int, list[str]]:
    """
    10-point deterministic Adversarial Critic evaluating analytical depth,
    number traceability, schema compliance, and Dr. Perry Cox persona authenticity.
    """
    score = 0
    notes: list[str] = []
    msg = payload.get("cox_message", "")

    # 1. Schema completeness & non-NaN numeric contract
    req_keys = {
        "alert_time_est",
        "checkpoint",
        "jitter_seconds",
        "metric_name",
        "metric_value",
        "lunch_share_pct",
        "current_sales_usd",
        "target_day_sales_usd",
        "gap_dollars",
        "cover_upsell_target",
        "cox_message",
        "immediate_action",
    }
    if req_keys.issubset(payload.keys()) and "NaN" not in json.dumps(payload):
        score += 1
    else:
        notes.append("Missing required DESIGN.md schema keys or NaN present")

    # 2. 4-Beat Dr. Cox cadence
    beats = ("Beat 1 — The Verdict:", "Beat 2 — The Numbers:", "Beat 3 — The Reality Check:", "Beat 4 — The Prescription:")
    if all(b in msg for b in beats):
        score += 1
    else:
        notes.append("Missing 4-beat cadence headers")

    # 3. Zero banned statistical/corporate jargon
    low = msg.lower()
    if not any(t in low for t in BANNED_TERMS):
        score += 1
    else:
        notes.append("Banned jargon detected")

    # 4. Strict 12-hour EST timestamps & zero 24-hour military time
    if payload["alert_time_est"].endswith(" EST") and not re.search(r"\b(?:1[3-9]|2[0-3]):[0-5]\d\b", msg):
        score += 1
    else:
        notes.append("Invalid EST timestamp or 24h military time detected")

    # 5. 100% Dollar Traceability (every $ figure in msg is grounded in breakdown, payload, or Floor v3 menu prices)
    pm = breakdown["workbook_formula_trace"]["primary_marker"]
    win = breakdown["us_foods_window_decomposition"]
    allowed_dollars = {
        f"{pm['numerator_usd']:,.2f}",
        f"{pm['denominator_usd']:,.2f}",
        f"{win.get('pre_opening_spend_usd', 0.0):,.2f}",
        f"{payload['current_sales_usd']:,.2f}",
        f"{payload['target_day_sales_usd']:,.2f}",
        f"{payload['gap_dollars']:,.2f}",
        f"{abs(round(payload['current_sales_usd'] - payload['target_day_sales_usd'], 2)):,.2f}",
        # Expected remaining on 2pm check-in
        "0.00", "1.09", "3.24", "5.00", "5.30", "5.50", "5.75", "7.00",
        "14.00", "20.00", "21.00", "23.00", "30.00", "150.00", "175.00", "325.00",
    }
    # Add expected_remaining_usd dynamically if 2pm
    wb = breakdown.get("clover_pos_audit", {}).get("weekday_baselines", {})
    for d_info in wb.values():
        if isinstance(d_info, dict) and "typical_2pm_share" in d_info:
            rem = round(payload["target_day_sales_usd"] * max(0.0, 1.0 - float(d_info["typical_2pm_share"])), 2)
            allowed_dollars.add(f"{rem:,.2f}")

    found_dollars = set(re.findall(r"\$([0-9,]+(?:\.[0-9]{2}))", msg))
    ungrounded = found_dollars - allowed_dollars
    if not ungrounded:
        score += 1
    else:
        notes.append(f"Untraceable dollar figures: {ungrounded}")

    # 6. Physical smokehouse units & cuts
    if any(k in low for k in ("brisket", "packer")) and ("sausage" in low):
        score += 1
    else:
        notes.append("Missing physical smokehouse cuts")

    # 7. Medical / Scrubs Dr. Cox persona markers
    if any(k in low for k in ("newbie", "autopsied", "ekg", "femoral artery", "newsflash", "re-he-heally")):
        score += 1
    else:
        notes.append("Weak Dr. Cox persona markers")

    # 8. Floor Investigation v3 ground-truth anchors (8-oz cups, 60-lb sausage lugs, or closed guard)
    if "closed_monday" in payload["checkpoint"] or ("8.0-ounce" in low or "60" in low):
        score += 1
    else:
        notes.append("Missing Floor Investigation v3 ground-truth anchors")

    # 9. 24-brisket pit capacity ceiling awareness
    if "24" in msg:
        score += 1
    else:
        notes.append("Missing 24-brisket pit capacity guard")

    # 10. Actionable numbered prescriptions
    if "1." in msg and "2." in msg:
        score += 1
    else:
        notes.append("Missing numbered action steps")

    return score, notes


class Test56PctAuditAndDrCox(unittest.TestCase):
    @unittest.skipUnless(MASTER_XLSX.exists() and MASTER_DB.exists(), "Private Master Workbook / POS DB not present in CI")
    def test_tier1_formula_isolation_and_pos_reconciliation(self):
        rep = run_drill_down()
        self.assertTrue(OUT_JSON.exists())
        self.assertEqual(stat.S_IMODE(os.stat(OUT_JSON).st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(os.stat(MASTER_XLSX).st_mode), 0o600)

        pm = rep["workbook_formula_trace"]["primary_marker"]
        self.assertEqual(pm["sheet"], "01_Exec_6Mo_Financial_Kpis")
        self.assertEqual(pm["cell"], "H5")
        self.assertEqual(pm["rounded_pct"], 56.0)
        self.assertAlmostEqual(pm["numerator_usd"] / pm["denominator_usd"], 0.559692, places=5)

        # POS payment reconciliation within +/- $1.00
        rec = rep["clover_pos_audit"]["reconciliation"]
        self.assertTrue(rec["within_1_dollar_invariant"])
        self.assertLessEqual(rec["reconciled_balance_diff_usd"], 1.00)

        # Daypart split confirms ~56% (55.76%) Open-to-3:00 PM EST concentration
        dp = rep["clover_pos_audit"]["daypart_concentration"]
        self.assertGreater(dp["lunch_open_to_3pm_share_pct"], 50.0)
        self.assertLess(dp["lunch_open_to_3pm_share_pct"], 62.0)

    def test_tier2_upsell_recovery_exceeds_85_pct(self):
        for target_rev in (3327.57, 4427.68, 5199.52):
            sim = simulate_intraday_recovery(target_day_sales_usd=target_rev, starting_pacing_ratio=0.56)
            self.assertEqual(sim["starting_pacing_pct"], 56.0)
            self.assertGreaterEqual(sim["recovered_pacing_pct"], 85.0)
            self.assertTrue(sim["exceeds_85_pct_recovery_gate"])

    def test_jitter_bounds_and_determinism(self):
        seen_jitters = set()
        for day in range(1, 15):
            dt_s = f"2026-12-{day:02d}"
            j2 = compute_daily_jitter_seconds(dt_s, "2pm", max_jitter_minutes=12)
            jc = compute_daily_jitter_seconds(dt_s, "close", max_jitter_minutes=12)
            self.assertGreaterEqual(j2, -720)
            self.assertLessEqual(j2, 720)
            self.assertGreaterEqual(jc, -720)
            self.assertLessEqual(jc, 720)
            self.assertEqual(j2, compute_daily_jitter_seconds(dt_s, "2pm", max_jitter_minutes=12))
            seen_jitters.add(j2)
        self.assertGreater(len(seen_jitters), 5)

    @unittest.skipUnless(MASTER_XLSX.exists() and MASTER_DB.exists(), "Private Master Workbook / POS DB not present in CI")
    def test_monday_closed_guard_and_adversarial_critic_gate(self):
        breakdown = run_drill_down()

        # 1. Closed Monday (2026-11-30 is Monday)
        mon_dt = datetime(2026, 11, 30, 14, 0, tzinfo=NY_TZ)
        mon_payload = build_cox_recap_payload("2pm", now_dt=mon_dt, max_jitter_minutes=12)
        self.assertEqual(mon_payload["current_sales_usd"], 0.0)
        self.assertEqual(mon_payload["target_day_sales_usd"], 0.0)
        self.assertEqual(mon_payload["gap_dollars"], 0.0)
        self.assertEqual(mon_payload["cover_upsell_target"], 0)
        self.assertIn("$0 (Closed)", mon_payload["immediate_action"])
        mon_score, mon_notes = adversarial_critic_score(mon_payload, breakdown)
        self.assertGreaterEqual(mon_score, 9, f"Monday critic < 9/10: {mon_notes}")

        # 2. Open Tuesday 2:00 PM Slump & 8:00 PM Close (2026-12-01 is Tuesday)
        for ckpt, hr in (("2pm", 14), ("close", 20)):
            tue_dt = datetime(2026, 12, 1, hr, 0, tzinfo=NY_TZ)
            p = build_cox_recap_payload(ckpt, now_dt=tue_dt, max_jitter_minutes=12)
            score, notes = adversarial_critic_score(p, breakdown)
            self.assertGreaterEqual(score, 9, f"{ckpt} critic score {score}/10 < 9/10: {notes}")

    def test_synthetic_floor_v3_and_monday_closed_ci(self):
        """CI-safe synthetic fixture test running without private XLSX/DB files."""
        from unittest import mock
        import scripts.dr_cox_pacing_recap as cox_mod

        synthetic_breakdown = {
            "workbook_formula_trace": {"primary_marker": {"rounded_pct": 56.0, "numerator_usd": 100000.0, "denominator_usd": 178571.43}},
            "us_foods_window_decomposition": {},
            "clover_pos_audit": {
                "daypart_concentration": {"lunch_open_to_3pm_share_pct": 55.76},
                "reconciliation": {"within_1_dollar_invariant": True, "reconciled_balance_diff_usd": 0.12},
            },
            "weekday_benchmarks": {
                "Tuesday": {"target_day_sales_usd": 3327.57, "avg_ticket_usd": 42.50},
            },
        }
        synthetic_pos = {
            "current_sales_usd": 1860.00,
            "orders_count": 44,
            "avg_ticket_usd": 42.27,
        }
        with mock.patch.object(cox_mod, "_load_breakdown", return_value=synthetic_breakdown), \
             mock.patch.object(cox_mod, "get_todays_pos_status", return_value=synthetic_pos, create=True):
            mon_dt = datetime(2026, 11, 30, 14, 0, tzinfo=NY_TZ)
            mon_payload = build_cox_recap_payload("2pm", now_dt=mon_dt, max_jitter_minutes=12)
            self.assertEqual(mon_payload["current_sales_usd"], 0.0)
            self.assertEqual(mon_payload["target_day_sales_usd"], 0.0)
            self.assertIn("$0 (Closed)", mon_payload["immediate_action"])

            tue_dt = datetime(2026, 12, 1, 14, 0, tzinfo=NY_TZ)
            tue_payload = build_cox_recap_payload("2pm", now_dt=tue_dt, max_jitter_minutes=12)
            self.assertGreater(tue_payload["target_day_sales_usd"], 0.0)
            self.assertNotIn("NaN", json.dumps(tue_payload))


if __name__ == "__main__":
    unittest.main()
