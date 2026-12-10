#!/usr/bin/env python3
"""
Shared read-only SQLite connection helper for Yellow Rose BBQ analytics.
Prevents accidental 0-byte DB creation and write-lock contention during 30-min syncs.
"""
import sqlite3
from pathlib import Path
from typing import Union


def open_sqlite_ro(db_path: Union[str, Path]) -> sqlite3.Connection:
    """Open an existing SQLite database strictly in read-only URI mode."""
    p = Path(db_path).resolve()
    if not p.is_file():
        raise FileNotFoundError(f"SQLite database not found (read-only mode refuses creation): {p}")
    conn = sqlite3.connect(f"file:{p}?mode=ro", uri=True)
    conn.execute("PRAGMA query_only = ON;")
    return conn
