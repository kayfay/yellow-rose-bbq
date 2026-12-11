#!/usr/bin/env python3
"""Thin root entrypoint wrapper delegating to clover_api.analytics.router."""
import json
import sys

from clover_api.analytics.router import DatabaseRouter, route_sales_query

__all__ = ["DatabaseRouter", "route_sales_query"]

if __name__ == "__main__":
    if len(sys.argv) > 2:
        print(json.dumps(route_sales_query(sys.argv[1], sys.argv[2])))
