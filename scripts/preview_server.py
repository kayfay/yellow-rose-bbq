#!/usr/bin/env python3
import os
import sys
from http.server import HTTPServer, SimpleHTTPRequestHandler

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

class NoCacheHandler(SimpleHTTPRequestHandler):
    BLOCKED_EXTENSIONS = (
        ".env", ".db", ".sqlite", ".csv", ".xlsx", ".xls", ".enc",
        ".tar.gz", ".zip", ".7z", ".bak", ".orig", ".py", ".sh", ".log"
    )
    BLOCKED_DIRS = {"data", "backups", "backup_db", "archive", "agent", "analysis", "services", ".loop"}
    BLOCKED_FILES = {"plate_cost_explorer.json", "telegram_state.json"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT_DIR, **kwargs)

    def do_GET(self):
        clean_path = self.path.split("?")[0]
        parts = [seg for seg in clean_path.split("/") if seg]
        if (
            any(seg in self.BLOCKED_DIRS or seg.startswith(".") for seg in parts)
            or (parts and parts[-1] in self.BLOCKED_FILES)
            or clean_path.lower().endswith(self.BLOCKED_EXTENSIONS)
            or clean_path.startswith("/clover_api/data/")
        ):
            self.send_response(403)
            self.end_headers()
            return
        super().do_GET()

    def end_headers(self):
        self.send_header("Cache-Control", "no-cache, no-store, must-revalidate, max-age=0")
        self.send_header("Pragma", "no-cache")
        self.send_header("Expires", "0")
        port = self.server.server_address[1]
        self.send_header("Access-Control-Allow-Origin", f"http://127.0.0.1:{port}")
        super().end_headers()

def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    server = HTTPServer(("127.0.0.1", port), NoCacheHandler)
    print(f"Yellow Rose BBQ preview server running at: http://localhost:{port}")
    sys.stdout.flush()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass

if __name__ == '__main__':
    main()
