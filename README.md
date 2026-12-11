# Yellow Rose BBQ — Sausage & BBQ Prep Command Center (`v2.4.8`)

An executive Business Intelligence (BI) and mobile-first kitchen-line command center, sausage formulation calculator, and multi-meat Clover POS forecasting platform for Yellow Rose BBQ.

## System Overview & Architecture

The Yellow Rose BBQ Command Center operates on a decoupled, serverless architecture combining a responsive static frontend hosted on GitHub Pages with an automated Python analytics pipeline executed via GitHub Actions (`.github/workflows/update_clover_data.yml`).

### 1. Repository Directory Structure (`v2.4.8`)
```text
yellow-rose-bbq/
├── index.html                    # Unified responsive Command Center entry point (Desktop BI + Mobile Kitchen Line)
├── style.css                     # Slate Dark design system, responsive breakpoints, & touch-safe chart rules
├── app.js                        # Core client controller, KPI hydration, & lazy subtab orchestrator
├── d3_charts.js                  # Calibrated D3 v7 SVG chart engine (desktop crosshair / mobile static mode)
├── tz_utils.js                   # America/New_York explicit timezone localization utilities
├── modules/                      # Modular frontend (shared/, forecaster/, recipes/, reports/)
├── fonts/ & fonts.css            # Self-hosted Inter & JetBrains Mono typography assets
├── clover_api/                   # Clover POS ingestion, ML forecasting, & unit test suite
│   ├── ingest.py / ingest_*.py   # Clover REST API transaction & catalog ingestion
│   ├── menu_map.py               # POS item-to-meat weight conversion mapping
│   └── analytics/                # Forecasting models (SARIMA, weather, shift, events, COGS) & JSON payloads
├── data/                         # Private local DBs, vendor invoices, & reports (gitignored, mode 0600)
├── scripts/                      # Deterministic verifiers, backtesters, vault encryption, & cron pipeline
├── tests/e2e/                    # Playwright end-to-end verification suites
├── .loop/                        # 3-Layer autonomous state harness (prd.json, patterns.md, log.md)
├── archive/                      # Archived legacy scripts, completed milestones, & experimental stubs
├── backups/                      # Encrypted AES-256 archives (mode 0600, dir 0700)
├── docs/                         # Architecture index (docs/INDEX.md) & operations runbook (docs/RUNBOOK.md)
└── CHANGELOG.md                  # Semantic version release history
```

### 2. Data Pipeline & Forecasting Engine (Floor Investigation v3 SSoT)
- **Ingestion:** `clover_api/ingest.py` authenticates with the Clover POS REST API and stores records in a local SQLite database (`clover_sales.db`, mode `0600`) using parameterized queries; all analytics scripts open SQLite in strict read-only URI mode (`?mode=ro`).
- **Multi-Meat Forecasting & Yield Model:** Computes daily and 24-hour demand across Brisket (`16.4 lb` raw, `30%` trim to sausage, `40%` post-trim yield), Pulled Pork (`5.0 lb` raw, `60%` yield), Smoked Turkey (`4.5 lb` raw, `77.8%` yield), Pork Spare Ribs (`5.0 lb` rack, `10–12` clean bones), Beef Dino Ribs (`1.0 lb` chuck plate), House Sausage (`~60 lb` stuffed batch, `1–3` blowouts, `85%` smoke yield), Tacos, and Rosebuds.
- **Timezone Invariant:** All timestamps and 24-hour actual buckets are explicitly localized from UTC to `America/New_York`.

### 3. Local Staging & Verification Commands
```bash
# Local staging container (127.0.0.1:8088, read-only mount)
docker compose -f docker-compose.staging.yml up -d

# Mandatory verification gates
npm run check                                              # JS syntax check (10 files)
.venv/bin/python .agents/hooks/pre_commit_security_check.py # Payload budget <=750KB & zero-leak gate
.venv/bin/python -m unittest discover -s clover_api/tests  # Python unit tests
(cd access_agent && npm test && npm run check)             # Access bot tests
npm test                                                   # Playwright E2E suite
```

### 3. Responsive & Mobile Touch-Safe UX
- **Desktop (`>= 768px`):** High-density multi-column executive dashboard with interactive Plotly/D3 crosshairs and calibrated tooltips.
- **Mobile (`< 768px`):** Ergonomic `>= 48px` touch targets, sticky bottom thumb-navigation bar, and strictly non-interactive charts (`staticPlot: true`, `pointer-events: none`, `touch-action: pan-y`) to prevent scroll trapping on kitchen handhelds.

### 4. Zero-Trust Security Model
- **Strict Secret Isolation:** `CLOVER_MERCHANT_ID` and `CLOVER_API_KEY` reside exclusively in GitHub Actions Secrets / git-ignored `.env` (`0600`).
- **Static Client Isolation:** Zero credentials, auth headers, or proprietary portion COGS formulas are exposed in public client payloads.
- **Least-Privilege File Permissions:** Source files enforce `0644` and directories/executables enforce `0755`.
