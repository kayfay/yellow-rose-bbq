#!/usr/bin/env python3
"""Thin root wrapper delegating to scripts/shared_http_security.py (port 8013)."""
from scripts.shared_http_security import (
    HardenedStaticHandler as NoCacheHandler,
    ReusableServer,
    is_forbidden_path,
    serve_local,
)

__all__ = ["NoCacheHandler", "ReusableServer", "is_forbidden_path", "serve_local"]

if __name__ == "__main__":
    serve_local(port=8013, host="127.0.0.1")
