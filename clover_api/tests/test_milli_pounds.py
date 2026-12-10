#!/usr/bin/env python3
"""CI-executable boundary unit tests for Clover /1000.0 milli-pound normalization."""
import unittest
import polars as pl

from clover_api.analytics.portion_transformer import normalize_quantity


class TestMilliPounds(unittest.TestCase):
    def test_milli_pound_boundaries(self):
        df = pl.DataFrame(
            {
                "item_name": ["Brisket", "Brisket", "Brisket", "Brisket", "Brisket Sandwich", "Pulled Pork"],
                "quantity": [1.0, 99.0, 100.0, 500.0, 2.0, 1500.0],
            }
        )
        out = normalize_quantity(df)["normalized_quantity"].to_list()
        # quantity=1 on Brisket must stay 1.0 lb (never 0.001 lb!)
        self.assertAlmostEqual(out[0], 1.0, places=4)
        self.assertAlmostEqual(out[1], 99.0, places=4)
        self.assertAlmostEqual(out[2], 0.1, places=4)
        self.assertAlmostEqual(out[3], 0.5, places=4)
        self.assertAlmostEqual(out[4], 2.0, places=4)
        self.assertAlmostEqual(out[5], 1.5, places=4)


if __name__ == "__main__":
    unittest.main()
