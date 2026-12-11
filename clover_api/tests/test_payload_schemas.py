import json
import unittest
from pathlib import Path

ANALYTICS_DIR = Path(__file__).resolve().parent.parent / "analytics"

REQUIRED_KEYS = {
    "dashboard_payload.json": ("forecast",),
    "weather_payload.json": ("weather_stats", "units"),
    "event_payload.json": ("plotly_event_chart",),
    "shift_payload.json": ("plotly_heatmap",),
    "advanced_payload.json": ("sell_out_prediction_chart", "market_basket"),
    "predictive_payload.json": ("summary_kpis",),
    "historical_payload.json": ("historical_records",),
    "hourly_actuals.json": ("days", "weekday_baseline"),
    "daily_executive_brief.json": ("active_service_brief", "dow_baselines"),
    "quick_wind_alerts.json": ("active_alert", "recent_alerts"),
    "full_cogs.json": ("daily", "target_bands"),
    "menu_mix.json": ("status", "ticket_count"),
    "sync_status.json": ("last_synced_at", "status"),
}


class TestPayloadSchemas(unittest.TestCase):
    def test_public_analytics_payload_top_level_keys(self):
        for fname, keys in REQUIRED_KEYS.items():
            p = ANALYTICS_DIR / fname
            if not p.exists():
                continue
            data = json.loads(p.read_text(encoding="utf-8"))
            self.assertIsInstance(data, dict, f"{fname} root must be a JSON object")
            for k in keys:
                self.assertIn(k, data, f"{fname} missing required top-level key '{k}'")


if __name__ == "__main__":
    unittest.main()
