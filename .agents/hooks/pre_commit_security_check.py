#!/usr/bin/env python3
"""
Read-only pre-commit security & hygiene gate for Yellow Rose BBQ.
Blocks accidental commits of secrets, US Foods customer IDs, wholesale COGS leaks,
or stale ?v= cache-buster hashes.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent


def main() -> int:
    checks = [
        [sys.executable, str(ROOT / "scripts" / "verify_payload_hygiene.py")],
        [sys.executable, str(ROOT / "scripts" / "verify_asset_paths.py")],
    ]
    for cmd in checks:
        res = subprocess.run(cmd, cwd=str(ROOT))
        if res.returncode != 0:
            print(f"[HOOK FAIL] {' '.join(cmd)}")
            return res.returncode

    # Ensure zero tracked archive/*.orig COGS CSV/XLSX or STAFF_ROSTER.md
    ls = subprocess.run(
        ["git", "ls-files", "STAFF_ROSTER.md", "archive/"],
        cwd=str(ROOT), capture_output=True, text=True, check=False
    )
    for line in ls.stdout.splitlines():
        low = line.lower()
        if line == "STAFF_ROSTER.md" or (low.endswith(".orig") and any(k in low for k in ("cogs.csv", "cogs.xlsx", "cogs_model.csv", "clover_audit.csv"))):
            print(f"[HOOK FAIL] Forbidden sensitive file tracked in git: {line}")
            return 1

    print("[HOOK PASS] Pre-commit security & hygiene checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
