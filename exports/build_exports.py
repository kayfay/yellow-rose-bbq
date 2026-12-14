#!/usr/bin/env python3
"""Read-only export pipeline for yellow-rose-bbq/exports/.

Reads Clover POS SQLite databases strictly with `file:<path>?mode=ro` (`uri=True`)
and materializes clean, America/New_York-normalized CSV tables for downstream
analytics (TimeCopilot, pandas-ai, Data Formulator).
"""

from __future__ import annotations

import csv
import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

NY_TZ = ZoneInfo("America/New_York")
REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MASTER_DB = REPO_ROOT / "data" / "clover_sales_master.db"
EXPORTS_DIR = REPO_ROOT / "exports"


def open_readonly_sqlite(db_path: Path) -> sqlite3.Connection:
    """Open a SQLite database strictly in read-only URI mode."""
    resolved = db_path.resolve()
    if not resolved.exists():
        raise FileNotFoundError(f"POS database not found: {resolved}")
    return sqlite3.connect(f"file:{resolved}?mode=ro", uri=True)


def _ms_to_ny_date(raw_ts: float | str | None) -> str | None:
    if raw_ts is None:
        return None
    if isinstance(raw_ts, str):
        text = raw_ts.strip()
        if not text:
            return None
        try:
            dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=UTC)
            return dt.astimezone(NY_TZ).strftime("%Y-%m-%d")
        except ValueError:
            pass
    ts = float(raw_ts)
    if ts > 1e11:
        ts /= 1000.0
    dt = datetime.fromtimestamp(ts, tz=UTC).astimezone(NY_TZ)
    return dt.strftime("%Y-%m-%d")


def export_daily_net_sales(
    db_path: Path = DEFAULT_MASTER_DB, out_dir: Path = EXPORTS_DIR
) -> Path:
    """Export daily net sales and order volume grouped by America/New_York date."""
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "daily_net_sales.csv"

    con = open_readonly_sqlite(db_path)
    try:
        rows = con.execute(
            """
            SELECT o.order_id, o.created_time, p.amount_usd, p.result
            FROM orders o
            INNER JOIN payments p ON o.order_id = p.order_id
            """
        ).fetchall()
    finally:
        con.close()

    by_date: dict[str, dict[str, object]] = {}
    for order_id, created_time, amount_usd, result in rows:
        bdate = _ms_to_ny_date(created_time)
        if not bdate:
            continue
        bucket = by_date.setdefault(bdate, {"orders": set(), "net_sales_usd": 0.0})
        if result == "SUCCESS" or result is None:
            bucket["orders"].add(order_id)
            bucket["net_sales_usd"] = float(bucket["net_sales_usd"]) + float(
                amount_usd or 0.0
            )

    with out_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(
            ["business_date_ny", "order_volume", "net_sales_usd", "avg_ticket_usd"]
        )
        for bdate in sorted(by_date):
            orders_cnt = len(by_date[bdate]["orders"])
            net_sales = round(float(by_date[bdate]["net_sales_usd"]), 2)
            avg_ticket = round(net_sales / orders_cnt, 2) if orders_cnt else 0.0
            writer.writerow([bdate, orders_cnt, net_sales, avg_ticket])

    return out_path


def export_item_mix(
    db_path: Path = DEFAULT_MASTER_DB, out_dir: Path = EXPORTS_DIR
) -> Path:
    """Export item-level unit mix and gross sales."""
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "item_mix.csv"

    con = open_readonly_sqlite(db_path)
    try:
        rows = con.execute(
            """
            SELECT
                COALESCE(item_name, 'UNKNOWN') AS item_name,
                SUM(COALESCE(quantity, 1)) AS units_sold,
                ROUND(SUM(COALESCE(price_usd, 0)), 2) AS gross_sales_usd,
                SUM(CASE WHEN modifications IS NOT NULL AND modifications != '' THEN 1 ELSE 0 END) AS modified_lines
            FROM order_line_items
            GROUP BY COALESCE(item_name, 'UNKNOWN')
            ORDER BY gross_sales_usd DESC
            """
        ).fetchall()
    finally:
        con.close()

    with out_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(
            ["item_name", "units_sold", "gross_sales_usd", "modified_lines"]
        )
        writer.writerows(rows)

    return out_path


def build_all(
    db_path: Path = DEFAULT_MASTER_DB, out_dir: Path = EXPORTS_DIR
) -> dict[str, Path]:
    """Run all read-only exports."""
    return {
        "daily_net_sales": export_daily_net_sales(db_path=db_path, out_dir=out_dir),
        "item_mix": export_item_mix(db_path=db_path, out_dir=out_dir),
    }


if __name__ == "__main__":
    results = build_all()
    for name, path in results.items():
        print(f"Exported {name}: {path}")
