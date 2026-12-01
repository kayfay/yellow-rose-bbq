#!/usr/bin/env python3
"""Verify payloads contain no secret-like patterns and check payload/JS/CSS size budgets."""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAYLOAD_JS = os.path.join(ROOT, "clover_api", "analytics", "payloads.js")
SECRET_PATTERNS = [
    re.compile(r"CLOVER_API_KEY\s*[:=]\s*['\"][A-Za-z0-9_-]{12,}", re.I),
    re.compile(r"TELEGRAM_BOT_TOKEN\s*[:=]\s*['\"][0-9]+:[A-Za-z0-9_-]{20,}", re.I),
    re.compile(r"BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY"),
    re.compile(r"ghp_[A-Za-z0-9]{30,}"),
]


def main() -> int:
    errors = []
    if os.path.exists(PAYLOAD_JS):
        size_mb = os.path.getsize(PAYLOAD_JS) / (1024 * 1024)
        print(f"[BUDGET] payloads.js: {size_mb:.2f} MB (warn > 1.50 MB)")
        if size_mb > 1.5:
            print("[WARN] payloads.js exceeds 1.50 MB budget")
        with open(PAYLOAD_JS, "r", encoding="utf-8", errors="ignore") as f:
            text = f.read()
        for pat in SECRET_PATTERNS:
            if pat.search(text):
                errors.append(f"Secret-like pattern matched in payloads.js: {pat.pattern}")

    for rel, max_kb in (("style.css", 250), ("app.js", 200)):
        p = os.path.join(ROOT, rel)
        if os.path.exists(p):
            kb = os.path.getsize(p) / 1024
            print(f"[BUDGET] {rel}: {kb:.1f} KB (budget <= {max_kb} KB)")
            if kb > max_kb:
                print(f"[WARN] {rel} exceeds {max_kb} KB budget")

    if errors:
        for e in errors:
            print(f"[FAIL] {e}")
        return 1
    print("[PASS] Zero secret-like patterns in payloads.js; size budgets checked.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
