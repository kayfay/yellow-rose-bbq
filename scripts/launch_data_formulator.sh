#!/usr/bin/env bash
# Standalone Visual Workbench launcher (decoupled from LangGraph)
# Points Microsoft Data Formulator at yellow-rose-bbq/exports/ on 127.0.0.1:5567.
set -euo pipefail

EXPORTS_DIR="/home/atools/Documents/GitHub/yellow-rose-bbq/exports"
mkdir -p "$EXPORTS_DIR"
cd "$EXPORTS_DIR"
exec uvx data_formulator --host 127.0.0.1 --port 5567
