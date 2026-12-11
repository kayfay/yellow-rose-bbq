#!/usr/bin/env bash
set -euo pipefail

echo "=== 1. JS Syntax Check (npm run check) & Worker Checks ==="
npm run check
node --check sync_trigger/src/index.js
(cd access_agent && npm test && npm run check)

echo "=== 1b. Security, Payload Hygiene & Asset Path Verifiers ==="
.venv/bin/python .agents/hooks/pre_commit_security_check.py
.venv/bin/python scripts/verify_payload_hygiene.py
.venv/bin/python scripts/verify_asset_paths.py
.venv/bin/python scripts/verify_bi_insight_engine.py
.venv/bin/python scripts/verify_turnover_engine.py
.venv/bin/python scripts/verify_date_predictions.py
.venv/bin/python scripts/verify_sales_actuals.py

echo "=== 2. Python Unit Tests ==="
.venv/bin/python -m unittest discover -s clover_api/tests

echo "=== 3. Pork Butt Backtest & Firewall Verification ==="
.venv/bin/python scripts/verify_pork_butt_backtest.py

echo "=== 4. Playwright E2E Suite ==="
npm test

echo "=== 5. Optional Live Staging Container Smoke Check (127.0.0.1:${STAGING_PORT:-8088}) ==="
STAGING_URL="http://127.0.0.1:${STAGING_PORT:-8088}"
if curl -sf -o /dev/null --max-time 2 "${STAGING_URL}/"; then
  for blocked in "/.env" "/data/" "/backups/" "/clover_api/analytics/plate_cost_explorer.json"; do
    code=$(curl -s -o /dev/null -w "%{http_code}" --max-time 2 "${STAGING_URL}${blocked}")
    if [ "$code" != "403" ] && [ "$code" != "404" ]; then
      echo "FAIL: ${STAGING_URL}${blocked} returned HTTP ${code} (expected 403/404)"
      exit 1
    fi
    echo "  PASS: ${blocked} -> HTTP ${code}"
  done
else
  echo "  SKIP: Staging container not reachable at ${STAGING_URL} (run sudo docker compose -f docker-compose.staging.yml up -d)"
fi

echo "=== ALL STAGING VERIFICATION GATES PASSED (duration: ${SECONDS}s) ==="
