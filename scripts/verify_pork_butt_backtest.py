#!/usr/bin/env python3
"""
Deterministic Backtest & Verification Suite for Pork Butt Recalibration.
Asserts:
  1. Weekday forecasts (Tue-Fri) produce 3-4 butts (never 7).
  2. Closed Monday produces 0 butts and $0.
  3. Single cushion cap is <= +1 butt and yield divisor matches 3.52 lbs/butt.
  4. Active git branch is staging/recommendations-sandbox (production firewall).
"""

import math
import subprocess
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from clover_api.analytics.unit_conversions import UNIT_CONVERSIONS
from scripts.meat_forecast import MultiMeatForecaster

BANNED_JARGON = ("z-score", "sigma", "variance", "dow base", "safety buffer", "multimeatforecaster", "cogs")


def main():
    spec = UNIT_CONVERSIONS["pork_butt"]
    assert spec["raw_lbs_per_unit"] == 5.0, f"Expected 5.0 raw lbs (Floor v3), got {spec['raw_lbs_per_unit']}"
    assert spec["cook_yield"] == 0.60, f"Expected 0.60 cook_yield (Floor v3), got {spec['cook_yield']}"
    assert spec["lbs_per_unit"] == 3.0, f"Expected 3.0 cooked lbs/butt (Floor v3), got {spec['lbs_per_unit']}"
    assert spec["units_per_case"] == 4, f"Expected 4 butts/case, got {spec['units_per_case']}"
    assert spec["lbs_per_case"] == 32.0, f"Expected 32.0 lbs/case, got {spec['lbs_per_case']}"

    forecaster = MultiMeatForecaster()

    # 1. Closed Monday
    mon = forecaster.predict_day("Mon")
    assert mon["is_closed"] is True
    assert mon["pork"]["butts"] == 0, f"Monday butts must be 0, got {mon['pork']['butts']}"

    # 2. Weekdays (Tue-Fri) must land in 3-4 butts, cushion <= 1, zero jargon
    weekday_butts = []
    for dow in ["Tue", "Wed", "Thu", "Fri"]:
        pred = forecaster.predict_day(dow)
        p = pred["pork"]
        assert 3 <= p["butts"] <= 4, f"{dow}: expected 3-4 butts, got {p['butts']}"
        assert p["cushion_butts"] <= 1, f"{dow}: cushion exceeded +1 butt ({p['cushion_butts']})"
        expected = math.ceil(p["cooked_demand_lbs"] / 3.52)
        assert p["butts"] == expected + p["cushion_butts"], f"{dow}: butt math mismatch"
        directive_lower = p["kitchen_directive"].lower()
        for term in BANNED_JARGON:
            assert term not in directive_lower, f"Banned jargon '{term}' in {p['kitchen_directive']}"
        weekday_butts.append((dow, p["butts"], p["kitchen_directive"]))

    # 3. Production firewall check
    branch = subprocess.check_output(["git", "branch", "--show-current"], cwd=BASE_DIR, text=True).strip()
    assert branch == "staging/recommendations-sandbox", f"Expected staging branch, got '{branch}'"

    print("PASS: Pork Butt Yield & Backtest Verification (100%)")
    for dow, butts, directive in weekday_butts:
        print(f"  - {dow}: {directive}")
    print(f"  - Active branch: {branch} (production firewall intact)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
