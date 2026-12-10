#!/usr/bin/env python3
"""
Shared hardened static HTTP handler for local dev, staging preview, and E2E test servers.
Enforces iterative URL-decoding + posixpath normalization on both GET and HEAD requests.
"""
from http.server import HTTPServer, SimpleHTTPRequestHandler
import posixpath
from urllib.parse import unquote, urlsplit


BLOCKED_EXTENSIONS = (
    ".env", ".db", ".sqlite", ".sqlite3", ".csv", ".xlsx", ".xls", ".enc",
    ".tar.gz", ".zip", ".7z", ".bak", ".orig", ".py", ".sh", ".log", ".pem", ".key",
)

BLOCKED_DIRS = {
    "data", "backups", "backup_db", "archive", "agent", "agents",
    "analysis", "services", "scripts", "docs", ".loop", ".git",
}

BLOCKED_FILES = {
    "plate_cost_explorer.json",
    "telegram_state.json",
    "staff_roster.md",
    "full_cogs.json",
    "recipe_bom.json",
    "agents.md",
    "claude.md",
}


def normalize_request_path(raw_path: str) -> str:
    """Iteratively URL-decode and normalize path to defeat %2e / double-encoding bypasses."""
    path = urlsplit(raw_path).path or "/"
    for _ in range(4):
        decoded = unquote(path)
        if decoded == path:
            break
        path = decoded
    # Collapse backslashes to forward slashes before POSIX normalization
    path = path.replace("\\", "/")
    norm = posixpath.normpath(path)
    if not norm.startswith("/"):
        norm = "/" + norm
    return norm


def is_forbidden_path(raw_path: str) -> bool:
    """Return True if raw_path targets a dotfile, blocked directory, blocked file, or sensitive extension."""
    norm = normalize_request_path(raw_path)
    lower = norm.lower()
    parts = [seg for seg in norm.split("/") if seg]
    parts_lower = [seg.lower() for seg in parts]

    # Block any dotfile/dotdir segment or parent traversal
    if any(seg.startswith(".") or seg == ".." for seg in parts):
        return True
    # Block sensitive top-level or nested directories
    if any(seg in BLOCKED_DIRS for seg in parts_lower):
        return True
    # Explicitly block clover_api/data
    if lower.startswith("/clover_api/data/") or lower == "/clover_api/data":
        return True
    # Block specific sensitive filenames
    if parts_lower and parts_lower[-1] in BLOCKED_FILES:
        return True
    # Block sensitive extensions
    if lower.endswith(BLOCKED_EXTENSIONS):
        return True
    return False


class HardenedStaticHandler(SimpleHTTPRequestHandler):
    """Hardened static handler blocking sensitive paths on both GET and HEAD."""

    cors_origin = "http://127.0.0.1:8013"

    def _reject_if_forbidden(self) -> bool:
        if is_forbidden_path(self.path):
            self.send_response(403)
            self.end_headers()
            return True
        return False

    def do_GET(self):
        if self._reject_if_forbidden():
            return
        super().do_GET()

    def do_HEAD(self):
        if self._reject_if_forbidden():
            return
        super().do_HEAD()

    def end_headers(self):
        self.send_header("Cache-Control", "no-cache, no-store, must-revalidate, max-age=0")
        self.send_header("Pragma", "no-cache")
        self.send_header("Expires", "0")
        self.send_header("X-Content-Type-Options", "nosniff")
        if self.cors_origin:
            self.send_header("Access-Control-Allow-Origin", self.cors_origin)
        super().end_headers()


class ReusableServer(HTTPServer):
    allow_reuse_address = True


def serve_local(port: int = 8013, host: str = "127.0.0.1"):
    class BoundHandler(HardenedStaticHandler):
        cors_origin = f"http://{host}:{port}"

    server = ReusableServer((host, port), BoundHandler)
    server.serve_forever()
