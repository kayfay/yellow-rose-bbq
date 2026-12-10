#!/usr/bin/env python3
"""
Shared CSV Formula Injection (DDE) sanitizer for Yellow Rose BBQ exporters.
Neutralizes string cells starting with '=', '+', '-', '@', '\\t', or '\\r'.
"""
from typing import Any, Iterable, List

_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def sanitize_csv_cell(value: Any) -> Any:
    """Prefix dangerous spreadsheet formula triggers with a leading single quote."""
    if not isinstance(value, str) or not value:
        return value
    # Allow negative numeric strings like "-12.34" when purely numeric
    if value.startswith("-") and len(value) > 1:
        try:
            float(value)
            return value
        except ValueError:
            pass
    if value.startswith(_FORMULA_PREFIXES):
        return "'" + value
    return value


def sanitize_csv_row(row: Iterable[Any]) -> List[Any]:
    """Sanitize every cell in a CSV row."""
    return [sanitize_csv_cell(v) for v in row]
