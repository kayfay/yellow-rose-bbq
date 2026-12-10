#!/usr/bin/env python3
"""Verify all local asset paths in index.html, fonts.css, and style.css are relative and exist."""
import hashlib
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def check_html(path: str) -> list[str]:
    errors = []
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()
    # Match src="..." and href="..." on link/script/img
    for m in re.finditer(r'<(?:script|link|img)\b[^>]*(?:src|href)="([^"]+)"', text, re.I):
        url = m.group(1).strip()
        if url.startswith(("data:", "http://", "https://", "#", "mailto:", "tel:")):
            if url.startswith(("http://", "https://")):
                errors.append(f"{os.path.basename(path)}: absolute URL disallowed: {url}")
            continue
        if url.startswith("/"):
            errors.append(f"{os.path.basename(path)}: root-relative path disallowed: {url}")
            continue
        clean = url.split("?")[0].split("#")[0]
        full = os.path.normpath(os.path.join(ROOT, clean))
        if not os.path.exists(full):
            errors.append(f"{os.path.basename(path)}: missing asset: {url}")
            continue
        if "?v=" in url:
            actual_v = url.split("?v=", 1)[1].split("#")[0]
            with open(full, "rb") as af:
                expected_v = hashlib.sha256(af.read()).hexdigest()[:8]
            if actual_v != expected_v:
                errors.append(f"{os.path.basename(path)}: stale ?v= hash for {clean} ({actual_v} != {expected_v})")
    return errors


def check_css(path: str) -> list[str]:
    errors = []
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()
    base_dir = os.path.dirname(path)
    for m in re.finditer(r'url\((["\']?)([^)"\']+)\1\)', text):
        url = m.group(2).strip()
        if url.startswith(("data:", "#")):
            continue
        if url.startswith(("http://", "https://")):
            errors.append(f"{os.path.basename(path)}: absolute URL disallowed: {url}")
            continue
        if url.startswith("/"):
            errors.append(f"{os.path.basename(path)}: root-relative path disallowed: {url}")
            continue
        clean = url.split("?")[0].split("#")[0]
        full = os.path.normpath(os.path.join(base_dir, clean))
        if not os.path.exists(full):
            errors.append(f"{os.path.basename(path)}: missing asset: {url}")
    return errors


def main() -> int:
    errors = []
    errors.extend(check_html(os.path.join(ROOT, "index.html")))
    for css in ("fonts.css", "style.css"):
        p = os.path.join(ROOT, css)
        if os.path.exists(p):
            errors.extend(check_css(p))
    if errors:
        for e in errors:
            print(f"[FAIL] {e}")
        return 1
    print("[PASS] All asset paths in index.html, fonts.css, and style.css are relative and exist.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
