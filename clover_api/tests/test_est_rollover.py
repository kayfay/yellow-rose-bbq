#!/usr/bin/env python3
"""CI-executable regression test: Sunday 8:30 PM EST (Mon 01:30 UTC) must yield 0 Monday sales."""
import sqlite3
import tempfile
import unittest
from pathlib import Path

from clover_api.analytics.portion_transformer import get_daily_category_aggregates
from clover_api.analytics.hourly_actuals import build_payload


class TestEstRollover(unittest.TestCase):
    def test_sunday_evening_utc_rollover_never_leaks_to_monday(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "fixture.db"
            conn = sqlite3.connect(db)
            conn.execute(
                "CREATE TABLE orders (order_id TEXT PRIMARY KEY, created_time TEXT, total_usd REAL, state TEXT)"
            )
            conn.execute(
                "CREATE TABLE order_line_items (line_item_id TEXT PRIMARY KEY, order_id TEXT, item_name TEXT, quantity REAL, modifications TEXT, created_time TEXT)"
            )
            # 2026-11-09 01:30:00 UTC == Sunday 2026-11-08 20:30:00 EST (Monday is 2026-11-09)
            conn.execute(
                "INSERT INTO orders VALUES ('o1', '2026-11-09 01:30:00', 42.0, 'locked')"
            )
            conn.execute(
                "INSERT INTO order_line_items VALUES ('l1', 'o1', 'Brisket', 1000, '', '2026-11-09 01:30:00')"
            )
            # Open/unlocked order on Monday must also be excluded
            conn.execute(
                "INSERT INTO orders VALUES ('o2', '2026-11-09 16:00:00', 99.0, 'open')"
            )
            conn.execute(
                "INSERT INTO order_line_items VALUES ('l2', 'o2', 'Brisket', 1000, '', '2026-11-09 16:00:00')"
            )
            conn.commit()

            # 1. hourly_actuals
            ha = build_payload(conn)
            conn.close()
            self.assertIn("2026-11-08", ha["days"])
            self.assertNotIn("2026-11-09", ha["days"])
            self.assertAlmostEqual(float(ha["days"]["2026-11-08"]["total_sales_usd"]), 42.0)

            # 2. portion_transformer
            df = get_daily_category_aggregates(str(db))
            dates = {str(d) for d in df["date"].to_list()}
            self.assertIn("2026-11-08", dates)
            self.assertNotIn("2026-11-09", dates)


if __name__ == "__main__":
    unittest.main()
