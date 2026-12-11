"""Yellow Rose BBQ — Sales & Forecast Router (moved from root backend_router.py)."""
import json
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

from clover_api.secure_config import ANALYTICS_DIR, DB_PATH


def _parse_iso_date(date_str: str) -> str:
    try:
        return datetime.strptime(date_str, "%m/%d/%Y").strftime("%Y-%m-%d")
    except ValueError:
        return date_str


class DatabaseRouter:
    def __init__(self, db_path=DB_PATH):
        self.db_path = db_path
        self.dash_payload_path = ANALYTICS_DIR / "dashboard_payload.json"
        self.hist_payload_path = ANALYTICS_DIR / "historical_payload.json"

    def get_actual_sales(self, date: str, item: str):
        parsed_date = _parse_iso_date(date)
        conn = sqlite3.connect(f"file:{Path(self.db_path).resolve()}?mode=ro", uri=True)
        try:
            cur = conn.cursor()
            escaped_item = str(item or "").lower().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            cur.execute(
                """
                SELECT SUM(CASE WHEN quantity >= 100.0 THEN quantity / 1000.0 ELSE quantity END)
                FROM order_line_items
                WHERE date(created_time) = ? AND lower(item_name) LIKE ? ESCAPE '\\'
                """,
                (parsed_date, f"%{escaped_item}%"),
            )
            res = cur.fetchone()[0]
        finally:
            conn.close()

        if res is None and self.hist_payload_path.exists():
            try:
                with open(self.hist_payload_path, "r", encoding="utf-8") as f:
                    hist_data = json.load(f)
                recs = hist_data.get("historical_records", [])
                matched = next((r for r in recs if r.get("date") == parsed_date), None)
                if matched:
                    item_low = item.lower()
                    if "rosebud" in item_low:
                        res = matched.get("rosebuds_sold", 0)
                    elif "taco" in item_low:
                        res = matched.get("tacos_sold", 0)
                    elif "brisket" in item_low:
                        res = matched.get("brisket_raw_lbs", 0)
                    elif "pork" in item_low:
                        res = matched.get("pork_shoulder_raw_lbs", 0)
                    elif "sausage" in item_low:
                        res = matched.get("sausage_lbs", 0)
                    elif "rib" in item_low:
                        res = matched.get("pork_ribs_racks", 0)
            except Exception as exc:
                print(f"[WARN] DatabaseRouter historical fallback failed: {exc}", file=sys.stderr)

        return {
            "date": parsed_date,
            "item": item,
            "quantity": int(res) if res is not None else 0,
            "data_type": "ACTUAL",
        }

    def get_predicted_targets(self, date: str, item: str):
        parsed_date = _parse_iso_date(date)
        with open(self.dash_payload_path, "r", encoding="utf-8") as f:
            dash = json.load(f)

        records = dash.get("forecast", {}).get("forecast_records", [])
        matched = next((r for r in records if r.get("date") == parsed_date), None)

        qty = 0
        if matched and item == "rosebuds":
            qty = matched.get("rosebuds_sold", 0)

        return {
            "date": parsed_date,
            "item": item,
            "quantity": qty,
            "data_type": "PREDICTED",
        }

    def get_intraday_summary(self, date: str, item: str):
        actuals = self.get_actual_sales(date, item)
        predicted = self.get_predicted_targets(date, item)
        return {
            "date": date,
            "item": item,
            "quantity": max(actuals["quantity"], predicted["quantity"]),
            "data_type": "INTRADAY",
        }


def route_sales_query(selected_date: str, item: str):
    db = DatabaseRouter()
    try:
        parsed_selected = datetime.strptime(selected_date, "%m/%d/%Y")
    except ValueError:
        parsed_selected = datetime.strptime(selected_date, "%Y-%m-%d")

    current_date = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    if parsed_selected < current_date:
        return db.get_actual_sales(date=selected_date, item=item)
    if parsed_selected > current_date:
        return db.get_predicted_targets(date=selected_date, item=item)
    return db.get_intraday_summary(date=selected_date, item=item)
