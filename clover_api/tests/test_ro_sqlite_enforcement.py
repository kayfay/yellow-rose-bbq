#!/usr/bin/env python3
"""Static AST/source check ensuring core read-only analytics scripts never open SQLite read-write."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
RO_MODULES = [
    "clover_api/analytics/advanced_analytics.py",
    "clover_api/analytics/anomaly_detector.py",
    "clover_api/analytics/arima_baseline.py",
    "clover_api/analytics/dashboard.py",
    "clover_api/analytics/event_impact.py",
    "clover_api/analytics/hourly_actuals.py",
    "clover_api/analytics/menu_mix.py",
    "clover_api/analytics/ml_model.py",
    "clover_api/analytics/portion_transformer.py",
    "clover_api/analytics/shift_forecast.py",
    "clover_api/analytics/time_series.py",
    "clover_api/analytics/weather_impact.py",
    "backend_router.py",
    "generate_historical_payload.py",
]


class TestReadOnlySqliteEnforcement(unittest.TestCase):
    def test_all_ro_analytics_modules_use_mode_ro(self):
        bare_connect = re.compile(r"sqlite3\.connect\([^\n]+")
        violations = []
        for rel in RO_MODULES:
            text = (ROOT / rel).read_text(encoding="utf-8")
            for m in bare_connect.finditer(text):
                call = m.group(0)
                if "mode=ro" not in call and ":memory:" not in call:
                    violations.append(f"{rel}: {call}")
        self.assertEqual(violations, [], "Found non-RO sqlite3.connect calls:\n" + "\n".join(violations))


if __name__ == "__main__":
    unittest.main()
