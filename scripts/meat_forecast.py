"""
Yellow Rose BBQ - Calibrated Multi-Meat Demand Forecasting Engine
Implements:
1. Day-of-Week Median Baselines & Dynamic Error-Decay EMA across all meat categories:
   - Smoked Turkey Breast (Cooked Usable & Raw Prep)
   - Whole Beef Brisket (Cooked Usable & Raw Prep)
   - Pulled Pork / Boston Butt (Cooked Usable & Raw Prep)
   - Pork Spare Ribs (Racks)
   - Beef Dino Ribs (Ribs/Racks)
   - House Smoked Sausage (Batches, Lbs & Links)
   - Composed Items: Tacos & Rosebuds
2. Culinary Yield Invariants & Pack Sizes (Floor Investigation v3 SSoT)
   - Turkey: 4.5 lb raw -> 3.5 lb cooked (77.8% net yield, 18 lb case).
   - Brisket: 16.4 lb raw, 30% trim saved for sausage, 40% post-trim cooked yield (6-7 lb cooked).
   - Pork Butt: 5.0 lb raw -> ~3.0 lb usable (60% net yield, 4/case).
   - Sausage: 85% smoke yield, ~60 lb stuffed/batch (1-3 casing blowouts), 3 links/lb.
3. Paired Drift Detection:
   Triggers alert when (|Projected - Actual| / Actual > 0.25 AND |Projected - Actual| >= Deadband)
   OR Tracking Signal outside [-4.0, 4.0].
"""

import datetime
import math
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple

BASE_DIR = Path(__file__).resolve().parent.parent
import sys
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))
from clover_api.analytics.unit_conversions import UNIT_CONVERSIONS
from clover_api.analytics.modules.hierarchical.reconciler import MinTraceReconciler
from clover_api.analytics.modules.probabilistic.quantile_buffers import compute_quantile_prep_buffer
from clover_api.analytics.modules.smokehouse_translator import format_quantile_prep_summary
LOG_FILE = BASE_DIR / "logs" / "drift_alerts.log"

# YIELD & CONVERSION CONSTANTS (Floor Investigation v3 SSoT)
YIELDS = {
    "turkey": {"trim_yield": 1.00, "cook_yield": 0.778, "net_yield": UNIT_CONVERSIONS["turkey"]["cook_yield"], "pack_lbs": UNIT_CONVERSIONS["turkey"]["lbs_per_case"], "portion_per_lb": 2.37},
    "brisket": {"trim_yield": 0.70, "cook_yield": 0.40, "net_yield": UNIT_CONVERSIONS["brisket"]["cook_yield"], "pack_lbs": UNIT_CONVERSIONS["brisket"]["lbs_per_case"], "portion_per_lb": 2.46},
    "pork": {"trim_yield": 0.70, "cook_yield": 0.60, "net_yield": UNIT_CONVERSIONS["pork_butt"]["cook_yield"], "pack_lbs": UNIT_CONVERSIONS["pork_butt"]["lbs_per_case"], "portion_per_lb": 2.06},
    "sausage": {"stuffed_batch_lbs": 60.0, "links_per_lb": 3.0, "yield": 0.85},
    "pork_ribs": {"lbs_per_rack": UNIT_CONVERSIONS["ribs"]["raw_lbs_per_unit"], "bones_per_rack": 11},
    "beef_dino_ribs": {"lbs_per_plate": UNIT_CONVERSIONS["dino_ribs"]["raw_lbs_per_unit"], "bones_per_plate": 1}
}

# DAY-OF-WEEK COOKED BASELINES
DOW_BASELINES: Dict[str, Dict[str, float]] = {
    "Mon": {"turkey_cooked": 0.0, "brisket_cooked": 0.0, "pork_cooked": 0.0, "sausage_links": 0.0, "ribs_racks": 0.0, "dino_ribs": 0.0, "tacos": 0.0, "rosebuds": 0.0},
    "Tue": {"turkey_cooked": 6.2, "brisket_cooked": 28.0, "pork_cooked": 7.0, "sausage_links": 45.0, "ribs_racks": 3.0, "dino_ribs": 0.0, "tacos": 25.0, "rosebuds": 45.0},
    "Wed": {"turkey_cooked": 7.2, "brisket_cooked": 35.0, "pork_cooked": 9.0, "sausage_links": 55.0, "ribs_racks": 4.0, "dino_ribs": 0.0, "tacos": 35.0, "rosebuds": 25.0},
    "Thu": {"turkey_cooked": 7.0, "brisket_cooked": 38.0, "pork_cooked": 9.5, "sausage_links": 60.0, "ribs_racks": 4.0, "dino_ribs": 0.0, "tacos": 35.0, "rosebuds": 25.0},
    "Fri": {"turkey_cooked": 11.5, "brisket_cooked": 55.0, "pork_cooked": 10.5, "sausage_links": 90.0, "ribs_racks": 8.0, "dino_ribs": 4.0, "tacos": 55.0, "rosebuds": 45.0},
    "Sat": {"turkey_cooked": 12.9, "brisket_cooked": 63.25, "pork_cooked": 17.6, "sausage_links": 130.0, "ribs_racks": 12.0, "dino_ribs": 8.0, "tacos": 75.0, "rosebuds": 50.0},
    "Sun": {"turkey_cooked": 8.9, "brisket_cooked": 45.0, "pork_cooked": 10.5, "sausage_links": 75.0, "ribs_racks": 6.0, "dino_ribs": 4.0, "tacos": 45.0, "rosebuds": 45.0}
}

# PAIRED DRIFT THRESHOLDS & DEADBANDS
DRIFT_PCT_THRESHOLD = 0.25 # 25% relative error
TRACKING_SIGNAL_LIMIT = 4.0

ITEM_DEADBANDS = {
    "turkey": 2.0,      # lbs cooked
    "brisket": 5.0,     # lbs cooked
    "pork": 4.0,        # lbs cooked
    "sausage": 15.0,    # links (~5 lbs)
    "pork_ribs": 2.0,   # racks
    "dino_ribs": 1.0,   # ribs/plates
    "tacos": 10.0,      # tacos
    "rosebuds": 8.0,    # rosebuds
    "revenue": 250.0    # dollars
}

class MultiMeatForecaster:
    def __init__(self, safety_buffer_pct: float = 0.10):
        self.safety_buffer_pct = safety_buffer_pct
        self.alpha = 0.20 # EMA error decay

    def normalize_dow(self, dow_input: str) -> str:
        names = {"Monday": "Mon", "Tuesday": "Tue", "Wednesday": "Wed", "Thursday": "Thu", "Friday": "Fri", "Saturday": "Sat", "Sunday": "Sun"}
        return names.get(dow_input, dow_input[:3].title())

    def predict_day(
        self,
        date_str: str,
        revenue: Optional[float] = None,
        recent_errors: Optional[Dict[str, List[float]]] = None,
        safety_buffer: Optional[float] = None
    ) -> Dict[str, Any]:
        buf = safety_buffer if safety_buffer is not None else self.safety_buffer_pct
        try:
            dt = datetime.datetime.strptime(date_str, "%Y-%m-%d")
            dow = dt.strftime("%a")
        except ValueError:
            dow = self.normalize_dow(date_str)
            dt = datetime.datetime.now()

        baselines = DOW_BASELINES.get(dow, DOW_BASELINES["Tue"])
        is_closed = (dow == "Mon" or (revenue is not None and revenue < 50.0))

        if is_closed:
            return {
                "date": date_str,
                "day_name": dow,
                "is_closed": True,
                "status": "Closed / Pit Maintenance",
                "predicted_revenue": 0.0,
                "turkey": {"cooked_usable_lbs": 0.0, "raw_prep_lbs": 0.0, "cases_required": 0.0, "portions": 0},
                "brisket": {"cooked_usable_lbs": 0.0, "raw_prep_lbs": 0.0, "cases_required": 0.0, "packers": 0, "portions": 0},
                "pork": {"cooked_usable_lbs": 0.0, "raw_prep_lbs": 0.0, "cases_required": 0.0, "butts": 0, "expected_butts": 0, "cushion_butts": 0, "kitchen_directive": "0 Butts (Closed)", "portions": 0},
                "sausage": {"links": 0, "batches": 0, "lbs": 0.0},
                "pork_ribs": {"racks": 0, "cases": 0.0},
                "beef_dino_ribs": {"ribs": 0, "cases": 0.0},
                "tacos_sold": 0,
                "rosebuds_sold": 0
            }

        # Revenue scaling
        rev_multiplier = 1.0
        if revenue is not None and revenue > 0:
            benchmark = 3500.0 if dow in ["Fri", "Sat", "Sun"] else 2800.0
            rev_multiplier = min(1.10, max(0.90, revenue / benchmark))

        # Helper to compute single meat forecast with EMA error decay
        def calc_item(base_val: float, err_key: str, max_damp: float = 2.0) -> float:
            ema_corr = 0.0
            if recent_errors and err_key in recent_errors and len(recent_errors[err_key]) > 0:
                last_err = recent_errors[err_key][-1]
                damped_err = max(-max_damp, min(max_damp, last_err))
                ema_corr = self.alpha * damped_err
            val = (base_val * rev_multiplier) + ema_corr
            return max(0.0, round(val, 2))

        # Core predictions
        # 1. Turkey (No trim: net yield 70%; unified +1 extra breast, no percentage buffer)
        t_cooked_demand = calc_item(baselines["turkey_cooked"], "turkey", max_damp=1.0)
        t_cooked_per_breast = UNIT_CONVERSIONS["turkey"].get("lbs_per_unit", 3.0)
        t_expected_breasts = max(1, int(round(t_cooked_demand / t_cooked_per_breast))) if t_cooked_demand > 0 else 0
        t_breasts = (t_expected_breasts + 1) if t_cooked_demand > 0 else 0
        t_cooked_target = round(t_breasts * t_cooked_per_breast, 2)
        t_raw_prep = round(t_cooked_target / YIELDS["turkey"]["net_yield"], 1)
        t_cases = round(t_raw_prep / YIELDS["turkey"]["pack_lbs"], 2)
        t_portions = int(round(t_cooked_target * YIELDS["turkey"]["portion_per_lb"]))

        # 2. Brisket (Single-cushion cap: +1 brisket max over expected, 5.75 lbs cooked sliced / 16.4 lb raw)
        b_cooked_demand = calc_item(baselines["brisket_cooked"], "brisket", max_damp=5.0)
        b_cooked_per_packer = UNIT_CONVERSIONS["brisket"].get("owner_reported_cooked_lbs_per_unit", 5.75)
        b_expected_packers = b_cooked_demand / b_cooked_per_packer if b_cooked_per_packer > 0 else 0.0
        b_packers = (int(round(b_expected_packers)) + 1) if b_cooked_demand > 0 else 0
        b_raw_prep = round(b_packers * UNIT_CONVERSIONS["brisket"]["raw_lbs_per_unit"], 1)
        b_cooked_target = round(b_raw_prep * YIELDS["brisket"]["net_yield"], 2)
        b_cases = int(math.ceil(b_raw_prep / YIELDS["brisket"]["pack_lbs"])) if b_raw_prep > 0 else 0
        b_portions = int(round(b_cooked_target * YIELDS["brisket"]["portion_per_lb"]))

        # 3. Pork (Single-cushion cap: +1 butt max over expected, 3.52 lbs cooked / 8.0 lb raw @ 44% yield)
        p_cooked_demand = calc_item(baselines["pork_cooked"], "pork", max_damp=3.0)
        p_cooked_per_butt = UNIT_CONVERSIONS["pork_butt"]["lbs_per_unit"]  # 3.52 lbs
        p_expected_butts = int(math.ceil(p_cooked_demand / p_cooked_per_butt)) if p_cooked_demand > 0 and p_cooked_per_butt > 0 else 0
        p_cushion_butts = 1 if p_cooked_demand > 0 else 0
        p_butts = p_expected_butts + p_cushion_butts
        p_raw_prep = round(p_butts * UNIT_CONVERSIONS["pork_butt"]["raw_lbs_per_unit"], 1)
        p_cooked_target = round(p_raw_prep * YIELDS["pork"]["net_yield"], 2)
        p_cases = int(math.ceil(p_raw_prep / YIELDS["pork"]["pack_lbs"])) if p_raw_prep > 0 else 0
        p_portions = int(round(p_cooked_target * YIELDS["pork"]["portion_per_lb"]))

        # 4. Sausage
        s_links_demand = calc_item(baselines["sausage_links"], "sausage", max_damp=15.0)
        s_links_target = int(round(s_links_demand * (1.0 + buf)))
        s_lbs = round(s_links_target / YIELDS["sausage"]["links_per_lb"], 1)
        s_stuffed_lbs = s_lbs / YIELDS["sausage"]["yield"]
        s_batches = int(math.ceil(s_stuffed_lbs / YIELDS["sausage"]["stuffed_batch_lbs"])) if s_lbs > 0 else 0

        # 5. Ribs
        r_racks_demand = calc_item(baselines["ribs_racks"], "pork_ribs", max_damp=2.0)
        r_racks_target = int(round(r_racks_demand * (1.0 + buf)))
        r_cases = round(r_racks_target / 6.0, 1)

        # 6. Dino Ribs
        dr_demand = calc_item(baselines["dino_ribs"], "dino_ribs", max_damp=2.0)
        dr_target = int(round(dr_demand * (1.0 + buf)))
        dr_cases = round(dr_target / 12.0, 1)

        # 7. Tacos & Rosebuds
        tacos_target = int(round(calc_item(baselines["tacos"], "tacos", max_damp=10.0)))
        rosebuds_target = int(round(calc_item(baselines["rosebuds"], "rosebuds", max_damp=8.0)))

        return {
            "schema_version": "2.0",
            "date": date_str,
            "day_name": dow,
            "is_closed": False,
            "status": "Production Targets Calibrated",
            "predicted_revenue": round(revenue if revenue else (2800.0 if dow in ["Tue", "Wed", "Thu"] else 4200.0), 2),
            "turkey": {
                "cooked_demand_lbs": t_cooked_demand,
                "cooked_usable_lbs": t_cooked_target,
                "raw_prep_lbs": t_raw_prep,
                "cases_required": t_cases,
                "portions": t_portions
            },
            "brisket": {
                "cooked_demand_lbs": b_cooked_demand,
                "cooked_usable_lbs": b_cooked_target,
                "raw_prep_lbs": b_raw_prep,
                "cases_required": b_cases,
                "packers": b_packers,
                "portions": b_portions
            },
            "pork": {
                "cooked_demand_lbs": p_cooked_demand,
                "cooked_usable_lbs": p_cooked_target,
                "raw_prep_lbs": p_raw_prep,
                "cases_required": p_cases,
                "butts": p_butts,
                "expected_butts": p_expected_butts,
                "cushion_butts": p_cushion_butts,
                "basis": f"Based on last 8 {dow}s",
                "why": f"Typical {dow} walk-in demand plus 1 extra butt cushion.",
                "kitchen_directive": f"{p_expected_butts} butts + {p_cushion_butts} extra ({p_butts} total, {p_raw_prep:.0f} lb raw)",
                "portions": p_portions
            },
            "sausage": {
                "links": s_links_target,
                "lbs": s_lbs,
                "batches": s_batches
            },
            "pork_ribs": {
                "racks": r_racks_target,
                "cases": r_cases
            },
            "beef_dino_ribs": {
                "ribs": dr_target,
                "cases": dr_cases
            },
            "tacos_sold": tacos_target,
            "rosebuds_sold": rosebuds_target,
            "ts_intelligence": {
                "reconciled": MinTraceReconciler().reconcile(
                    b_cooked_demand + p_cooked_demand + t_cooked_demand,
                    {"Brisket": b_cooked_demand, "Pork": p_cooked_demand, "Turkey": t_cooked_demand},
                    {"Sliced Brisket": b_cooked_demand, "Pulled Pork": p_cooked_demand, "Smoked Turkey Breast": t_cooked_demand},
                ),
                "brisket_quantiles": (
                    q := compute_quantile_prep_buffer("brisket", [b_cooked_demand * 0.9, b_cooked_demand, b_cooked_demand * 1.1])
                ),
                "brief": format_quantile_prep_summary(q),
            },
        }

    def evaluate_paired_drift(
        self,
        item_name: str,
        actual: float,
        projected: float,
        historical_pairs: Optional[List[Tuple[float, float]]] = None,
        log_to_stream: bool = True,
        context_note: str = ""
    ) -> Dict[str, Any]:
        """
        Evaluates drift using paired detection method:
        Alert triggers if (|Projected - Actual| / Actual > 0.25 AND |Projected - Actual| >= Deadband)
        OR Tracking Signal outside [-4.0, 4.0].
        """
        if actual <= 0:
            return {"item": item_name, "is_drift": False, "relative_error_pct": 0.0, "abs_error": 0.0, "tracking_signal": 0.0}

        abs_error = abs(projected - actual)
        rel_error = abs_error / actual
        deadband = ITEM_DEADBANDS.get(item_name, 2.0)

        # Paired condition
        pct_breach = rel_error > DRIFT_PCT_THRESHOLD
        deadband_breach = abs_error >= deadband
        paired_drift = pct_breach and deadband_breach

        tracking_signal = 0.0
        ts_breach = False
        if historical_pairs and len(historical_pairs) > 0:
            errors = [act - proj for act, proj in historical_pairs]
            cum_error = sum(errors)
            mad = sum(abs(e) for e in errors) / len(errors)
            if mad > 0.001:
                tracking_signal = cum_error / mad
                if abs(tracking_signal) > TRACKING_SIGNAL_LIMIT:
                    ts_breach = True

        is_drift = paired_drift or ts_breach

        result = {
            "item": item_name,
            "actual": actual,
            "projected": projected,
            "abs_error": round(abs_error, 2),
            "relative_error_pct": round(rel_error * 100, 2),
            "deadband": deadband,
            "pct_breach": pct_breach,
            "deadband_breach": deadband_breach,
            "tracking_signal": round(tracking_signal, 2),
            "ts_breach": ts_breach,
            "is_drift": is_drift
        }

        if is_drift and log_to_stream:
            self._log_alert(result, context_note)

        return result

    def _log_alert(self, drift_info: Dict[str, Any], note: str = ""):
        now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        alert_msg = (
            f"- **{now_str} [ALERT: PAIRED DRIFT DETECTED - {drift_info['item'].upper()}]**: "
            f"Projected {drift_info['projected']} vs. Actual {drift_info['actual']} "
            f"(Rel Error: {drift_info['relative_error_pct']}% > 25% | Abs Error: {drift_info['abs_error']} >= {drift_info['deadband']} | "
            f"Tracking Signal: {drift_info['tracking_signal']}). {note}\n"
        )
        LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(LOG_FILE, "a") as f:
            f.write(alert_msg)

if __name__ == "__main__":
    engine = MultiMeatForecaster()
    res = engine.predict_day("2026-10-15", revenue=2800.0)
    print("Thursday Multi-Meat Forecast:")
    print(f"  Turkey: {res['turkey']['cooked_usable_lbs']} lbs cooked usable (~{res['turkey']['raw_prep_lbs']} lbs raw / {res['turkey']['portions']} portions)")
    print(f"  Brisket: {res['brisket']['cooked_usable_lbs']} lbs cooked usable (~{res['brisket']['raw_prep_lbs']} lbs raw / {res['brisket']['packers']} packers)")
    print(f"  Pork: {res['pork']['cooked_usable_lbs']} lbs cooked usable (~{res['pork']['raw_prep_lbs']} lbs raw / {res['pork']['butts']} butts)")
    print(f"  Sausage: {res['sausage']['links']} links ({res['sausage']['lbs']} lbs / {res['sausage']['batches']} batches)")
