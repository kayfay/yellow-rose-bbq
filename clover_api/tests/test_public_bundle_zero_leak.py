#!/usr/bin/env python3
"""CI-executable regression tests for public-bundle zero-leak & dev-server path blocking."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent


class TestPublicBundleZeroLeak(unittest.TestCase):
    def test_payloads_js_has_zero_leaks_and_meets_budget(self):
        p = ROOT / "clover_api" / "analytics" / "payloads.js"
        self.assertTrue(p.exists(), "payloads.js must exist")
        size_kb = p.stat().st_size / 1024.0
        self.assertLessEqual(size_kb, 750.0, f"payloads.js ({size_kb:.1f} KB) exceeds 750 KB budget")
        text = p.read_text(encoding="utf-8", errors="ignore")
        for forbidden in (
            "CLOVER_API_KEY",
            "DATA_VAULT_KEY",
            "91714857",
            "yellow_rose_bbq_cogs.csv",
            "plate_cost_vault_enc",
            '"bakery_cost"',
            '"sides_cost"',
            '"packaging_cost"',
            '"spices_rubs_cost"',
        ):
            self.assertNotIn(forbidden, text, f"Forbidden token leaked in payloads.js: {forbidden}")

    def test_recipe_bom_json_has_no_raw_wholesale_protein_rates(self):
        bom = json.loads((ROOT / "clover_api" / "analytics" / "recipe_bom.json").read_text(encoding="utf-8"))
        self.assertEqual(bom.get("protein_raw_cost_per_lb"), {})
        self.assertEqual(bom.get("floor_spec_version"), "v3")

    def test_shared_http_security_blocks_encoded_and_sensitive_paths(self):
        from scripts.shared_http_security import is_forbidden_path

        for bad in (
            "/.env",
            "/%2eenv",
            "/%2e%2e/.env",
            "/clover_api/analytics/plate_cost_explorer.json",
            "/clover_api/analytics/plate_cost_explorer%2ejs%6fn",
            "/clover_api/./data/clover_sales.db",
            "/STAFF_ROSTER.md",
            "/analytics/full_cogs.json",
            "/clover_api/analytics/recipe_bom.json",
            "/agents/secret.txt",
            "/scripts/backup_to_gdrive.py",
        ):
            self.assertTrue(is_forbidden_path(bad), f"Expected 403 block on {bad}")

        for ok in ("/", "/index.html", "/app.js", "/clover_api/analytics/payloads.js"):
            self.assertFalse(is_forbidden_path(ok), f"Unexpected 403 block on {ok}")


if __name__ == "__main__":
    unittest.main()
