#!/bin/bash
cat << 'PY_EOF' > /tmp/yrb_test_server.py
from http.server import HTTPServer, SimpleHTTPRequestHandler
import sys

class NoCacheHandler(SimpleHTTPRequestHandler):
    BLOCKED_EXTENSIONS = (
        ".env", ".db", ".sqlite", ".csv", ".xlsx", ".xls", ".enc",
        ".tar.gz", ".zip", ".7z", ".bak", ".orig", ".py", ".sh", ".log"
    )
    BLOCKED_DIRS = {"data", "backups", "backup_db", "archive", "agent", "analysis", "services", ".loop"}
    BLOCKED_FILES = {"plate_cost_explorer.json", "telegram_state.json"}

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
        self.send_header("Access-Control-Allow-Origin", "http://127.0.0.1:8013")
        super().end_headers()

class ReusableServer(HTTPServer):
    allow_reuse_address = True

if __name__ == '__main__':
    server = ReusableServer(("127.0.0.1", 8013), NoCacheHandler)
    server.serve_forever()
PY_EOF

python3 /tmp/yrb_test_server.py &
SERVER_PID=$!
trap 'kill -9 $SERVER_PID 2>/dev/null; rm -f /tmp/yrb_test_server.py' EXIT INT TERM

# Wait for server to become ready
for i in {1..15}; do
  if python3 -c 'import urllib.request; urllib.request.urlopen("http://127.0.0.1:8013", timeout=1)' 2>/dev/null; then
    break
  fi
  sleep 0.3
done

CI=1 npx playwright test --reporter=list "$@"


