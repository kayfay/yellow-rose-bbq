#!/usr/bin/env python3
"""Hardened local preview server delegating to scripts/shared_http_security.py."""
import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.shared_http_security import serve_local


def main():
    parser = argparse.ArgumentParser(description="Hardened local preview server")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--bind", type=str, default="127.0.0.1")
    args = parser.parse_args()
    print(f"Preview server running at http://{args.bind}:{args.port}")
    serve_local(port=args.port, host=args.bind)


if __name__ == "__main__":
    main()
