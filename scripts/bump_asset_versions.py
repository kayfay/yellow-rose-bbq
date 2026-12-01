#!/usr/bin/env python3
"""Update ?v=<8-char-sha256> query strings in index.html from local file content hashes,
and sync the app version from package.json into index.html (.version-badge, #debug-token-status) and app.js."""
import hashlib
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX = os.path.join(ROOT, "index.html")
PKG = os.path.join(ROOT, "package.json")
APP_JS = os.path.join(ROOT, "app.js")


def file_hash(rel_path: str) -> str | None:
    full = os.path.normpath(os.path.join(ROOT, rel_path))
    if not os.path.isfile(full):
        return None
    h = hashlib.sha256()
    with open(full, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()[:8]


def sync_version() -> str:
    with open(PKG, "r", encoding="utf-8") as f:
        ver = json.load(f)["version"].strip()

    with open(APP_JS, "r", encoding="utf-8") as f:
        app_orig = f.read()
    app_new = re.sub(r"version:\s*'[^']+'", f"version: '{ver}'", app_orig, count=1)
    app_new = re.sub(r"Copied v[0-9]+\.[0-9]+\.[0-9]+ JSON tokens", f"Copied v{ver} JSON tokens", app_new)
    if app_new != app_orig:
        with open(APP_JS, "w", encoding="utf-8") as f:
            f.write(app_new)
        print(f"[VERSION] app.js -> v{ver}")

    with open(INDEX, "r", encoding="utf-8") as f:
        idx_orig = f.read()
    idx_new = re.sub(r'(<span class="version-badge">)v[0-9]+\.[0-9]+\.[0-9]+(</span>)', rf'\g<1>v{ver}\g<2>', idx_orig)
    idx_new = re.sub(r'(Ready \(v)[0-9]+\.[0-9]+\.[0-9]+( Tokens\))', rf'\g<1>{ver}\g<2>', idx_new)
    if idx_new != idx_orig:
        with open(INDEX, "w", encoding="utf-8") as f:
            f.write(idx_new)
        print(f"[VERSION] index.html badge -> v{ver}")
    return ver


def main() -> int:
    sync_version()

    with open(INDEX, "r", encoding="utf-8") as f:
        orig = f.read()

    changed = []

    def repl(m: re.Match) -> str:
        attr, path, old_v = m.group(1), m.group(2), m.group(3)
        digest = file_hash(path)
        if not digest:
            return m.group(0)
        if old_v != digest:
            changed.append((path, old_v, digest))
        return f'{attr}="{path}?v={digest}"'

    updated = re.sub(r'(src|href)="([^"?]+\.(?:js|css))\?v=([^"]+)"', repl, orig)
    if updated != orig:
        with open(INDEX, "w", encoding="utf-8") as f:
            f.write(updated)
        for path, old_v, new_v in changed:
            print(f"[BUMP] {path}: {old_v} -> {new_v}")
    else:
        print("[OK] All ?v= asset hashes already up to date.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
