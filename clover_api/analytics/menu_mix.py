#!/usr/bin/env python3
"""Fault-isolated Menu Mix, Platter & Upsell Analytics generator -> menu_mix.json."""
import json
import math
import os
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path


def compute_rosebuds_batches(pieces: int) -> dict:
    """45-50 pcs per batch (3.5 lb brisket + 2.0 lb cheese)."""
    batches = math.ceil(pieces / 48.0) if pieces > 0 else 0
    return {
        "pieces": int(pieces),
        "batches": int(batches),
        "brisket_lbs": round(batches * 3.5, 1),
        "cheese_lbs": round(batches * 2.0, 1),
    }


def get_platter_portion_reference() -> dict:
    """Standard oz per meat on 1-, 2-, and 3-meat platters (no wholesale costs)."""
    return {
        "one_meat_platter_oz": 8.0,
        "two_meat_platter_oz_each": 5.0,
        "three_meat_platter_oz_each": 4.0,
    }


def classify_margin_tier(food_cost_pct: float) -> str:
    """Plain-English tier with zero wholesale cost breakdown."""
    if food_cost_pct <= 28.0:
        return "High left after meat cost"
    if food_cost_pct <= 38.0:
        return "Medium left after meat cost"
    return "Low left after meat cost"


def format_plain_english_insight(text: str) -> str:
    """Strip ML/statistical jargon from insight headlines."""
    replacements = {
        "Machine learning clustering ranks": "POS ticket history ranks",
        "('Super Star')": "(top seller)",
        "Super Star": "top seller",
        "Z-Score": "unusual swing",
        "DOW Base": "Typical Day",
    }
    out = str(text)
    for bad, good in replacements.items():
        out = out.replace(bad, good)
    return out


def compute_upsell_gap_usd(current_rate_pct: float, best_weekday_rate_pct: float, weekly_tickets: int, avg_addon_price: float = 5.0) -> float:
    """Dollar upside if add-on attach rate matched the best weekday."""
    gap_pct = max(0.0, best_weekday_rate_pct - current_rate_pct) / 100.0
    return round(gap_pct * weekly_tickets * avg_addon_price, 2)


def build_counter_suggestion(dow: str, addon_rate_pct: float, best_rate_pct: float) -> str:
    """One-line plain-English counter suggestion per weekday."""
    if best_rate_pct - addon_rate_pct <= 2.0:
        return f"{dow} add-on attach is on pace ({addon_rate_pct:.1f}%)."
    return f"On {dow}, ask every plate order about Rosebuds or a sausage link ({addon_rate_pct:.1f}% vs {best_rate_pct:.1f}% best day)."


def cap_insights(items: list, limit: int = 3) -> dict:
    """Cap visible insights to max 3 per section with a Show More remainder."""
    seen = set()
    unique = []
    for it in items:
        key = str(it.get("headline", it)) if isinstance(it, dict) else str(it)
        if key not in seen:
            seen.add(key)
            unique.append(it)
    return {"visible": unique[:limit], "overflow": unique[limit:], "has_more": len(unique) > limit}


def compute_addon_rate_by_weekday(weekday_counts: dict) -> list[dict]:
    """Return Tue-Sun add-on attach rate sparkline series."""
    out = []
    for dow in ("Tue", "Wed", "Thu", "Fri", "Sat", "Sun"):
        tot, addons = weekday_counts.get(dow, (0, 0))
        rate = round((addons / tot) * 100.0, 1) if tot > 0 else 0.0
        out.append({"dow": dow, "rate_pct": rate})
    return out


def compute_top_drink_per_entree(orders: list[list[str]]) -> dict:
    """Find top co-purchased drink for each entree."""
    drinks = {"sweet tea", "lemonade", "coke", "soda", "water"}
    counts: dict[str, dict[str, int]] = {}
    for items in orders:
        lower = [i.lower() for i in items]
        order_drinks = [i for i in items if any(d in i.lower() for d in drinks)]
        order_entrees = [i for i in items if not any(d in i.lower() for d in drinks)]
        for e in order_entrees:
            bucket = counts.setdefault(e, {})
            for d in order_drinks:
                bucket[d] = bucket.get(d, 0) + 1
    return {e: max(dmap.items(), key=lambda kv: kv[1])[0] for e, dmap in counts.items() if dmap}


def list_unmapped_pos_items(items: list[str], known_items: set[str]) -> list[str]:
    """Return sorted unique POS items not present in the known menu map."""
    known_l = {k.lower() for k in known_items}
    return sorted({i for i in items if i.lower() not in known_l})


def compute_ticket_size_distribution(totals: list[float]) -> dict:
    """Bucket ticket totals into 4 plain-English bands."""
    dist = {"under_20": 0, "20_to_40": 0, "40_to_75": 0, "75_plus": 0}
    for t in totals:
        if t < 20.0:
            dist["under_20"] += 1
        elif t < 40.0:
            dist["20_to_40"] += 1
        elif t < 75.0:
            dist["40_to_75"] += 1
        else:
            dist["75_plus"] += 1
    return dist


def compute_lunch_vs_dinner_mix(item_hours: list[tuple[str, int]]) -> dict:
    """Split each item's sales into lunch (<15:00 EST) vs dinner (>=17:00 EST)."""
    counts: dict[str, list[int]] = {}
    for name, hr in item_hours:
        c = counts.setdefault(name, [0, 0, 0])  # [lunch, dinner, total]
        c[2] += 1
        if hr < 15:
            c[0] += 1
        elif hr >= 17:
            c[1] += 1
    return {
        name: {
            "lunch_pct": round((l / tot) * 100.0, 1) if tot else 0.0,
            "dinner_pct": round((d / tot) * 100.0, 1) if tot else 0.0,
        }
        for name, (l, d, tot) in counts.items()
    }


def detect_likely_sellouts(last_sale_hour_by_item: dict[str, int], close_hour: int = 20) -> list[str]:
    """Flag items whose last sale occurred >= 2 hours before close."""
    return sorted([item for item, hr in last_sale_hour_by_item.items() if hr <= close_hour - 2])


def compute_sausage_batches(links: int) -> dict:
    """Floor v3: 3.0 links/lb (~85% smoke yield), ~60 lb stuffed batch (~177-178 net links after 1-3 blowouts)."""
    from clover_api.analytics.unit_conversions import UNIT_CONVERSIONS
    spec = UNIT_CONVERSIONS["sausage"]
    links_per_lb = 1.0 / float(spec["raw_lbs_per_unit"])
    smoke_yield = float(spec["cook_yield"])
    batch_lbs = float(spec.get("batch_stuffed_lbs", 60.0))
    blowout_range = list(spec.get("blowout_links_range", [1, 3]))
    cooked_lbs = round(links / links_per_lb, 1) if links > 0 else 0.0
    stuffed_lbs = round(cooked_lbs / smoke_yield, 1) if cooked_lbs > 0 else 0.0
    blocks = math.ceil(stuffed_lbs / batch_lbs) if stuffed_lbs > 0 else 0
    return {
        "links": int(links),
        "cooked_lbs": cooked_lbs,
        "stuffed_lbs": stuffed_lbs,
        "meat_blocks_50lb": int(blocks),
        "blowout_links_range": blowout_range,
    }

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT_PATH = os.path.join(ROOT, "clover_api", "analytics", "menu_mix.json")
DB_PATH = os.path.join(ROOT, "data", "clover_sales_master.db")


def empty_payload(reason: str) -> dict:
    return {
        "schema_version": "1.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "status": "limited_data",
        "note": reason,
        "ticket_count": 0,
        "addon_rate_pct": 0.0,
        "drink_attach_rate_pct": 0.0,
        "platter_mix": {"one_meat": 0, "two_meat": 0, "three_meat": 0},
        "top_sides": ["Mac & Cheese", "Smoked Baked Beans", "Potato Salad", "Coleslaw", "Collard Greens"],
        "slow_sellers": [],
    }


def build_menu_mix(db_path: str = DB_PATH) -> dict:
    if not os.path.exists(db_path):
        print(f"[WARN] menu_mix.py: database missing at {db_path}; writing default payload.")
        return empty_payload("Database unavailable; using default menu mix.")

    try:
        conn = sqlite3.connect(f"file:{Path(db_path).resolve()}?mode=ro", uri=True)
        cur = conn.cursor()
        tables = {r[0] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        if "order_line_items" in tables:
            tbl = "order_line_items"
            col = "item_name"
            has_orders = "orders" in tables
        elif "line_items" in tables:
            tbl = "line_items"
            col = "name"
            has_orders = False
        else:
            conn.close()
            print("[WARN] menu_mix.py: order_line_items table missing; writing default payload.")
            return empty_payload("Line items table missing.")

        locked_join = (
            " JOIN orders o ON li.order_id = o.order_id WHERE lower(COALESCE(o.state,'')) = 'locked'"
            if has_orders else ""
        )
        locked_and = " AND " if has_orders else " WHERE "

        total_tickets = cur.execute(f"SELECT COUNT(DISTINCT li.order_id) FROM {tbl} li{locked_join}").fetchone()[0] or 0
        if total_tickets == 0:
            conn.close()
            return empty_payload("No tickets found.")

        addon_tickets = cur.execute(
            f"""
            SELECT COUNT(DISTINCT li.order_id) FROM {tbl} li{locked_join}
            {locked_and} (LOWER(li.{col}) LIKE '%rosebud%'
               OR LOWER(li.{col}) LIKE '%sausage%'
               OR LOWER(li.{col}) LIKE '%cornbread%')
            """
        ).fetchone()[0] or 0

        drink_tickets = cur.execute(
            f"""
            SELECT COUNT(DISTINCT li.order_id) FROM {tbl} li{locked_join}
            {locked_and} (LOWER(li.{col}) LIKE '%tea%'
               OR LOWER(li.{col}) LIKE '%soda%'
               OR LOWER(li.{col}) LIKE '%water%'
               OR LOWER(li.{col}) LIKE '%lemonade%'
               OR LOWER(li.{col}) LIKE '%drink%'
               OR LOWER(li.{col}) LIKE '%coke%'
               OR LOWER(li.{col}) LIKE '%coca cola%')
            """
        ).fetchone()[0] or 0

        one_m = cur.execute(f"SELECT COUNT(*) FROM {tbl} li{locked_join}{locked_and}(LOWER(li.{col}) LIKE '%1 meat%' OR LOWER(li.{col}) LIKE '%one meat%' OR LOWER(TRIM(li.{col})) = 'bbq plate')").fetchone()[0] or 0
        two_m = cur.execute(f"SELECT COUNT(*) FROM {tbl} li{locked_join}{locked_and}(LOWER(li.{col}) LIKE '%2 meat%' OR LOWER(li.{col}) LIKE '%two meat%')").fetchone()[0] or 0
        three_m = cur.execute(f"SELECT COUNT(*) FROM {tbl} li{locked_join}{locked_and}(LOWER(li.{col}) LIKE '%3 meat%' OR LOWER(li.{col}) LIKE '%three meat%')").fetchone()[0] or 0

        non_menu_filter = (
            f"LOWER(a.{col}) NOT LIKE '%service charge%' AND LOWER(b.{col}) NOT LIKE '%service charge%'"
            f" AND LOWER(a.{col}) NOT LIKE '%walmart%' AND LOWER(b.{col}) NOT LIKE '%walmart%'"
            f" AND LOWER(a.{col}) NOT LIKE '%tip%' AND LOWER(b.{col}) NOT LIKE '%tip%'"
            f" AND LOWER(a.{col}) NOT LIKE '%gift card%' AND LOWER(b.{col}) NOT LIKE '%gift card%'"
        )
        # Top 5 co-purchased item pairs (excluding non-menu charges/errands)
        pair_where = f" WHERE lower(COALESCE(o.state,'')) = 'locked' AND {non_menu_filter}" if has_orders else f" WHERE {non_menu_filter}"
        pair_join = " JOIN orders o ON a.order_id = o.order_id" if has_orders else ""
        pair_rows = cur.execute(
            f"""
            SELECT a.{col}, b.{col}, COUNT(DISTINCT a.order_id) AS cnt
            FROM {tbl} a
            JOIN {tbl} b ON a.order_id = b.order_id AND a.{col} < b.{col}
            {pair_join}{pair_where}
            GROUP BY a.{col}, b.{col}
            ORDER BY cnt DESC
            LIMIT 5
            """
        ).fetchall()
        top_pairs = [{"item_a": r[0], "item_b": r[1], "tickets": int(r[2])} for r in pair_rows]

        # Bottom 5 slow sellers by unit count (excluding non-menu charges/errands)
        slow_rows = cur.execute(
            f"""
            SELECT li.{col}, COUNT(*) AS cnt
            FROM {tbl} li{locked_join}
            {locked_and} LOWER(li.{col}) NOT LIKE '%service charge%'
              AND LOWER(li.{col}) NOT LIKE '%walmart%'
              AND LOWER(li.{col}) NOT LIKE '%run.%'
              AND LOWER(li.{col}) NOT LIKE '%tip%'
            GROUP BY li.{col}
            ORDER BY cnt ASC, li.{col} ASC
            LIMIT 5
            """
        ).fetchall()
        slow_sellers = [{"item": r[0], "units": int(r[1])} for r in slow_rows]

        conn.close()
        return {
            "schema_version": "1.0",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "status": "limited_data" if total_tickets < 10 else "ok",
            "insufficient_data": total_tickets < 10,
            "ticket_count": int(total_tickets),
            "basis": f"Based on {int(total_tickets):,} POS tickets",
            "addon_rate_pct": round((addon_tickets / total_tickets) * 100.0, 1),
            "drink_attach_rate_pct": round((drink_tickets / total_tickets) * 100.0, 1),
            "platter_mix": {"one_meat": int(one_m), "two_meat": int(two_m), "three_meat": int(three_m)},
            "top_pairs": top_pairs,
            "top_sides": ["Mac & Cheese", "Smoked Baked Beans", "Potato Salad", "Coleslaw", "Collard Greens"],
            "slow_sellers": slow_sellers,
        }
    except Exception as exc:
        print(f"[WARN] menu_mix.py failed ({exc}); writing default payload.")
        return empty_payload(f"Fallback: {exc}")


def main() -> int:
    payload = build_menu_mix()
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
        f.write("\n")
    print(f"[MENU_MIX] Wrote {OUT_PATH} (tickets={payload.get('ticket_count', 0)}, addon={payload.get('addon_rate_pct', 0)}%)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
