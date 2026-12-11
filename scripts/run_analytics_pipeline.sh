#!/usr/bin/env bash
# Shared fault-isolated analytics pipeline runner invoked by local cron and CI.
# Each stage runs with a 120s timeout so a stalled script never blocks bundling.
set -uo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_DIR"
PYTHON_BIN="${PYTHON_BIN:-$REPO_DIR/.venv/bin/python}"
STAGE_TIMEOUT="${STAGE_TIMEOUT:-120}"

STAGES=(
  "generate_historical_payload.py"
  "clover_api/analytics/dow_baselines.py"
  "clover_api/analytics/menu_mix.py"
  "clover_api/analytics/hourly_actuals.py"
  "clover_api/analytics/weather_impact.py"
  "clover_api/analytics/event_impact.py"
  "clover_api/analytics/shift_forecast.py"
  "clover_api/analytics/arima_baseline.py"
  "clover_api/analytics/dashboard.py"
  "clover_api/analytics/advanced_analytics.py"
  "clover_api/analytics/anomaly_detector.py"
  "clover_api/analytics/ml_model.py"
  "scripts/daily_insight_engine.py"
  "scripts/hourly_quick_wind_detector.py"
)

FAILED=0
for stage in "${STAGES[@]}"; do
  if [ -f "$stage" ]; then
    if command -v timeout >/dev/null 2>&1; then
      timeout "${STAGE_TIMEOUT}" "${PYTHON_BIN}" "$stage" || { echo "[WARN] Stage failed or timed out: $stage"; FAILED=$((FAILED + 1)); }
    else
      "${PYTHON_BIN}" "$stage" || { echo "[WARN] Stage failed: $stage"; FAILED=$((FAILED + 1)); }
    fi
  fi
done

"${PYTHON_BIN}" clover_api/analytics/build_payloads.py
echo "[PIPELINE] Completed ${#STAGES[@]} stages (${FAILED} warnings)."
