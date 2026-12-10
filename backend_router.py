import sqlite3
import json
from datetime import datetime
from clover_api.secure_config import DB_PATH, ANALYTICS_DIR

class DatabaseRouter:
    def __init__(self, db_path=DB_PATH):
        self.db_path = db_path
        self.dash_payload_path = ANALYTICS_DIR / "dashboard_payload.json"
        self.hist_payload_path = ANALYTICS_DIR / "historical_payload.json"

    def get_actual_sales(self, date: str, item: str):
        from pathlib import Path
        conn = sqlite3.connect(f"file:{Path(self.db_path).resolve()}?mode=ro", uri=True)
        cur = conn.cursor()
        # Ensure date format is YYYY-MM-DD
        try:
            parsed_date = datetime.strptime(date, "%m/%d/%Y").strftime("%Y-%m-%d")
        except ValueError:
            parsed_date = date

        escaped_item = str(item or "").lower().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        cur.execute("""
            SELECT SUM(quantity) 
            FROM order_line_items 
            WHERE date(created_time) = ? AND lower(item_name) LIKE ? ESCAPE '\\'
        """, (parsed_date, f"%{escaped_item}%"))
        res = cur.fetchone()[0]
        conn.close()

        # Fallback to historical_payload.json if SQLite line items are empty
        if res is None and self.hist_payload_path.exists():
            try:
                with open(self.hist_payload_path, 'r') as f:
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
            except Exception:
                pass

        return {
            "date": parsed_date,
            "item": item,
            "quantity": int(res) if res is not None else 0,
            "data_type": "ACTUAL"
        }

    def get_predicted_targets(self, date: str, item: str):
        try:
            parsed_date = datetime.strptime(date, "%m/%d/%Y").strftime("%Y-%m-%d")
        except:
            parsed_date = date
            
        with open(self.dash_payload_path, 'r') as f:
            dash = json.load(f)
            
        records = dash.get("forecast", {}).get("forecast_records", [])
        matched = next((r for r in records if r["date"] == parsed_date), None)
        
        qty = 0
        if matched:
            if item == "rosebuds":
                qty = matched.get("rosebuds_sold", 0)
                
        return {
            "date": parsed_date,
            "item": item,
            "quantity": qty,
            "data_type": "PREDICTED"
        }

    def get_intraday_summary(self, date: str, item: str):
        actuals = self.get_actual_sales(date, item)
        predicted = self.get_predicted_targets(date, item)
        
        return {
            "date": date,
            "item": item,
            "quantity": max(actuals["quantity"], predicted["quantity"]), # simple blend
            "data_type": "INTRADAY"
        }

def route_sales_query(selected_date: str, item: str):
    db = DatabaseRouter()
    
    try:
        parsed_selected = datetime.strptime(selected_date, "%m/%d/%Y")
    except:
        parsed_selected = datetime.strptime(selected_date, "%Y-%m-%d")
        
    current_date = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    
    if parsed_selected < current_date:
        data = db.get_actual_sales(date=selected_date, item=item)
    elif parsed_selected > current_date:
        data = db.get_predicted_targets(date=selected_date, item=item)
    else:
        data = db.get_intraday_summary(date=selected_date, item=item)
        
    return data

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 2:
        print(json.dumps(route_sales_query(sys.argv[1], sys.argv[2])))
