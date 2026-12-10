import unittest

from scripts.hourly_quick_wind_detector import (
    compute_hourly_baselines,
    format_hour_12_est,
)


class TestQuickWindAlerts(unittest.TestCase):
    def test_format_hour_12_est(self):
        self.assertEqual(format_hour_12_est(0), "12:00 AM EST")
        self.assertEqual(format_hour_12_est(12), "12:00 PM EST")
        self.assertEqual(format_hour_12_est(14), "2:00 PM EST")

    def test_compute_hourly_baselines_zero_division_guard(self):
        # Empty / zero-count buckets must not raise ZeroDivisionError
        baselines = compute_hourly_baselines({})
        self.assertIsInstance(baselines, dict)

        sample = {
            "2026-12-01": {
                "12": {"orders": 10, "sales": 450.0},
                "13": {"orders": 0, "sales": 0.0},
            }
        }
        baselines_populated = compute_hourly_baselines(sample)
        self.assertIsInstance(baselines_populated, dict)


if __name__ == "__main__":
    unittest.main()
