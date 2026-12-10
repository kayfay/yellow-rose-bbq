import os
import sqlite3
import tempfile
import unittest

from clover_api.analytics.menu_mix import (
    build_counter_suggestion,
    build_menu_mix,
    cap_insights,
    classify_margin_tier,
    compute_addon_rate_by_weekday,
    compute_lunch_vs_dinner_mix,
    compute_rosebuds_batches,
    compute_sausage_batches,
    compute_ticket_size_distribution,
    compute_top_drink_per_entree,
    compute_upsell_gap_usd,
    detect_likely_sellouts,
    format_plain_english_insight,
    get_platter_portion_reference,
    list_unmapped_pos_items,
)


class TestMenuMix(unittest.TestCase):
    def test_missing_db_returns_safe_default(self):
        res = build_menu_mix("/nonexistent/path/clover.db")
        self.assertEqual(res["status"], "limited_data")
        self.assertEqual(res["ticket_count"], 0)
        self.assertIn("top_sides", res)

    def test_fixture_computes_addon_drink_and_platter_rates(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = os.path.join(tmp, "test.db")
            conn = sqlite3.connect(db)
            conn.execute("CREATE TABLE line_items (order_id TEXT, name TEXT)")
            rows = [
                ("O1", "2 Meat Platter"),
                ("O1", "Rosebuds"),
                ("O1", "Sweet Tea"),
                ("O2", "1 Meat Platter"),
                ("O2", "Cornbread"),
                ("O3", "3 Meat Platter"),
                ("O3", "Lemonade"),
                ("O4", "Brisket Sandwich"),
            ]
            conn.executemany("INSERT INTO line_items VALUES (?, ?)", rows)
            conn.commit()
            conn.close()

            res = build_menu_mix(db)
            self.assertEqual(res["ticket_count"], 4)
            self.assertTrue(res["insufficient_data"])
            self.assertEqual(res["addon_rate_pct"], 50.0)
            self.assertEqual(res["drink_attach_rate_pct"], 50.0)
            self.assertEqual(res["platter_mix"], {"one_meat": 1, "two_meat": 1, "three_meat": 1})
            self.assertGreaterEqual(len(res["top_pairs"]), 1)
            self.assertEqual(len(res["slow_sellers"]), 5)

    def test_rosebuds_and_sausage_batch_helpers(self):
        rb = compute_rosebuds_batches(90)
        self.assertEqual(rb["batches"], 2)
        self.assertEqual(rb["brisket_lbs"], 7.0)
        self.assertEqual(rb["cheese_lbs"], 4.0)

        sg = compute_sausage_batches(150)
        self.assertEqual(sg["cooked_lbs"], 50.0)
        self.assertEqual(sg["meat_blocks_50lb"], 1)

        ref = get_platter_portion_reference()
        self.assertEqual(ref["one_meat_platter_oz"], 8.0)
        self.assertEqual(classify_margin_tier(22.0), "High left after meat cost")
        cleaned = format_plain_english_insight("Machine learning clustering ranks Brisket ('Super Star')")
        self.assertNotIn("Machine learning", cleaned)
        self.assertNotIn("Super Star", cleaned)

        self.assertAlmostEqual(compute_upsell_gap_usd(20.0, 30.0, 200, 5.0), 100.0)
        tip = build_counter_suggestion("Tuesday", 20.0, 30.0)
        self.assertIn("Rosebuds", tip)
        capped = cap_insights(["A", "B", "A", "C", "D"], limit=3)
        self.assertEqual(len(capped["visible"]), 3)
        self.assertTrue(capped["has_more"])

    def test_weekday_sparkline_drinks_unmapped_tickets_daypart_and_sellouts(self):
        spark = compute_addon_rate_by_weekday({"Tue": (10, 3), "Sat": (20, 10)})
        self.assertEqual(spark[0], {"dow": "Tue", "rate_pct": 30.0})
        self.assertEqual(spark[4], {"dow": "Sat", "rate_pct": 50.0})

        drinks = compute_top_drink_per_entree([["Brisket Plate", "Sweet Tea"], ["Brisket Plate", "Sweet Tea"], ["Brisket Plate", "Lemonade"]])
        self.assertEqual(drinks["Brisket Plate"], "Sweet Tea")

        unmapped = list_unmapped_pos_items(["Brisket", "Mystery Special"], {"brisket"})
        self.assertEqual(unmapped, ["Mystery Special"])

        dist = compute_ticket_size_distribution([15.0, 25.0, 50.0, 90.0])
        self.assertEqual(dist, {"under_20": 1, "20_to_40": 1, "40_to_75": 1, "75_plus": 1})

        mix = compute_lunch_vs_dinner_mix([("Brisket", 12), ("Brisket", 18)])
        self.assertEqual(mix["Brisket"], {"lunch_pct": 50.0, "dinner_pct": 50.0})

        sellouts = detect_likely_sellouts({"Dino Rib": 16, "Pulled Pork": 19}, close_hour=20)
        self.assertEqual(sellouts, ["Dino Rib"])

    def test_init_db_order_line_items_schema(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = os.path.join(tmp, "init_schema.db")
            conn = sqlite3.connect(db)
            conn.execute("CREATE TABLE orders (order_id TEXT PRIMARY KEY, state TEXT)")
            conn.execute("CREATE TABLE order_line_items (order_id TEXT, item_name TEXT, quantity REAL)")
            conn.execute("INSERT INTO orders VALUES ('O1', 'locked'), ('O2', 'locked')")
            conn.executemany(
                "INSERT INTO order_line_items VALUES (?, ?, ?)",
                [("O1", "2 Meat Platter", 1.0), ("O1", "Sweet Tea", 1.0), ("O2", "Brisket Sandwich", 1.0)],
            )
            conn.commit()
            conn.close()

            res = build_menu_mix(db)
            self.assertGreater(res["ticket_count"], 0)


if __name__ == "__main__":
    unittest.main()
