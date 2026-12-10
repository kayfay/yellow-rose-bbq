#!/usr/bin/env python3
"""Thin root wrapper delegating to scripts/shared_http_security.py (port 8000)."""
import sys
from scripts.shared_http_security import (
    HardenedStaticHandler,
    ReusableServer,
    is_forbidden_path,
    serve_local,
)

__all__ = ["HardenedStaticHandler", "ReusableServer", "is_forbidden_path", "serve_local"]

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    print(f"Serving Yellow Rose BBQ (hardened) on http://127.0.0.1:{port}")
    serve_local(port=port, host="127.0.0.1")
