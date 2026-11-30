#!/usr/bin/env python3
"""
Diagnostic trace for Pork Butt Demand & Yield Prediction Variance.
Read-only against Clover POS DB and analytics payloads.
"""

import json
import math
import sqlite3
import sys
from collections import defaultdict
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from clover_api.analytics.unit_conversions import UNIT_CONVERSIONS
from scripts.meat_forecast import DOW_BASELINES, MultiMeatForecaster

PORK_SPEC = UNIT_CONVERSIONS["pork_butt"]
RAW_LB = PORK_SPEC["raw_lbs_per_unit"]          # 8.0
YIELD = PORK_SPEC["cook_yield"]                 # 0.44
COOKED_PER_BUTT = PORK_SPEC["lbs_per_unit"]     # 3.52
PER_CASE = PORK_SPEC["units_per_case"]          # 4


def inspect_historical_payload():
    payload_path = BASE_DIR / "clover_api" / "analytics" / "historical_payload.json"
    if not payload_path.exists():
        print("[WARN] historical_payload.json not found.")
        return {}
    with open(payload_path, "r") as f:
        data = json.load(f)
    records = data.get("records", data) if isinstance(data, dict) else data
    by_dow = defaultdict(list)
    for r in records:
        if not isinstance(r, dict):
            continue
        dt = r.get("date", "")
        dow = r.get("day_of_week") or r.get("day_name") or ""
        pork_lbs = r.get("pork_lbs") or r.get("pulled_pork_lbs") or 0.0
        rev = r.get("actual_revenue") or r.get("revenue") or 0.0
        if rev and float(rev) >= 50.0 and pork_lbs is not None:
            by_dow[dow[:3].title()].append((dt, float(pork_lbs), float(rev)))
    return by_dow


def inspect_predictive_payload():
    p_path = BASE_DIR / "clover_api" / "analytics" / "predictive_payload.json"
    if not p_path.exists():
        return None
    with open(p_path, "r") as f:
        return json.load(f)


def main():
    print("=" * 72)
    print("PORK BUTT DEMAND & YIELD DIAGNOSTIC TRACE (READ-ONLY)")
    print("=" * 72)
    print(
        f"Canonical Unit Spec: {RAW_LB:.1f} lb raw * {YIELD:.2f} yield = "
        f"{COOKED_PER_BUTT:.2f} lbs cooked/butt ({PER_CASE} butts / {RAW_LB * PER_CASE:.1f} lb case)"
    )

    forecaster = MultiMeatForecaster()
    print("\n1. Current MultiMeatForecaster DOW_BASELINES vs Butt Counts:")
    print(f"{'DOW':<5} {'Base Ckd':>9} {'+10% Buf':>9} {'Raw Lbs':>9} {'Cur Butts':>10} {'Calibrated (ceil+1)':>20}")
    for dow in ["Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]:
        pred = forecaster.predict_day(dow)
        p = pred["pork"]
        base_ckd = DOW_BASELINES[dow]["pork_cooked"]
        expected_butts = math.ceil(base_ckd / COOKED_PER_BUTT) if base_ckd > 0 else 0
        print(
            f"{dow:<5} {base_ckd:>9.2f} {p['cooked_usable_lbs']:>9.2f} "
            f"{p['raw_prep_lbs']:>9.1f} {p['butts']:>10d} {expected_butts + 1:>20d}"
        )

    by_dow = inspect_historical_payload()
    if by_dow:
        print("\n2. Historical Payload Pulled Pork Actuals (by DOW):")
        print(f"{'DOW':<5} {'Days':>5} {'Median Ckd':>11} {'Mean Ckd':>10} {'Max Ckd':>9} {'Median Butts':>13}")
        for dow in ["Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]:
            rows = by_dow.get(dow, [])
            if not rows:
                continue
            vals = sorted(r[1] for r in rows)
            med = vals[len(vals) // 2]
            mean = sum(vals) / len(vals)
            mx = max(vals)
            med_butts = math.ceil(med / COOKED_PER_BUTT) if med > 0 else 0
            print(f"{dow:<5} {len(vals):>5d} {med:>11.2f} {mean:>10.2f} {mx:>9.2f} {med_butts:>13d}")

    pred_payload = inspect_predictive_payload()
    if pred_payload and isinstance(pred_payload, dict):
        pork_block = pred_payload.get("pork") or pred_payload.get("pulled_pork")
        if pork_block:
            print(f"\n3. Current predictive_payload.json pork block: {pork_block}")

    print("\n4. Root-Cause Findings:")
    print("   - DOW_BASELINES['Fri']['pork_cooked'] = 24.0 lbs (+10% buf = 26.4 lbs -> 60.0 lbs raw -> 8 butts).")
    print("   - MultiMeatForecaster.predict_day() still multiplies pork by (1.0 + buf) instead of")
    print("     using the calibrated 3.52 lb/butt divisor + single +1 butt cushion cap (like brisket).")
    print("   - Weekend/catering spikes (> 10 lbs) must be damp-filtered from weekday medians.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
