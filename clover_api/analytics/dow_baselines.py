#!/usr/bin/env python3
"""Compute data-driven weekday cooked demand & median revenue baselines from Clover history.
Excludes closed days, pre-opening dates (< 2026-07-21), partial days, and catering/event spikes.
Falls back to calibrated defaults + [WARN] + limited_history=True when < 4 qualifying days exist."""
import json
import os
import statistics
import sys
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from scripts.meat_forecast import DOW_BASELINES

HIST_PATH = os.path.join(ROOT, "clover_api", "analytics", "historical_payload.json")
OUT_PATH = os.path.join(ROOT, "clover_api", "analytics", "dow_baselines.json")
PRE_OPENING_CUTOFF = "2026-07-21"


def compute_dow_baselines(records: list[dict], window: int = 8) -> dict:
    by_dow: dict[str, list[dict]] = {d: [] for d in ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")}

    for rec in records:
        dstr = str(rec.get("date", ""))[:10]
        if not dstr or dstr < PRE_OPENING_CUTOFF:
            continue
        try:
            dow = datetime.strptime(dstr, "%Y-%m-%d").strftime("%a")
        except ValueError:
            continue
        if dow == "Mon":
            continue
        rev = float(rec.get("revenue") or rec.get("actual_revenue") or 0.0)
        if rev < 500.0 or rec.get("is_partial") or rec.get("is_catering_spike"):
            continue
        by_dow[dow].append(rec)

    result = {
        "schema_version": "1.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "pre_opening_cutoff": PRE_OPENING_CUTOFF,
        "window_days": window,
        "weekdays": {},
    }

    for dow in ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"):
        if dow == "Mon":
            result["weekdays"][dow] = {
                "qualifying_days": 0,
                "limited_history": False,
                "median_revenue": 0.0,
                "baselines": dict(DOW_BASELINES["Mon"]),
            }
            continue

        day_recs = sorted(by_dow[dow], key=lambda r: str(r.get("date", "")))
        # Filter out revenue spikes (> 2x median)
        revs = [float(r.get("revenue") or r.get("actual_revenue") or 0.0) for r in day_recs]
        if len(revs) >= 4:
            med_rev = statistics.median(revs)
            day_recs = [r for r in day_recs if float(r.get("revenue") or r.get("actual_revenue") or 0.0) <= 2.0 * med_rev]

        recent = day_recs[-window:]
        if len(recent) < 4:
            print(f"[WARN] dow_baselines: {dow} has only {len(recent)} qualifying days (<4); using fallback table.")
            result["weekdays"][dow] = {
                "qualifying_days": len(recent),
                "limited_history": True,
                "basis": "Limited history (fallback table)",
                "median_revenue": round(statistics.median([float(r.get("revenue") or r.get("actual_revenue") or 0.0) for r in recent]), 2) if recent else (3500.0 if dow in ("Fri", "Sat", "Sun") else 2800.0),
                "baselines": dict(DOW_BASELINES[dow]),
            }
            continue

        med_rev = round(statistics.median([float(r.get("revenue") or r.get("actual_revenue") or 0.0) for r in recent]), 2)
        pork_vals = [float(r.get("pork_cooked_lbs") or r.get("pork_lbs") or DOW_BASELINES[dow]["pork_cooked"]) for r in recent]
        brisket_vals = [float(r.get("brisket_cooked_lbs") or r.get("brisket_lbs") or DOW_BASELINES[dow]["brisket_cooked"]) for r in recent]
        turkey_vals = [float(r.get("turkey_cooked_lbs") or r.get("turkey_lbs") or DOW_BASELINES[dow]["turkey_cooked"]) for r in recent]

        merged = dict(DOW_BASELINES[dow])
        merged["pork_cooked"] = round(statistics.median(pork_vals), 2)
        merged["brisket_cooked"] = round(statistics.median(brisket_vals), 2)
        merged["turkey_cooked"] = round(statistics.median(turkey_vals), 2)

        result["weekdays"][dow] = {
            "qualifying_days": len(recent),
            "limited_history": False,
            "basis": f"Based on last {len(recent)} {dow}s",
            "median_revenue": med_rev,
            "baselines": merged,
        }

    return result


def main() -> int:
    records = []
    if os.path.exists(HIST_PATH):
        try:
            with open(HIST_PATH, encoding="utf-8") as f:
                raw = json.load(f)
            if isinstance(raw, list):
                records = raw
            elif isinstance(raw, dict):
                records = raw.get("records") or raw.get("daily_records") or []
        except Exception as exc:
            print(f"[WARN] dow_baselines: could not read {HIST_PATH}: {exc}")

    payload = compute_dow_baselines(records)
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
        f.write("\n")
    print(f"[DOW_BASELINES] Wrote {OUT_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
