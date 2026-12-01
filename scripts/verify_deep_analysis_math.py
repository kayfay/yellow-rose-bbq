#!/usr/bin/env python3
"""
Phase 6 — Deterministic PAL Verifier for the 6-Month Deep Research & Advanced Analytics Audit.
Asserts:
  1. |Total Revenue Calculated - Sum of POS Category Rings| <= $1.00.
  2. All 176 unique vendor SKUs, 157 invoices, and 3,060 delivery lines reconcile with 0 unmapped lines.
  3. Zero banned statistical jargon (heteroskedasticity, eigenvalues, regression, P90, variance, z-score, sigma)
     appears in 6_MONTH_OPERATIONAL_ANALYSIS.md or six_month_synthesis.md.
  4. All reports in data/reports/ enforce 0600 permissions and zero raw invoice leaks exist in public SPA assets.
  5. Physical smokehouse units (Cases, Packers, Butts, Racks) appear prominently in executive recommendations.
"""

from __future__ import annotations

import json
import os
import stat
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
REPORTS_DIR = BASE_DIR / "data" / "reports"

BANNED_JARGON = [
    "heteroskedasticity",
    "eigenvalue",
    "eigenvalues",
    "regression",
    "p90",
    "variance",
    "z-score",
    "sigma",
    "dow base",
]


def main() -> int:
    required_files = [
        REPORTS_DIR / "pos_aggregate.json",
        REPORTS_DIR / "vendor_procurement_summary.json",
        REPORTS_DIR / "physical_inventory_pars.json",
        REPORTS_DIR / "reconciliation_matrix.json",
        REPORTS_DIR / "cogs_breakdown.json",
        REPORTS_DIR / "6_MONTH_OPERATIONAL_ANALYSIS.md",
        REPORTS_DIR / "six_month_synthesis.md",
    ]

    for p in required_files:
        assert p.exists(), f"[FAIL] Missing required artifact: {p}"
        mode = stat.S_IMODE(os.stat(p).st_mode)
        assert mode == 0o600, f"[FAIL] Expected 0600 permissions on {p.name}, got {oct(mode)}"

    pos = json.loads((REPORTS_DIR / "pos_aggregate.json").read_text(encoding="utf-8"))
    proc = json.loads((REPORTS_DIR / "vendor_procurement_summary.json").read_text(encoding="utf-8"))

    # 1. POS Revenue Reconciliation within ±$1.00
    rev_diff = abs(float(pos["gross_revenue_usd"]) - float(pos["category_rings_sum_usd"]))
    assert rev_diff <= 1.00, f"[FAIL] POS revenue mismatch: {rev_diff:.2f} > $1.00"

    # 2. Procurement completeness: 176 SKUs, 157 invoices, 3,060 delivery lines, 0 unmapped
    assert int(proc["unique_sku_count"]) == 176, f"Expected 176 SKUs, got {proc['unique_sku_count']}"
    assert int(proc["invoice_count"]) == 157, f"Expected 157 invoices, got {proc['invoice_count']}"
    assert int(proc["delivery_line_count"]) == 3060, f"Expected 3060 lines, got {proc['delivery_line_count']}"
    assert int(proc["unmapped_sku_count"]) == 0, f"Expected 0 unmapped SKUs, got {proc['unmapped_sku_count']}"

    # 3. Bucket sum parity
    bucket_sum = round(sum(float(b["dollars"]) for b in proc["bucket_breakdown"].values()), 2)
    assert abs(bucket_sum - float(proc["total_spend_usd"])) <= 1.00, "4-Bucket spend sum mismatch"

    # 4. Zero banned statistical jargon & physical unit presence in Markdown reports
    for md_name in ("6_MONTH_OPERATIONAL_ANALYSIS.md", "six_month_synthesis.md"):
        txt = (REPORTS_DIR / md_name).read_text(encoding="utf-8")
        low = txt.lower()
        for term in BANNED_JARGON:
            assert term not in low, f"[FAIL] Banned statistical jargon '{term}' found in {md_name}"
        for unit in ("cases", "packers", "butts", "racks"):
            assert unit in low, f"[FAIL] Required physical smokehouse unit '{unit}' missing from {md_name}"

    # 5. Public SPA zero-leak sensor
    for pub_rel in ("index.html", "app.js", "clover_api/analytics/payloads.js"):
        pub_txt = (BASE_DIR / pub_rel).read_text(encoding="utf-8")
        assert "YRBBQ_Detail_Data" not in pub_txt, f"Leak in {pub_rel}"
        assert "vendor_procurement_summary" not in pub_txt, f"Leak in {pub_rel}"

    print(
        f"[PASS] verify_deep_analysis_math: POS rev diff=${rev_diff:.2f} (<= $1.00) | "
        f"176 SKUs / 157 invoices / 3,060 lines (0 unmapped) | "
        f"7/7 artifacts verified at mode 0600 | zero banned jargon | physical units verified."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
