# PLAN.md — Milestones & Verification Tasks

## Pre-Flight (COMPLETED)
- [x] Re-authenticated Google Drive OAuth (`gdrive` MCP verified live).
- [x] Retrieved `yellow-rose-bbq-floor-investigation-guide-v3.docx` (`0600`) and archived baseline (`backups/archive_pre_floor_v3_synthesis_20261201.tar.gz`).
- [x] Synthesized all 4 stations + House Sausage Batch addendum (`~60 lb` stuffed w/ spices, milk & water; `1–3` blowouts; `[not sure]` links) and recompiled 27-tab `data/reports/YRBBQ_Gemini_Notebook_Master_Data.xlsx` (`0600`, 5,315 rows, 0 math errors).

## Task 1: Workspace Archive Before Audit & Dr. Cox Wiring
- Create `backups/archive_pre_56pct_audit_20261201.tar.gz` (`0600`) before adding audit/pacing scripts.
- **Verification:** `tar -tzf` exits 0 and permissions equal `0600`.

## Task 2: Deterministic Audit Script (`scripts/drill_down_56_pct.py`)
- Scan `data/reports/YRBBQ_Gemini_Notebook_Master_Data.xlsx`, `data/*.csv`, and `data/clover_sales_master.db`.
- Isolate `01_Exec_6Mo_Financial_Kpis!H5` (`56.0%` US Foods spend / normalized sales) AND compute exact POS daypart splits (Lunch 11:00 AM–2:00 PM EST vs. Afternoon/Dinner 2:00 PM–Close), payment reconciliation, and Floor v3 margin recovery impact.
- Write `data/reports/56_pct_metric_breakdown.json` (`0600`).
- **Verification:** `.venv/bin/python scripts/drill_down_56_pct.py` exits 0 and reconciles `orders` vs. `payments` deterministically.

## Task 3: Dr. Cox Jittered ~2:00 PM Slump & ~8:00 PM Close Recap Engine
- Build `scripts/dr_cox_pacing_recap.py` (integrating cleanly with `openjarvis/openjarvis-repo/scripts/dr_cox_agent_comms_bridge.py` / `dr_cox_telegram.py` isolation rules) with configurable randomized time jitter (`--jitter-max-min 12`, `--checkpoint 2pm|close`, `--dry-run`).
- Enforce 12-hour `EST` formatting, zero banned UI/statistical jargon, and 100% traceable numbers from `56_pct_metric_breakdown.json` + live `clover_sales_master.db`.
- **Verification:** Dry-run generates valid JSON payloads for both `2pm` and `close` matching `DESIGN.md` schema with zero fabricated numbers.

## Task 4: Deterministic Test Suite & Adversarial Voice/Math Critic
- Add unit tests in `clover_api/tests/test_56_pct_audit_and_cox.py` testing formula isolation, Monday `$0 (Closed)` guard, upsell recovery math (`56%` → `85%+` pacing / healthy food cost), jitter bounds, and banned-jargon exclusion.
- Run mandatory verification suite: `npm run check`, `.venv/bin/python -m unittest discover -s clover_api/tests`, and `npm test` (Playwright E2E).
- **Verification:** Exit code 0 across all suites; update `.loop/prd.json`, `.loop/patterns.md` (≤ 40 lines), and `.loop/log.md`.
