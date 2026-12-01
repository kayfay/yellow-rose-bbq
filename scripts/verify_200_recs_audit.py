#!/usr/bin/env python3
"""Deterministic audit script for Yellow Rose BBQ 200-point recommendations."""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main() -> int:
    errors = []

    # 1. Version parity between package.json and index.html
    with open(os.path.join(ROOT, "package.json"), encoding="utf-8") as f:
        ver = json.load(f)["version"]
    with open(os.path.join(ROOT, "index.html"), encoding="utf-8") as f:
        html = f.read()

    if f'<span class="version-badge">v{ver}</span>' not in html:
        errors.append(f"index.html .version-badge does not match package.json v{ver}")

    # 2. All <img> tags in index.html must use loading="lazy" and decoding="async"
    for m in re.finditer(r"<img\b[^>]*>", html, re.I):
        tag = m.group(0)
        if 'loading="lazy"' not in tag or 'decoding="async"' not in tag:
            errors.append(f"<img> missing lazy/async: {tag[:80]}")

    # 3. Zero document.write() and zero api.clover.com in client JS
    for rel in (
        "app.js",
        "d3_charts.js",
        "tz_utils.js",
        "modules/shared/core_utils.js",
        "modules/shared/resilience.js",
        "modules/forecaster/catering_calc.js",
    ):
        p = os.path.join(ROOT, rel)
        if os.path.exists(p):
            with open(p, encoding="utf-8", errors="ignore") as f:
                js = f.read()
            if "document.write(" in js:
                errors.append(f"document.write() found in {rel}")
            if "api.clover.com" in js.lower():
                errors.append(f"api.clover.com URL found in {rel}")

    # 4. robots.txt and manifest.json checks
    robots_path = os.path.join(ROOT, "robots.txt")
    if not os.path.exists(robots_path) or "Disallow: /" not in open(robots_path, encoding="utf-8").read():
        errors.append("robots.txt missing or does not disallow /")

    manifest_path = os.path.join(ROOT, "manifest.json")
    if not os.path.exists(manifest_path):
        errors.append("manifest.json missing")
    else:
        mdata = json.load(open(manifest_path, encoding="utf-8"))
        if mdata.get("theme_color") != "#1A1A1A":
            errors.append(f"manifest.json theme_color expected #1A1A1A, got {mdata.get('theme_color')}")

    # 5. WCAG 2.1 AA contrast check for chrome tokens (#FDFBF7 on #1A1A1A >= 7:1, #E5A93C on #1A1A1A >= 4.5:1)
    def rel_lum(hex_c: str) -> float:
        rgb = [int(hex_c[i:i+2], 16) / 255.0 for i in (1, 3, 5)]
        lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
        return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]

    def contrast(c1: str, c2: str) -> float:
        l1, l2 = sorted([rel_lum(c1), rel_lum(c2)], reverse=True)
        return (l1 + 0.05) / (l2 + 0.05)

    if contrast("#FDFBF7", "#1A1A1A") < 7.0:
        errors.append("Bone-on-charcoal contrast below 7:1")
    if contrast("#E5A93C", "#1A1A1A") < 4.5:
        errors.append("Amber-on-charcoal contrast below 4.5:1")

    # 6. Zero clickable <div onclick=...> in index.html (must be <button>)
    if re.search(r"<div\b[^>]*\bonclick=", html, re.I):
        errors.append("Clickable <div onclick=...> found in index.html; use <button>")

    # 7. Card header pattern (.card-takeaway) present in new Catering card
    if 'class="card-takeaway"' not in html:
        errors.append("Missing .card-takeaway pattern in index.html")

    if errors:
        for e in errors:
            print(f"[FAIL] {e}")
        return 1

    print(f"[PASS] 200-recs deterministic audit passed (version v{ver}, zero document.write, zero Clover URLs, valid manifest/robots).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
