#!/usr/bin/env python3
"""Destructive DB recreation utility (requires explicit --i-understand-data-loss flag)."""
import os
import sys

from secure_config import DB_PATH

if "--i-understand-data-loss" not in sys.argv:
    print(
        "[ABORT] Refusing to delete SQLite database without --i-understand-data-loss flag.",
        file=sys.stderr,
    )
    sys.exit(2)

if os.path.exists(DB_PATH):
    os.remove(DB_PATH)

from init_db import init_schema
init_schema()

print("Database recreated with strict schema.")
