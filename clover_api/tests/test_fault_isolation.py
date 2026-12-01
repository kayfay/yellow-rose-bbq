import unittest

from clover_api.analytics.dow_baselines import compute_dow_baselines
from clover_api.analytics.menu_mix import build_menu_mix


class TestPipelineFaultIsolation(unittest.TestCase):
    def test_menu_mix_degrades_gracefully_on_missing_db(self):
        payload = build_menu_mix("/tmp/does_not_exist_yrb_12345.db")
        self.assertEqual(payload["status"], "limited_data")
        self.assertEqual(payload["ticket_count"], 0)
        self.assertIsInstance(payload["top_sides"], list)

    def test_dow_baselines_degrades_gracefully_on_empty_history(self):
        payload = compute_dow_baselines([])
        self.assertEqual(payload["weekdays"]["Mon"]["qualifying_days"], 0)
        self.assertTrue(payload["weekdays"]["Tue"]["limited_history"])
        self.assertGreater(payload["weekdays"]["Tue"]["baselines"]["pork_cooked"], 0)


if __name__ == "__main__":
    unittest.main()
