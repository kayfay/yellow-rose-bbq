import sqlite3
import json
import os
from collections import defaultdict
from datetime import datetime
from clover_api.analytics.food_cost_engine import record_batch_cost, meat_cost_pct
from clover_api.analytics.unit_conversions import UNIT_CONVERSIONS
from clover_api.tz_utils import utc_to_et_date_str

DB_PATH = 'data/clover_sales_master.db' if os.path.exists('data/clover_sales_master.db') else 'clover_api/data/clover_sales.db'
conn = sqlite3.connect(f"file:{os.path.abspath(DB_PATH)}?mode=ro", uri=True)
cursor = conn.cursor()

# Bucket all locked orders strictly by America/New_York date
cursor.execute("SELECT created_time, total_usd FROM orders WHERE created_time IS NOT NULL AND lower(COALESCE(state,'')) = 'locked'")
daily_revenue = defaultdict(float)
for ts, total_usd in cursor.fetchall():
    try:
        daily_revenue[utc_to_et_date_str(ts)] += float(total_usd or 0.0)
    except Exception as exc:
        print(f"[WARN] Skipping malformed order timestamp {ts!r}: {exc}")
        continue

# Bucket all locked line items strictly by America/New_York date using normalized SUM(quantity)
cursor.execute("""
    SELECT l.created_time, l.item_name, l.quantity, l.price_usd, COALESCE(l.modifications, '')
    FROM order_line_items l
    INNER JOIN orders o ON l.order_id = o.order_id
    WHERE l.created_time IS NOT NULL AND l.item_name IS NOT NULL
      AND lower(COALESCE(o.state,'')) = 'locked'
""")
daily_items = defaultdict(lambda: defaultdict(lambda: [0.0, 0.0]))
for ts, item_name, raw_qty, price_usd, mods in cursor.fetchall():
    try:
        d_et = utc_to_et_date_str(ts)
    except Exception as exc:
        print(f"[WARN] Skipping malformed line-item timestamp {ts!r}: {exc}")
        continue
    raw_f = float(raw_qty) if raw_qty is not None else 1.0
    is_milli = raw_f >= 100.0
    q = (raw_f / 1000.0) if is_milli else raw_f
    key = (item_name, str(mods or ""), is_milli)
    daily_items[d_et][key][0] += q
    daily_items[d_et][key][1] += float(price_usd or 0.0)

dates = sorted(daily_revenue.keys())

historical_records = []

for d in dates:
    day_name = datetime.strptime(d, '%Y-%m-%d').strftime('%a')
    revenue = daily_revenue[d]
    items = [(k[0], k[1], k[2], v[0], v[1]) for k, v in daily_items[d].items()]
    
    tacos_sold = 0
    rosebuds_sold = 0
    pork_ribs_racks = 0
    beef_dino_ribs = 0
    
    cooked_brisket_lbs = 0
    cooked_pork_lbs = 0
    cooked_turkey_lbs = 0
    sausage_lbs = 0
    
    for item_name, mods, is_milli, qty, _ in items:
        name = f"{item_name} {mods}".lower()
        
        # Exact counts
        if "taco" in name or "quesabirria" in name:
            taco_units = qty * 2 if "plate" in name else qty
            tacos_sold += taco_units
            cooked_brisket_lbs += taco_units * 0.125
        if "rosebud" in name:
            rosebuds_sold += qty
            cooked_brisket_lbs += qty * 0.1
        if "dino" in name or "beef rib" in name:
            beef_dino_ribs += qty
        if "pork spare" in name or "pork rib" in name:
            if "half" in name:
                pork_ribs_racks += qty * 0.5
            elif "full" in name or "rack" in name:
                pork_ribs_racks += qty
            else:
                pork_ribs_racks += qty * 0.25 # assume plate portion
                
        # Meat weight approximations: preserve by-weight (milli-lb) quantities directly in lbs
        is_unit_item = any(w in name for w in ("sandwich", "melt", "quesadilla", "grilled cheese", "plate", "platter"))
        if "brisket" in name and "taco" not in name and "rosebud" not in name and "2 meat" not in name and "3 meat" not in name and "trinity" not in name and "bbq plate" not in name:
            cooked_brisket_lbs += qty if (is_milli and not is_unit_item) else (qty * 0.406)
        if "pork" in name and "rib" not in name and "2 meat" not in name and "3 meat" not in name and "trinity" not in name and "bbq plate" not in name:
            cooked_pork_lbs += qty if (is_milli and not is_unit_item) else (qty * 0.484)
        if "turkey" in name:
            cooked_turkey_lbs += qty if (is_milli and not is_unit_item) else (qty * (0.422 if "sandwich" in name else 0.375))
        if "sausage" in name and "3 meat" not in name and "trinity" not in name:
            sausage_lbs += qty if (is_milli and not is_unit_item) else (qty * 0.33)
            
        # Platters
        if "2 meat" in name:
            cooked_brisket_lbs += qty * 0.25
            cooked_pork_lbs += qty * 0.25
        if "3 meat" in name or "trinity" in name:
            cooked_brisket_lbs += qty * 0.25
            cooked_pork_lbs += qty * 0.25
            sausage_lbs += qty * 0.25
            pork_ribs_racks += qty * 0.15
        if "bbq plate" in name:
            cooked_brisket_lbs += qty * 0.3
            cooked_pork_lbs += qty * 0.1

    # Base baseline amounts if too low (never apply floors on closed Mondays or partial <$500 days)
    base_rev = 2000
    rev_multiplier = max(1.0, revenue / base_rev)
    if day_name == "Mon" or revenue < 500.0:
        brisket_raw = cooked_brisket_lbs / UNIT_CONVERSIONS["brisket"]["cook_yield"] if day_name != "Mon" else 0.0
        pork_raw = cooked_pork_lbs / UNIT_CONVERSIONS["pork_butt"]["cook_yield"] if day_name != "Mon" else 0.0
        sausage_final = sausage_lbs if day_name != "Mon" else 0.0
    else:
        brisket_raw = max(40.0, cooked_brisket_lbs / 0.40) * (1 if cooked_brisket_lbs > 10 else rev_multiplier)
        pork_raw = max(24.0, cooked_pork_lbs / 0.60) * (1 if cooked_pork_lbs > 5 else rev_multiplier)
        sausage_final = max(20.0, sausage_lbs) * (1 if sausage_lbs > 5 else rev_multiplier)
    
    DOW_BASELINE_REV = {
        "Mon": 0.0,
        "Tue": 3689.0,
        "Wed": 3050.0,
        "Thu": 3900.0,
        "Fri": 5100.0,
        "Sat": 6200.0,
        "Sun": 4650.0
    }
    baseline_pred_rev = DOW_BASELINE_REV.get(day_name, 3900.0)

    historical_records.append({
        "date": d,
        "day_name": day_name,
        "actual_revenue": round(revenue, 2),
        "predicted_revenue": round(baseline_pred_rev, 2),
        "brisket_raw_lbs": round(brisket_raw, 1),
        "pork_shoulder_raw_lbs": round(pork_raw, 1),
        "sausage_lbs": round(sausage_final, 1),
        "tacos_sold": tacos_sold,
        "rosebuds_sold": rosebuds_sold,
        "pork_ribs_racks": round(pork_ribs_racks, 1),
        "beef_dino_ribs": round(beef_dino_ribs, 1),
        "turkey_cooked_lbs": round(cooked_turkey_lbs, 1) if day_name != "Mon" else 0.0,
        "turkey_raw_lbs": round(cooked_turkey_lbs / UNIT_CONVERSIONS["turkey"]["cook_yield"], 1) if day_name != "Mon" else 0.0,
        "is_historical": True, "data_type": "ACTUAL"
    })

hist_file = 'clover_api/analytics/historical_payload.json'
existing_records = []
if os.path.exists(hist_file):
    try:
        with open(hist_file, 'r', encoding='utf-8') as f:
            existing_data = json.load(f)
            existing_records = existing_data.get('historical_records', [])
    except Exception:
        existing_records = []

# Merge existing records with newly computed records
records_by_date = {r['date']: r for r in existing_records}
for r in historical_records:
    records_by_date[r['date']] = r

combined_records = list(records_by_date.values())
combined_records.sort(key=lambda x: x.get('date', ''))

if len(combined_records) == 0:
    print("[SAFETY GUARD] No historical records found in SQLite orders table. Preserving existing historical_payload.json.")
else:
    # Enrich all records with MultiMeatForecaster predictions for yield comparisons
    try:
        from scripts.meat_forecast import MultiMeatForecaster
        engine = MultiMeatForecaster(safety_buffer_pct=0.10)
        for r in combined_records:
            d = r['date']
            pred = engine.predict_day(d)
            r['predicted_revenue'] = pred['predicted_revenue']
            r['predicted_brisket_raw_lbs'] = pred['brisket']['raw_prep_lbs']
            r['predicted_brisket_cooked_lbs'] = pred['brisket']['cooked_usable_lbs']
            r['predicted_pork_raw_lbs'] = pred['pork']['raw_prep_lbs']
            r['predicted_pork_cooked_lbs'] = pred['pork']['cooked_usable_lbs']
            r['predicted_sausage_lbs'] = pred['sausage']['lbs']
            r['predicted_sausage_links'] = pred['sausage']['links']
            r['predicted_pork_ribs_racks'] = pred['pork_ribs']['racks']
            r['predicted_beef_dino_ribs'] = pred['beef_dino_ribs']['ribs']
            r['predicted_turkey_cooked_lbs'] = pred['turkey']['cooked_usable_lbs']
            r['predicted_turkey_raw_lbs'] = pred['turkey']['raw_prep_lbs']
            r['predicted_tacos_sold'] = pred['tacos_sold']
            r['predicted_rosebuds_sold'] = pred['rosebuds_sold']
            r['predicted_total_cooked_lbs'] = round(pred['brisket']['cooked_usable_lbs'] + pred['pork']['cooked_usable_lbs'], 1)

            # Store actual measured yields
            act_b_raw = r.get('brisket_raw_lbs', 0.0)
            act_p_raw = r.get('pork_shoulder_raw_lbs', 0.0)
            act_s_lbs = r.get('sausage_lbs', 0.0)
            r['actual_brisket_raw_lbs'] = act_b_raw
            r['actual_brisket_cooked_lbs'] = round(act_b_raw * UNIT_CONVERSIONS["brisket"]["cook_yield"], 1)
            r['actual_pork_shoulder_raw_lbs'] = act_p_raw
            r['actual_pork_cooked_lbs'] = round(act_p_raw * UNIT_CONVERSIONS["pork_butt"]["cook_yield"], 1)
            r['actual_sausage_lbs'] = act_s_lbs
            r['actual_sausage_links'] = int(round(act_s_lbs * 3))
            r['actual_pork_ribs_racks'] = r.get('pork_ribs_racks', 0.0)
            r['actual_beef_dino_ribs'] = r.get('beef_dino_ribs', 0.0)
            turk_raw = r.get('turkey_raw_lbs', 0.0)
            turk_cooked = r.get('turkey_cooked_lbs', 0.0) or (turk_raw * UNIT_CONVERSIONS["turkey"]["cook_yield"])
            r['actual_turkey_cooked_lbs'] = round(turk_cooked, 1) if r.get('day_name') != 'Mon' else 0.0
            r['actual_tacos_sold'] = r.get('tacos_sold', 0)
            r['actual_rosebuds_sold'] = r.get('rosebuds_sold', 0)
            r['actual_total_cooked_lbs'] = round(r['actual_brisket_cooked_lbs'] + r['actual_pork_cooked_lbs'], 1)
    except Exception as e:
        print(f"[WARN] Failed to enrich historical records with MultiMeatForecaster: {e}")

    # Batch meat cost per day from raw lbs x invoice price (never revenue x a ratio).
    for r in combined_records:
        rev = r.get('actual_revenue', r.get('predicted_revenue', 0)) or 0
        closed = r.get('day_name') == 'Mon' or rev < 500  # closed or partial days carry floor lbs (40 lb brisket), not real prep; matches insight engine's >500 rule
        r['estimated_cogs_usd'] = 0.0 if closed else round(record_batch_cost(r), 2)
        r['estimated_food_cost_pct'] = None if closed else meat_cost_pct(r['estimated_cogs_usd'], rev)

    with open(hist_file, 'w', encoding='utf-8') as f:
        json.dump({"historical_records": combined_records}, f, indent=2)
    print(f"Generated and enriched {len(combined_records)} historical records in {hist_file}")
