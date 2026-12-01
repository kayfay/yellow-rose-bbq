# Yellow Rose BBQ — Prioritized Architecture, Analytics, UX & Security Roadmap

**Target Branch:** `staging/recommendations-sandbox`  
**Staging Validation Endpoint:** `http://127.0.0.1:8088` (`docker-compose.staging.yml` + `scripts/nginx_staging.conf`) & `http://127.0.0.1:8013` (`run_tests.sh`)  
**Audit Scope:** Frontend SPA (`index.html`, `app.js`, `d3_charts.js`, `tz_utils.js`, `style.css`, `modules/`), Python POS & Forecasting Pipeline (`clover_api/`, `scripts/`, `services/`, `generate_historical_payload.py`), Cloudflare Workers & CI/CD (`sync_trigger/`, `access_agent/`, `.github/workflows/`), TypeScript Pitmaster Agent (`agent/`), and Test/Staging Infrastructure (`tests/e2e/`, `clover_api/tests/`, `CODING_STANDARDS.md`, `.loop/patterns.md`, `docker-compose.staging.yml`).

> **SDD Execution Gate (`AGENTS.md` §3–4):** Before implementing any multi-file item below, select the batch ID into `.loop/prd.json`, run Phase 1–3 (`SPEC.md`, `DESIGN.md`, `PLAN.md`) approval where required, and keep all verification passing on `http://127.0.0.1:8088` / `127.0.0.1:8013` before merging to `master`.

---

## Executive Baseline Observed

- **Verified JS & Worker checks at audit baseline:** `npm run check` (7 frontend JS files), `node --check sync_trigger/src/index.js`, and `(cd access_agent && npm run check && npm test)` pass with exit code `0`.
- **Pre-existing working tree noise observed:** Running `clover_api/tests/test_pipeline.py` mutates tracked `clover_api/analytics/category_payload.json` and `clover_api/analytics/event_payload.json` directly on disk; `run_tests.sh` overwrites git-tracked `local_server.py`; `atools` lacks `docker` group membership per `.loop/log.md` line `758`.
- **Top systemic risk themes:**
  1. **Zero-Trust & Cost Isolation Gaps:** Unauthenticated Telegram webhook in `access_agent/src/index.js`; plaintext wholesale/margin files (`plate_cost_explorer.json`, `full_cogs.json`) served on staging/dev servers or bundled into public `payloads.js`.
  2. **Time & Quantity Data Corruption:** `clover_api/ingest.py` stores timestamps and `hour` in UTC while 11 downstream Python analytics modules fail to convert UTC -> `America/New_York` (shifting Sell-Out curves 4–5 hours early and spilling evening orders into Closed Monday); `generate_historical_payload.py` uses `COUNT(*)` instead of `SUM(quantity)` and copies predicted turkey into actuals; `dashboard.py` double-counts taco meat.
  3. **Model Split-Brain & Synthetic Fallbacks:** Web 14-day prep (`arima_baseline.py` + `dashboard.py`) diverges from `scripts/meat_forecast.py`; `weather_payload.json` omits `"current"`, silently disabling live rain/stack-draft alerts; `MinTraceReconciler` receives mismatched hierarchy keys.
  4. **Frontend Sync, Timezone & Mobile Invariant Drift:** `#btn-refresh-analytics` resolves before `sync_status.json` fetches and fails to re-hydrate subtab stat cards/briefs; presets use browser `getTimezoneOffset()` instead of `window.ShopTime`; mobile tap/font gaps remain under `48px` / `16px`.

---

## Priority × Workstream Matrix

| ID | Priority | Workstream | Core Files | Primary Staging Gate (`127.0.0.1:8088` / CI) |
| :--- | :---: | :--- | :--- | :--- |
| `P0-SEC-1` | **P0** | Security & Zero-Trust | `access_agent/src/index.js`, `access_agent/wrangler.toml` | `access_agent` webhook secret tests (`401`/`403`) |
| `P0-SEC-2` | **P0** | Security & Zero-Trust | `build_payloads.py`, `cost_engine.py`, `setup_access_lockdown.js`, `nginx_staging.conf`, `run_tests.sh`, `server.py`, `preview_server.py` | HTTP `403`/`404` probes on `8088` + public `payloads.js` diff |
| `P0-FCST-1` | **P0** | Forecasting & Yield Accuracy | `ingest.py`, `portion_transformer.py`, `menu_map.py`, `advanced_analytics.py`, `arima_baseline.py`, `dashboard.py`, `weather_impact.py`, `event_impact.py`, `anomaly_detector.py`, `ml_model.py`, `generate_historical_payload.py`, `backend_router.py` | `verify_timezone_and_actuals.py` + unit tests w/ Sunday 8 PM ET boundary |
| `P0-FCST-2` | **P0** | Forecasting & Yield Accuracy | `generate_historical_payload.py` | Unit parity vs `portion_transformer.py` & `hourly_actuals.py` |
| `P0-FCST-3` | **P0** | Forecasting & Yield Accuracy | `dashboard.py`, `portion_transformer.py`, `menu_map.py`, `recipe_bom.json`, `food_cost_engine.py`, `agent/unit_conversions.ts` | `test_calculations.py` + `agent` TS unit tests |
| `P0-UX-1` | **P0** | Kitchen UX & Mobile Ergonomics | `app.js` (`513-655`), `analytics_subtabs.js`, `shop_reports.js` | Playwright refresh interception test on `8013` / `8088` |
| `P1-FCST-1` | **P1** | Forecasting & Yield Accuracy | `scripts/meat_forecast.py`, `reconciler.py`, `quantile_buffers.py`, `dashboard.py`, `arima_baseline.py` | `verify_pork_butt_backtest.py` + clean `.loop/log.md` check |
| `P1-FCST-2` | **P1** | Forecasting & Yield Accuracy | `clover_api/secure_config.py`, `advanced_analytics.py`, `weather_impact.py`, `hourly_quick_wind_detector.py`, `update_predictive_cache.py`, `cost_engine.py` | Unit tests w/ zero `np.random` fallbacks + live `"current"` weather check |
| `P1-SEC-1` | **P1** | Security & Zero-Trust | `access_agent/src/index.js`, `scripts/telegram_dispatcher.py`, `.gitignore` | XSS/Markdown escaping tests + `secure_data_vault.py audit` |
| `P1-SEC-2` | **P1** | Security & Zero-Trust | `index.html`, `server.py`, `scripts/preview_server.py` | CSP audit & shared static server security test |
| `P1-UX-1` | **P1** | Kitchen UX & Mobile Ergonomics | `app.js`, `modules/forecaster/analytics_subtabs.js`, `d3_charts.js`, `tz_utils.js` | Playwright E2E under `TZ=America/Los_Angeles` & `TZ=UTC` |
| `P1-UX-2` | **P1** | Kitchen UX & Mobile Ergonomics | `app.js`, `analytics_subtabs.js`, `scripts/telegram_dispatcher.py`, `scripts/update_predictive_cache.py` | E2E `0`-demand count test + `verify_bi_insight_engine.py` |
| `P1-UX-3` | **P1** | Kitchen UX & Mobile Ergonomics | `style.css`, `index.html` (`1448`), `tests/e2e/v2_facelift_mobile.spec.js` | Mobile `375x812` & `844x390` font/tap bounding-box E2E |
| `P1-PIPE-1` | **P1** | Pipeline Reliability & Observability | `scripts/cron_smokehouse_pipeline.sh`, `.github/workflows/update_clover_data.yml`, `scripts/daily_insight_engine.py`, `clover_api/ingest.py` | Dry-run branch guard test + single `build_payloads.py` trace |
| `P1-PIPE-2` | **P1** | Pipeline Reliability & Observability | `scripts/ml_data_intelligence_engine.py`, `.github/workflows/ci.yml`, `.github/workflows/update_clover_data.yml` | Deterministic CI run w/ zero oscillation on `ml_insights.json` |
| `P1-TEST-1` | **P1** | Testing & Staging Automation | `.github/workflows/ci.yml`, `clover_api/tests/test_pipeline.py`, `clover_api/test_web_security_and_payloads.py`, `tests/e2e/console_cleanliness.spec.js`, `access_agent/test/test_parser.js` | Full CI workflow + clean `git status` after `unittest` |
| `P2-PERF-1` | **P2** | Performance & Asset Hygiene | `index.html`, `build_payloads.py`, `app.js`, `analytics_subtabs.js` | Initial load byte budget `< 600 KB` on Sausage tab |
| `P2-PERF-2` | **P2** | Performance & Asset Hygiene | `scripts/setup_hourly_cron.sh`, `clover_api/analytics/arima_payload.json`, `modules/shared/core_utils.js` | Log rotation script + removal of stale/duplicate artifacts |
| `P2-PIPE-1` | **P2** | Pipeline Reliability & Observability | `scripts/cron_smokehouse_pipeline.sh`, `build_payloads.py`, `app.js` | `sync_status.json` stage health map + UI degraded pill test |
| `P2-PIPE-2` | **P2** | Pipeline Reliability & Observability | `clover_api/analytics/hourly_actuals.py`, `dashboard.py`, `weather_impact.py`, `event_impact.py`, `shift_forecast.py`, `advanced_analytics.py` | Penny-parity unit test across all SQLite order queries |
| `P2-TEST-1` | **P2** | Testing & Staging Automation | `docker-compose.staging.yml`, `scripts/nginx_staging.conf`, `scripts/test_staging_suite.sh`, `run_tests.sh` | Clean `git status` after `npm test` + `127.0.0.1:8088` smoke suite |
| `P3-ARCH-1` | **P3** | Performance & Asset Hygiene | `app.js`, `modules/forecaster/analytics_subtabs.js`, `style.css`, `unit_conversions.py`, `core_utils.js` | Split JS modules passing `npm run check` & `npm test` |
| `P3-UX-1` | **P3** | Kitchen UX & Mobile Ergonomics | `index.html`, `modules/forecaster/analytics_subtabs.js`, `tests/e2e/v2_facelift_mobile.spec.js` | Debug drawer `?debug=1` gating + dynamic sellout badges |
| `P3-PIPE-1` | **P3** | Pipeline Reliability & Observability | `clover_api/ingest_itemized.py`, `clover_api/analytics/modules/`, root staging docs | Automated unmapped POS item alert + module hygiene audit |

---

## P0 — Critical (Security Exposure, Data Corruption & Broken Production Flows)

### Security & Zero-Trust

#### `P0-SEC-1` — Authenticate Telegram Webhook Requests in `access_agent`
- **Observed Gap:** `access_agent/src/index.js:157-235` (`handleTelegramWebhook`) parses JSON directly from any `POST` request and authorizes privileged actions (`approve:<email>`, `add_user`, `handleMakePublic` at `lines 1015-1110`) solely by comparing `update.callback_query?.from?.id` (`line 170`) or `update.message?.from?.id` (`line 228`) against `env.TELEGRAM_ADMIN_IDS`. It never verifies Telegram's `X-Telegram-Bot-Api-Secret-Token` HTTP header, nor does `access_agent/wrangler.toml` define a webhook secret. Any unauthenticated attacker knowing the Worker URL and an admin's numeric Telegram ID can forge a `POST` body to whitelist arbitrary emails or disable Cloudflare Zero Trust Access (`make public`).
- **Actionable Fix:** Enforce constant-time validation of `request.headers.get("X-Telegram-Bot-Api-Secret-Token")` against `env.TELEGRAM_WEBHOOK_SECRET` at the top of `handleTelegramWebhook` (rejecting mismatches with HTTP `401`/`403` before reading body actions) and document `TELEGRAM_WEBHOOK_SECRET` in `access_agent/wrangler.toml`. Guard `handleMakePublic` behind an interactive two-step confirmation token when invoked via chat.
- **Acceptance Criteria:**
  - `handleTelegramWebhook` returns `401`/`403` when `X-Telegram-Bot-Api-Secret-Token` is missing or invalid, even if `from.id` matches `TELEGRAM_ADMIN_IDS`.
  - Unit tests in `access_agent/test/test_parser.js` verify forged callback/message payloads fail without calling Cloudflare Access APIs.

#### `P0-SEC-2` — Eliminate Plaintext Wholesale Cost Exposure & Close Staging/Dev Server Bypasses
- **Observed Gap:**
  1. `clover_api/analytics/full_cogs.json` (`6.3 KB`), `analytics/full_cogs.json`, and `api/analytics/full_cogs.json` are **git-tracked** (`git ls-files`), and `clover_api/analytics/build_payloads.py:29, 80-83` embeds `full_cogs` (`meat_cost`, `bakery_cost`, `sides_cost`, `packaging_cost`), `daily_executive_brief`, and `ml_insights` into public `clover_api/analytics/payloads.js` (`1.3 MB`), loaded unconditionally by `index.html:1470`—contradicting `AGENTS.md` §6 (*"Never expose wholesale cost breakdowns to the public SPA"*). Meanwhile `access_agent/scripts/setup_access_lockdown.js:37` defaults to protecting only `sausage.allen.tools/clover_api/analytics/*`, leaving `api/analytics/*` and `analytics/*` outside the single default `ACCESS_DOMAIN`.
  2. Plaintext `clover_api/analytics/plate_cost_explorer.json` (`231 KB`), `analytics/plate_cost_explorer.json` (`231 KB`), and `api/analytics/plate_cost_explorer.json` (`231 KB`) generated by `scripts/plate_bom_line_item_report.py:506`, plus `clover_api/analytics/telegram_state.json` (`214 B`, `0644`), `/agent/`, `/analysis/`, `/services/`, `SPEC.md`, `DESIGN.md`, and `PLAN.md` are **not blocked** by `scripts/nginx_staging.conf:12-20`.
  3. `run_tests.sh:11` blocks `data, backups, backup_db, archive, agent, .loop` but **omits** `clover_api/data`, `analysis`, `services`, and `plate_cost_explorer.json`; `server.py:11-22` fails to block `.enc`, `.log`, `data/`, `backups/`, `backup_db/`, or `archive/`; `scripts/preview_server.py:16-21` binds **`0.0.0.0`** with `Access-Control-Allow-Origin: *` and **zero** path/extension blocking (exposing `.env`, `clover_api/.env`, and SQLite DBs on the LAN).
- **Actionable Fix:**
  - Remove plaintext `plate_cost_explorer.json` mirror writes outside encrypted/owner-only local vault exports (`data/reports/` with `0600`), stop bundling wholesale component costs (`full_cogs` / `bakery_cost` / `sides_cost` / `packaging_cost`) into unauthenticated public `payloads.js` (gate behind owner vault decryption `plate_cost_vault.enc.json` or Cloudflare Access-protected fetch), and align `setup_access_lockdown.js` to protect all analytics path prefixes.
  - Block `clover_api/data/`, `analysis/`, `services/`, `agent/`, `scripts/`, `clover_api/*.py`, `*plate_cost_explorer*.json`, `telegram_state.json`, and internal planning docs across `scripts/nginx_staging.conf`, `run_tests.sh`, `server.py`, and `scripts/preview_server.py` (binding `preview_server.py` strictly to `127.0.0.1`).
- **Acceptance Criteria:**
  - `curl -s -o /dev/null -w "%{http_code}"` against `http://127.0.0.1:8088` and `http://127.0.0.1:8013` returns `403`/`404` for `/clover_api/analytics/plate_cost_explorer.json`, `/analytics/plate_cost_explorer.json`, `/api/analytics/plate_cost_explorer.json`, `/clover_api/analytics/telegram_state.json`, `/clover_api/data/clover_sales.db`, `/.env`, `/agent/unit_conversions.ts`, `/analysis/`, and `/services/`.
  - Public `clover_api/analytics/payloads.js` contains zero plaintext wholesale line-item breakdowns (`full_cogs` decrypted or fetched only inside authenticated owner sessions).

---

### Forecasting & Yield Accuracy

#### `P0-FCST-1` — Fix Systemic Naive-UTC vs. `America/New_York` Day & Hour Bucketing
- **Observed Gap:** `clover_api/ingest.py:100, 158-159` saves `orders.created_time` and `order_line_items.created_time` as naive UTC (`pd.to_datetime(created_time, unit="ms")`) and writes `order_line_items.hour = dt.strftime("%H")` in **UTC**. Only `clover_api/analytics/hourly_actuals.py:35-51` and `clover_api/analytics/shift_forecast.py:51-53` convert UTC -> `America/New_York`. Every other downstream module buckets directly on UTC:
  - `clover_api/analytics/advanced_analytics.py:113-138`: queries raw `order_line_items.hour` (UTC) and plots `hours = range(11, 22)` labeled `11:00 am–9:00 pm`, shifting the **Sell-Out Prediction** chart **4–5 hours early** (actually plotting 6/7 AM–4/5 PM ET and dropping evening dinner rush!). Lines `52, 151, 181` also group SQLite `date(created_time)` in UTC.
  - `clover_api/analytics/portion_transformer.py:282, 315`: truncates naive UTC `created_time` via `.str.to_datetime(...).dt.date()`.
  - `clover_api/menu_map.py:70-73`: extracts `.dt.date()` and `.dt.hour()` without timezone conversion.
  - `clover_api/analytics/arima_baseline.py:90`, `dashboard.py:26` (`COUNT(DISTINCT date(created_time))`), `weather_impact.py:26` & `141` (`datetime.now()` UTC), `event_impact.py:25`, `anomaly_detector.py:38`, `ml_model.py:38`, `generate_historical_payload.py:12, 21, 28`, and `backend_router.py:24` all aggregate on UTC dates—spilling `7:00–9:00 PM ET` (`00:00–02:00 UTC` next day) dinner orders into the following date, including Sunday evening revenue leaking onto **Closed Monday**.
- **Actionable Fix:** Promote `utc_naive_to_local` (from `clover_api/analytics/hourly_actuals.py:35`) + vectorized pandas/polars UTC-to-`America/New_York` helpers into a shared module (`clover_api/tz_utils.py`), convert all SQLite date/hour queries and DataFrame pipelines (`portion_transformer.py`, `menu_map.py`, `advanced_analytics.py`, `arima_baseline.py`, `dashboard.py`, `weather_impact.py`, `event_impact.py`, `anomaly_detector.py`, `ml_model.py`, `generate_historical_payload.py`, `backend_router.py`) to group strictly by `America/New_York` local date/hour, and compute `order_line_items.hour_et` consistently.
- **Acceptance Criteria:**
  - Synthetic fixture test inserting an order at `2026-11-08 20:30 EST` (`2026-11-09 01:30 UTC`, Monday UTC / Sunday ET) asserts `0` Monday revenue/items across `portion_transformer.py`, `historical_payload.json`, `weather_impact.py`, `event_impact.py`, and `dashboard.py`.
  - `advanced_analytics.py` Sell-Out traces peak at real ET service hours (`12:00 PM`–`7:00 PM ET`) matching `hourly_actuals.json`.

#### `P0-FCST-2` — Fix `generate_historical_payload.py` Row-Counting Bug, Double-Counting & Fake Turkey Actuals
- **Observed Gap:**
  1. `generate_historical_payload.py:26` executes `SELECT item_name, count(*) as qty ... GROUP BY item_name` instead of summing normalized quantities—counting multi-quantity orders and thousandth-scaled weight items (`2500` = 2.5 lbs) as `1`.
  2. Lines `66-67` (`if "pork" in name and "rib" not in name`) double-count pork tacos/platters; `turkey` is completely absent from line-item actual aggregation and line `173` instead sets `r['actual_turkey_cooked_lbs'] = pred['turkey']['cooked_usable_lbs']`, making historical turkey "Actual vs. Target" audits self-referential!
  3. Line `8` reads `clover_api/data/clover_sales.db` (`5.1 MB`) rather than `data/clover_sales_master.db` (`12 MB`), losing older history when live DB rotates or resets.
- **Actionable Fix:** Refactor `generate_historical_payload.py` to query `resolve_db_path()`, convert timestamps to `America/New_York`, and aggregate actual daily meat weights via `portion_transformer.normalize_quantity()` + `explode_and_translate_portions()` (`SUM(quantity)`), removing arbitrary `rev_multiplier` floors and line `173` predicted-turkey backfill.
- **Acceptance Criteria:**
  - Historical `actual_brisket_cooked_lbs`, `actual_pork_cooked_lbs`, `actual_turkey_cooked_lbs`, and `actual_sausage_links` match `portion_transformer.py` on a fixture DB with multi-qty orders (`quantity=3`), weight items (`quantity=1500`), and zero turkey orders (`actual_turkey_cooked_lbs == 0.0`, never copied from `pred`).

#### `P0-FCST-3` — Remove Double-Counted Taco Meat in `dashboard.py` & Unify Stale Yield/Recipe Constants
- **Observed Gap:**
  1. `clover_api/analytics/dashboard.py:134-140, 168` adds `tacos_brisket * 0.625`, `tacos_pork * 0.625`, and `tacos_turkey * 0.25` **on top of** `brisket_pure_raw_lbs`, `pork_pure_raw_lbs`, and `turkey_pure_cooked_lbs`, despite `portion_transformer.py:86-137` (`PORTION_MAP`) already exploding taco meat (`+0.2 lb` cooked per taco) into `brisket_lbs`, `pulled_pork_lbs`, and `turkey_lbs` (confirmed by the comment on `dashboard.py:134`!). That double-counts taco protein demand in SARIMAX forecasts.
  2. `clover_api/analytics/portion_transformer.py:364-367` hardcodes `10.0` lbs raw per turkey breast instead of `UNIT_CONVERSIONS["turkey"]` (`4.29` lbs raw / `3.0` lbs cooked in `clover_api/analytics/unit_conversions.py:55-65`), and lines `301, 358-359` hardcode `0.44` / `8.0` instead of reading `UNIT_CONVERSIONS["pork_butt"]`.
  3. `clover_api/menu_map.py:83-88` divides all `sausage_links` by `1000.0` unconditionally (turning a 1-unit sausage plate/link order into `0.001` links when not weighted in thousandths).
  4. `clover_api/analytics/recipe_bom.json` diverges from canonical specs: line `19` sets `dino_ribs` yield to `0.65` (vs `0.50` in `unit_conversions.py:52`); line `138` sets `rosebuds_order.meat_cut` to `"pork"` (vs brisket in `dashboard.py:136`, `food_cost_engine.py:142`, and `app.js:2066`); lines `31-58` set all sandwiches to `0.33` cooked lbs (`5.28 oz`) vs `portion_transformer.py:58-75` (`0.3` lbs / `4.8 oz`) vs `food_cost_engine.py:123-125` (`7 oz` brisket / `8 oz` pork / `5 oz` turkey).
  5. `agent/unit_conversions.ts:43-46` & `agent/tests/test_agent_analytics.test.ts:117-133` still model **14.0 lb brisket packers / 70 lb cases (`0.411` yield)** instead of the invoice-confirmed **16.4 lb packers / 82 lb cases (`0.35` yield)** in `unit_conversions.py:13-22` and `.loop/patterns.md:4`.
- **Actionable Fix:** Remove redundant taco additions in `dashboard.py:135-140, 168` (or cleanly separate non-exploded vs exploded categories), make `portion_transformer.py` pull every yield/piece weight from `UNIT_CONVERSIONS`, add the `>= 100.0` scale guard to `menu_map.py:84-88`, reconcile `recipe_bom.json` + `food_cost_engine.py` + `PORTION_MAP` portion weights, and update `agent/unit_conversions.ts` + `agent/tests/test_agent_analytics.test.ts` to `16.4 lb` / `0.35` yield.
- **Acceptance Criteria:**
  - Fixture order of `10` brisket tacos produces exact single-counted `2.0 lbs` cooked brisket (`~5.7 lbs` raw) in both `portion_transformer.py` and `dashboard.py`.
  - `clover_api/tests/test_calculations.py` and `(cd agent && npm test)` pass with `100%` parity against `UNIT_CONVERSIONS`.

---

### Kitchen UX & Mobile Ergonomics

#### `P0-UX-1` — Repair Broken Async Flow & Partial UI Hydration in "Refresh Data" (`#btn-refresh-analytics`)
- **Observed Gap:** In `app.js:513-588`, `updateSyncStatusTime()` is **not `async`** and returns `undefined`. Consequently, `await updateSyncStatusTime()` inside the click handler (`app.js:608`) resolves immediately before `fetchJsonSafe('clover_api/analytics/sync_status.json...')` (`line 579`) settles, and binds stale `window.BBQ_PAYLOADS` *before* `payloads.js` reloads on lines `611-622`. Once `payloads.js` finishes reloading (`lines 616-622`), the handler only redraws Plotly charts (`lines 625-642`) and **never** calls `updateSyncStatusTime()`, `hydrateSubtabStatCards()`, `hydrateExplainerLines()`, `initDailyPitIntelligence()`, or `renderPlateCostExplorer()`, leaving sync timestamps, stat strips, Reports brief, and Plate Cost cards stale until a full browser reload.
- **Actionable Fix:** Make `updateSyncStatusTime()` `async` returning its fetch Promise; inside `#btn-refresh-analytics` click handler, reload `payloads.js` (and/or fetch fresh JSON) *first*, then `await updateSyncStatusTime()`, and invoke `hydrateSubtabStatCards()`, `hydrateExplainerLines()`, `initDailyPitIntelligence()`, `renderAdvancedAnalytics()`, and active subtab renderers.
- **Acceptance Criteria:**
  - Playwright test mocking an updated `payloads.js` + `sync_status.json` response asserts clicking `#btn-refresh-analytics` on `http://127.0.0.1:8088` updates `#last-updated-time`, `#data-last-pulled`, `.subtab-stat-strip` cards, and `#daily-brief-insight` without reloading the page.

---

## P1 — High-Impact (Model Coherence, Real Data Integrity, Zero-Trust Hardening & CI Parity)

### Forecasting & Yield Accuracy

#### `P1-FCST-1` — Reconcile Split-Brain Forecasting Engines & Fix Broken `MinTraceReconciler` Integration
- **Observed Gap:**
  1. Two independent demand models power the app: the web 14-day prep cards (`clover_api/analytics/dashboard_payload.json` via `arima_baseline.py` + `dashboard.py`) and the historical comparison / daily brief / Telegram pipeline (`generate_historical_payload.py:141`, `scripts/daily_insight_engine.py`, `scripts/update_predictive_cache.py` via `scripts/meat_forecast.py` `MultiMeatForecaster`). As a result, recalibrating pork butts in `scripts/meat_forecast.py` leaves `dashboard_payload.json` web prep targets unchanged.
  2. `scripts/meat_forecast.py:231-240` invokes `MinTraceReconciler().reconcile(...)` passing `"Beef"`, `"Poultry"`, `"Pulled Pork"`, and `"Turkey"` keys that do **not** exist in `DEFAULT_HIERARCHY` (`clover_api/analytics/modules/hierarchical/reconciler.py:9-16` expects `"Brisket"`, `"Pork"`, `"Ribs"`, `"Turkey"`, `"Sausage"`, `"Sides"`, `"Sliced Brisket"`, `"Chopped Brisket"`, `"Smoked Turkey Breast"`, etc.), corrupting `ts_intelligence.reconciled` via missing-key zeros, while passing a synthetic 3-point list `[0.9x, x, 1.1x]` into `compute_quantile_prep_buffer()`.
  3. `scripts/meat_forecast.py` also contains stale docstrings/fields (`line 14` `"40% net yield"`, `line 40` `"cook_yield": 0.41`, `line 44` `"lbs_per_plate": 6.0` vs `4.0` in `unit_conversions.py:50`) and `_log_alert()` (`line 309-311`) writes directly to git-tracked `.loop/log.md` during runtime drift detection.
- **Actionable Fix:** Unify `dashboard.py` and `MultiMeatForecaster` outputs behind a shared daily calibration layer; map `MinTraceReconciler` category/item keys cleanly to `DEFAULT_HIERARCHY` and feed genuine historical weekday distributions into `compute_quantile_prep_buffer()`; redirect `_log_alert()` to a gitignored runtime log (`logs/drift_alerts.log`) instead of mutating `.loop/log.md`.
- **Acceptance Criteria:**
  - `dashboard_payload.json` and `scripts/meat_forecast.py` report matching weekday piece targets (e.g., `3–4` pork butts Tue–Fri via `scripts/verify_pork_butt_backtest.py`) for identical open dates.
  - Running `MultiMeatForecaster` unit/drift tests never modifies `.loop/log.md` and `ts_intelligence.reconciled` satisfies exact `Store == sum(Categories) == sum(Items)` coherence without zeroed `"Brisket"`/`"Pork"`/`"Turkey"` leaves.

#### `P1-FCST-2` — Purge Synthetic Fallbacks, Restore Live Weather Current Data & Unify DB Resolution
- **Observed Gap:**
  1. Only `clover_api/analytics/portion_transformer.py:143-151` implements `resolve_db_path()` (`data/clover_sales_master.db` `12 MB` preferred over `clover_api/data/clover_sales.db` `5.1 MB`); `hourly_actuals.py`, `dashboard.py`, `weather_impact.py`, `event_impact.py`, `shift_forecast.py`, `advanced_analytics.py`, `anomaly_detector.py`, `ml_model.py`, `generate_historical_payload.py`, and `backend_router.py` hardcode `DB_PATH` (`clover_sales.db`).
  2. `clover_api/analytics/advanced_analytics.py:160-166` fabricates Dino Rib vs. Pork Rib cannibalization using `np.random.choice([0, 5, 10])` when `dino_qty.sum() == 0`, and lines `106-110, 140-147` fall back to static mock arrays; `arima_baseline.py:113` falls back to `np.random.uniform(2000, 3000)`.
  3. `scripts/hourly_quick_wind_detector.py:296` and `scripts/telegram_dispatcher.py:235, 284, 530` read `weather_payload.json["current"]`, which `clover_api/analytics/weather_impact.py:300-310` never emits—disabling real-time stack-draft rain/cold warnings.
  4. `scripts/hourly_quick_wind_detector.py:305, 326, 330` uses naive UTC `datetime.now()` and surfaces `all_detected_alerts[-1]` across historical days as if happening "right now"; `scripts/update_predictive_cache.py:194, 277, 299` emits hardcoded `2026-10-05...` profile dates and fixed `48.50` ticket averages.
  5. `clover_api/analytics/cost_engine.py:246` computes dino cost via `dino_ribs * (4.0 / 3.0)` (ignoring `4.0 lb/rib` in `unit_conversions.py:50`) and `export_full_cogs_payload` leaves `calculate_line_item_bom_cost()` (`line 92`) unused, approximating non-meat costs via `gross_rev / 48.50`.
- **Actionable Fix:** Centralize `resolve_db_path()` in `clover_api/secure_config.py`; replace all `np.random`/mock arrays with explicit `"insufficient_data"` states handled cleanly by the UI; populate `weather_payload.json["current"]` (Jacksonville Open-Meteo `current` temp, precip, wind); anchor `hourly_quick_wind_detector.py` and `update_predictive_cache.py` to `ZoneInfo("America/New_York")` current-day windows; reconcile Dino Rib unit weighting and wire `calculate_line_item_bom_cost()` for actual itemized non-meat COGS.
- **Acceptance Criteria:**
  - `grep -n "np.random"` across `clover_api/analytics/` returns zero matches in production paths.
  - `weather_payload.json` contains a populated `"current"` block with `America/New_York` timestamp; `hourly_quick_wind_detector.py` only marks alerts from today's local date as `active_alert`.

---

### Security & Zero-Trust

#### `P1-SEC-1` — Remediate `access_agent` XSS / Injection / Overflow & Hardening Gaps in `telegram_dispatcher.py`
- **Observed Gap:**
  1. `access_agent/src/index.js:542, 546` assigns `statusDiv.innerHTML = '<strong>Request Sent!</strong><br>' + data.message` and `'<strong>Error:</strong> ' + data.error` inside `serveRequestAccessHtml()`, creating a DOM XSS sink if error/response fields reflect user input.
  2. Lines `115-119` interpolate unescaped user `name` and `note` fields directly into Telegram `parse_mode: "Markdown"`, enabling Markdown spoofing.
  3. Lines `125-126` pass raw `approve:${email}` / `deny:${email}` in `callback_data`, silently failing Telegram Bot API validation (`64`-byte limit) for emails `> 56` chars.
  4. `POST /api/request-access` (`lines 49-152`) sets `Access-Control-Allow-Origin: *` with no Cloudflare Turnstile verification or rate limiting, allowing unauthenticated bots to flood pitmaster Telegram chats.
  5. `scripts/telegram_dispatcher.py:566` passes `GEMINI_API_KEY` in the URL query string (`?key=...`) instead of the `x-goog-api-key` header; line `584` reflects unescaped `query` inside Telegram HTML (`<i>{query}</i>`); line `47` supports `telegram_config.json`, which is absent from `.gitignore`; line `31` uses `os.umask(0o022)` for `telegram_state.json`.
- **Actionable Fix:** Replace `innerHTML` with `document.createElement`/`textContent` in `access_agent/src/index.js`; escape Telegram Markdown/HTML inputs (`html.escape` in Python); use short HMAC-signed or KV-stored callback IDs `<= 64` bytes; add Turnstile/rate limiting + scoped CORS origin (`https://sausage.allen.tools`); move Gemini key to HTTP header, add `telegram_config.json` to `.gitignore`, and `chmod 0600` `telegram_state.json`.
- **Acceptance Criteria:**
  - Submitting HTML/Markdown payloads (`<img src=x onerror=alert(1)>`, `*bold*`, 70-character email) to `handleWebRequestAccess` executes zero scripts in DOM, preserves valid `<= 64`-byte `callback_data`, and escapes Telegram payloads in unit tests.
  - `scripts/telegram_dispatcher.py` sends Gemini requests using `x-goog-api-key` header only and passes `scripts/secure_data_vault.py audit`.

#### `P1-SEC-2` — Tighten `index.html` CSP & Standardize Local Dev Server Isolation (`server.py`, `preview_server.py`)
- **Observed Gap:** `index.html:9` specifies `script-src 'self' 'unsafe-eval'; style-src 'self' 'unsafe-inline'`. `server.py:11-22` only filters dotfiles and 8 extensions (exposing `.enc`, `.log`, `data/`, `backups/`, `archive/`), and `scripts/preview_server.py:16-21` binds `0.0.0.0` with no filtering and wildcard CORS.
- **Actionable Fix:** Audit vendored `plotly-2.35.2.min.js` dependency on `'unsafe-eval'` (switch to `plotly-strict` / D3-only rendering where feasible so `'unsafe-eval'` can be removed from CSP) and extract a shared blocklist module or consistent denylist across `server.py`, `scripts/preview_server.py` (bound to `127.0.0.1` only), `run_tests.sh`, and `scripts/nginx_staging.conf`.
- **Acceptance Criteria:**
  - `server.py` and `scripts/preview_server.py` listen strictly on `127.0.0.1`, restrict CORS to localhost origins, and return HTTP `403` for dotfiles, `.db`, `.sqlite`, `.enc`, `.log`, `data/`, `backups/`, `archive/`, `agent/`, `services/`, and `analysis/`.

---

### Kitchen UX & Mobile Ergonomics

#### `P1-UX-1` — Standardize Frontend Dates & Presets on `window.ShopTime` (`America/New_York`)
- **Observed Gap:** `app.js:688-799` (`updatePresetHorizon`, `updatePresetWeekend`, `updatePresetDay`, `updatePresetThirdSaturday`) and `app.js:818-824, 1011-1023` build dates using browser-local `new Date()` + `getTimezoneOffset()`. Anyone viewing outside `America/New_York` (or around midnight UTC/local shifts) gets wrong target dates for `Today`, `Yesterday`, `Weekend`, and `3rd Saturday`. Fallback paths in `modules/forecaster/analytics_subtabs.js:294-298, 1215-1216, 1255-1261` and `d3_charts.js:850-852` also fall back to browser `toLocaleDateString('en-CA')`.
- **Actionable Fix:** Replace every preset, KPI date comparison, and calendar helper with `window.ShopTime.shopDateStr()` / `getEffectiveNow()` (using `tz_utils.js` weekday arithmetic cleanly anchored to `America/New_York`), ensuring `tz_utils.js` executes deterministically before dependent scripts.
- **Acceptance Criteria:**
  - Playwright test running with `timezoneId: 'America/Los_Angeles'` and `timezoneId: 'UTC'` at boundary hours (e.g., `10:30 PM PST` / `00:30 UTC`) verifies `#btn-preset-today` and `#forecast-start-date` resolve to the exact current `America/New_York` date.

#### `P1-UX-2` — Eliminate `Math.max(1, ...)` Non-Zero Clamping, Stale Accordion Labels, `$48.50` Constant & Telegram Jargon
- **Observed Gap:**
  1. `app.js:1166-1167, 1441, 1458, 1884, 1901, 1949, 2057-2059` apply `Math.max(1, Math.ceil(...))`, rendering `1 Brisket`, `1 Butt`, or `1 Turkey Breast` even when demand pounds equal `0` on an open day; `app.js:1439-1441` mixes `Math.round(cooked / 5.75)` and `Math.ceil(raw / 16.4)` so `sold + remaining` mismatches displayed total pieces.
  2. `modules/forecaster/analytics_subtabs.js:1943-1958` updates `aria-expanded` and `body.hidden` on Plate Cost card click without updating the footer span (`"N line items ▼"` vs `"Hide line items ▲"` at `line 1933`).
  3. `app.js:1604, 1624-1625, 1862-1863, 2056` and `scripts/update_predictive_cache.py:277, 299` hardcode `$48.50` average ticket instead of rolling POS `total_usd / orders`.
  4. `scripts/telegram_dispatcher.py:371-373, 408, 459-466` still outputs banned jargon (`"Z-Score"`, `"AOV (Avg Ticket)"`, `"Velocity"`) prohibited by `.loop/patterns.md:13`, and lines `514-520` list only 6 stale sausage recipes (`10 lbs` birria vs canonical `5.0 lbs` in `modules/recipes/sausage_calc.js:231`, omitting `Classic Texas Beef`, `Jalapeño Cheddar`, `Mild Sausage`, and `Mexican Chorizo`).
- **Actionable Fix:** Guard piece counts with `rawLbs > 0 ? Math.ceil(...) : 0`; reconcile rounded sold/remaining vs total counts; update the footer chevron text in `analytics_subtabs.js:1956`; supply observed 30-day rolling AOV in `dashboard_payload.json`; rewrite `telegram_dispatcher.py` templates to pass jargon quarantine and read canonical 10 sausage recipes from shared JSON/data.
- **Acceptance Criteria:**
  - Clicking any Plate Cost card toggles footer text between `"N line items ▼"` and `"Hide line items ▲"`.
  - Zero-demand meat inputs display `0` pieces; `telegram_dispatcher.py` output passes `BANNED_JARGON` checks from `verify_bi_insight_engine.py` and prints all `10` sausage formulations accurately.

#### `P1-UX-3` — Enforce Mobile `>= 16px` Legibility & `>= 48px` Tap Targets Across All Controls
- **Observed Gap:** `style.css:51` sets base `body { font-size: 13px; }`. Under `@media (max-width: 767px)` (`style.css:2076-2082, 3940-3942, 4320-4326`), `16px`/`1rem` overrides cover Executive Brief and select Plate Explorer rows, leaving `.recipe-info-desc` (`12px`), `.ing-label` (`11px`), `.ing-desc` (`10px`), `.plate-bom-note` (`0.82rem`), `.plate-item-foot-row` (`0.86rem`) under `16px`. Meanwhile, `#btn-refresh-analytics` (`index.html:1448`, inline `padding: 0.4rem 0.8rem`), `.cal-filter-btn` (`style.css:687`, `min-height: 44px`), and `.calendar-nav-btn` (`style.css:1721`, `min-height: 44px`) fall below the `48px` elbow-tap target invariant (`AGENTS.md` §5, `CODING_STANDARDS.md` §1).
- **Actionable Fix:** Remove inline sizing on `#btn-refresh-analytics` in `index.html:1448`, raise `.refresh-btn`, `.cal-filter-btn`, and `.calendar-nav-btn` to `min-height: 48px`, and promote mobile body/recipe/ingredient/BOM text under `@media (max-width: 767px)` to `>= 16px`.
- **Acceptance Criteria:**
  - Playwright check at `375x812` and `844x390` on `http://127.0.0.1:8088` verifies `boundingBox().height >= 48` for `#btn-refresh-analytics`, `.cal-filter-btn`, `.calendar-nav-btn`, and computed `fontSize >= 16` across primary readable copy on both tabs with `scrollWidth <= innerWidth`.

---

### Pipeline Reliability & Observability

#### `P1-PIPE-1` — Add Branch Guardrails to `cron_smokehouse_pipeline.sh`, Deduplicate `build_payloads()` & Add Incremental Clover Ingest
- **Observed Gap:**
  1. `scripts/cron_smokehouse_pipeline.sh:103-107` unconditionally runs `git commit` + `git pull --rebase -X theirs --autostash origin master && git push origin master` regardless of active branch—colliding with `staging/recommendations-sandbox` if triggered locally. It also skips `ml_features.py`, `weather_impact.py`, `event_impact.py`, `shift_forecast.py`, and `advanced_analytics.py` executed in `.github/workflows/update_clover_data.yml:59-69`.
  2. Both `scripts/cron_smokehouse_pipeline.sh:87+99` and `.github/workflows/update_clover_data.yml:71+80` invoke `scripts/daily_insight_engine.py` (which calls `build_payloads()` at `line 396-397`) and then run `clover_api/analytics/build_payloads.py` a second time.
  3. `clover_api/ingest.py:64-90, 146` re-downloads full historical Clover orders (`limit=1000`) and executes `if_exists="replace"` on `clover_api/data/clover_sales.db` every 30 minutes instead of incremental `modifiedTime` watermarks + upserts.
- **Actionable Fix:** Add a strict active-branch check (`git branch --show-current == "master"`) + lockfile (`flock`) in `cron_smokehouse_pipeline.sh`, add `--no-bundle` flag (or remove the implicit `build_payloads()` call from `daily_insight_engine.py`), align stage parity with `update_clover_data.yml`, and support incremental Clover `filter=modifiedTime>=...` sync with idempotent SQLite upserts.
- **Acceptance Criteria:**
  - Running `cron_smokehouse_pipeline.sh` while checked out on `staging/recommendations-sandbox` skips git push/rebase safely without touching branch state.
  - Full pipeline run executes `build_payloads.py` once and incremental ingest completes in `< 5` API pages on steady-state runs.

#### `P1-PIPE-2` — Eliminate CI vs. Local Divergence in `ml_data_intelligence_engine.py` & Align Workflow Environments
- **Observed Gap:** `scripts/ml_data_intelligence_engine.py:62-95` reads gitignored local spreadsheets inside `data/` (`yellow_rose_bbq_cogs.csv`, `yellow_rose_bbq_wholesale_yields.csv`, US Foods CSVs), causing GitHub Actions (`update_clover_data.yml`) and local cron to overwrite `clover_api/analytics/ml_insights.json` with different insight counts. Additionally, `.github/workflows/ci.yml:25` and `update_clover_data.yml:31` run Python `3.11` (vs `.venv` `3.13`), `update_clover_data.yml:37` duplicates `requirements.txt` manually, and `update_clover_data.yml:96` runs `git checkout -- .`.
- **Actionable Fix:** Keep vendor-invoice/COGS audit rows strictly in private encrypted/local outputs while ensuring public `ml_insights.json` computes deterministically solely from git-tracked/POS-derived JSONs; install dependencies via `pip install -r requirements.txt` and align Python versions.
- **Acceptance Criteria:**
  - Running `scripts/ml_data_intelligence_engine.py` with `data/*.csv` hidden vs present emits byte-identical `clover_api/analytics/ml_insights.json`.

---

### Testing & Staging Automation

#### `P1-TEST-1` — Wire Untested Suites into `ci.yml`, Isolate `test_pipeline.py` & Fix Stale E2E/Security Tests
- **Observed Gap:**
  1. `.github/workflows/ci.yml` executes only `npm run check` and `npm test` (Playwright), leaving `.venv/bin/python -m unittest discover -s clover_api/tests`, `(cd access_agent && npm run check && npm test)`, `node --check sync_trigger/src/index.js`, `(cd agent && npm test)`, `scripts/verify_bi_insight_engine.py`, and `scripts/secure_data_vault.py audit` completely unguarded in PR CI.
  2. `clover_api/tests/test_pipeline.py:23-52` writes directly into tracked `clover_api/analytics/*.json` (leaving dirty git diffs on `category_payload.json` & `event_payload.json`) and `lines 61-65` omit standalone execution tests for `dashboard.py`, `arima_baseline.py`, `build_payloads.py`, `hourly_actuals.py`, and `daily_insight_engine.py`.
  3. `clover_api/test_web_security_and_payloads.py` lives outside `clover_api/tests/` (never auto-discovered), binds port `8088` (colliding with `docker-compose.staging.yml`), checks obsolete `arima_payload.json` (`line 91`), and performs zero negative HTTP `403` tests on `.env`/DBs/private dirs.
  4. `tests/e2e/console_cleanliness.spec.js:43-50, 81` skips `#btn-subtab-reports` and `#btn-subtab-plate-costs` and references removed `#btn-preset-30`.
  5. `access_agent/test/test_parser.js` hardcodes `"All 8 unit tests passed"` for 11 assertions and does not cover `handleTelegramWebhook` or XSS checks.
- **Actionable Fix:** Add Python `unittest` (with `ANALYTICS_DIR` patched to `tempfile.TemporaryDirectory()` in `test_pipeline.py`), `access_agent`, `sync_trigger`, and `agent` TS jobs to `.github/workflows/ci.yml`; move/rewrite `test_web_security_and_payloads.py` under `clover_api/tests/` using ephemeral port `0` (plus staging `8088` target option) testing `403` enforcement; update `console_cleanliness.spec.js` to visit Reports & Plate Cost subtabs and current preset IDs.
- **Acceptance Criteria:**
  - `.venv/bin/python -m unittest discover -s clover_api/tests` leaves `git status` clean (`0` modified files under `clover_api/analytics/`).
  - PR CI workflow runs JS checks, Playwright E2E, Python `unittest`, `access_agent` tests, `sync_trigger` check, and `agent` TS tests.

---

## P2 — Operational & UX (Asset Weight, Log Hygiene, Telemetry & Staging Hardening)

### Performance & Asset Hygiene

#### `P2-PERF-1` — Lazy-Load 4.4 MB `plotly-2.35.2.min.js` & Split 1.3 MB `payloads.js` by Tab/Vault State
- **Observed Gap:** `index.html:15-16` loads `plotly-2.35.2.min.js` (`4.4 MB`) and `d3.v7.min.js` (`274 KB`) synchronously in `<head>` without `defer`, blocking first paint on the default Sausage Prep tab (`#tab-sausage-tracker`), which renders zero charts. `index.html:1470` synchronously loads `clover_api/analytics/payloads.js` (`1.3 MB`) on initial page load, forcing kitchen phones over cellular to parse `308 KB` `plate_cost_vault.enc.json`, `312 KB` `predictive_payload.json`, and `171 KB` `historical_payload.json` even when never opening analytics or unlocking the owner vault.
- **Actionable Fix:** Load `plotly-2.35.2.min.js` and `d3.v7.min.js` dynamically on demand when `#tab-forecasting-analytics` is activated (`Promise`-cached loader with graceful retry), extract `plate_cost_vault.enc.json` (`308 KB`) out of `payloads.js` so `modules/forecaster/analytics_subtabs.js` fetches it only when unlocking Plate Costs, and split secondary analytics payloads (`historical_payload`, `ml_insights`) into async subtab loads with offline fallback.
- **Acceptance Criteria:**
  - Cold mobile load (`375x812`) of `#tab-sausage-tracker` on `http://127.0.0.1:8088` downloads `< 600 KB` total JS/data and completes interactive hydration without downloading `plotly-2.35.2.min.js` or `plate_cost_vault.enc.json` until `#tab-forecasting-analytics` / `#btn-subtab-plate-costs` is clicked.

#### `P2-PERF-2` — Rotate 30 MB Unbounded Logs & Remove Orphaned / Duplicate Repo Artifacts
- **Observed Gap:** `clover_api/analytics/backup.log` (`26 MB`) and `clover_api/analytics/cron.log` (`3.7 MB`) accumulate unbounded inside `clover_api/analytics/`. Orphaned `clover_api/analytics/arima_payload.json` (`7.7 KB`, Sep 21 artifact) sits alongside active `category_payload.json` (`12 KB`), and `modules/shared/core_utils.js:612, 617` exports `global.KITCHEN_UNIT_SPECS = KITCHEN_UNIT_SPECS;` twice.
- **Actionable Fix:** Move cron logs out of `clover_api/analytics/` into `logs/` with bounded rotation (`logrotate` or Python `RotatingFileHandler`), archive `arima_payload.json` into `archive/` once test references migrate to `category_payload.json`, and deduplicate `core_utils.js:617`.
- **Acceptance Criteria:**
  - Zero `.log` files > 2 MB reside inside `clover_api/analytics/`, `arima_payload.json` has no active references, and `core_utils.js` passes `npm run check`.

---

### Pipeline Reliability & Observability

#### `P2-PIPE-1` — Surface Per-Stage Pipeline Health in `sync_status.json` & Frontend Status Pill
- **Observed Gap:** `scripts/cron_smokehouse_pipeline.sh:42-95` catches stage failures with `|| echo "[WARN]..."` and `|| true`, then writes `sync_status.json` (`build_payloads.py:101-106`) with unconditional `"status": "success"`—masking partial failures (`ingest.py`, `arima_baseline.py`, `weather_impact.py`) behind a green `"Live Sync"` badge.
- **Actionable Fix:** Record per-stage exit codes, row counts, and timestamps in `sync_status.json["stages"]` during cron/Action runs, flag `"status": "degraded"` when any critical stage fails, and render a concise amber warning indicator on `#last-updated-time` / `#data-last-pulled` (`app.js:560-569`).
- **Acceptance Criteria:**
  - Simulated failure of a single analytics stage writes `"status": "degraded"` into `sync_status.json` and surfaces an amber pill in Playwright UI tests without breaking chart rendering.

#### `P2-PIPE-2` — Standardize `locked` Order SQL Filter Parity Across All Analytics Readers
- **Observed Gap:** `clover_api/analytics/hourly_actuals.py:79` filters `lower(COALESCE(state, '')) = 'locked'` (excluding `state IS NULL`), `dashboard.py:26` filters `lower(state)='locked'`, whereas `weather_impact.py:25`, `event_impact.py:24`, `shift_forecast.py:22`, `advanced_analytics.py:52, 181`, `anomaly_detector.py:33`, and `ml_model.py:37` filter `lower(state)='locked' OR state is null`. Meanwhile `portion_transformer.py:157-160` joins `order_line_items` onto `orders`.
- **Actionable Fix:** Provide one shared SQL filter helper (`LOCKED_ORDER_FILTER`) and settled-order helper in `clover_api/secure_config.py` (verifying whether any real historical rows in `clover_sales_master.db` rely on `state IS NULL` vs `'locked'`).
- **Acceptance Criteria:**
  - Automated parity test confirms daily revenue sums agree to the cent across `hourly_actuals.py`, `dashboard.py`, `weather_impact.py`, `event_impact.py`, and `generate_historical_payload.py`.

---

### Testing & Staging Automation

#### `P2-TEST-1` — Harden Staging Container (`docker-compose.staging.yml`) & Stop Mutating Tracked `local_server.py`
- **Observed Gap:**
  1. `docker-compose.staging.yml` lacks a `healthcheck` and `read_only: true` runtime constraints; `scripts/nginx_staging.conf` omits `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, and `Referrer-Policy`.
  2. `scripts/test_staging_suite.sh` does not probe live HTTP `200`/`403` security responses against `http://127.0.0.1:8088` when the container is running.
  3. `run_tests.sh:2` overwrites git-tracked `local_server.py` on every `npm test` run.
- **Actionable Fix:** Add healthcheck + Nginx security headers in `docker-compose.staging.yml` and `scripts/nginx_staging.conf`; extend `scripts/test_staging_suite.sh` with optional/auto-detected `http://127.0.0.1:8088` security & smoke checks; change `run_tests.sh` to write its temporary server to `/tmp/yrb_test_server.py` (or keep `local_server.py` canonical and static).
- **Acceptance Criteria:**
  - `npm test` leaves `git diff local_server.py` empty; `bash scripts/test_staging_suite.sh` verifies both `8013` Playwright E2E and `127.0.0.1:8088` `200`/`403` header contracts.

---

## P3 — Architecture & Polish (Maintainability, Schema Governance & UX Refinements)

### Performance & Asset Hygiene

#### `P3-ARCH-1` — Modularize Monolithic `app.js` / `analytics_subtabs.js` / `style.css` & Single-Source Specs
- **Observed Gap:** `app.js` (`2,369` lines, `132 KB`), `modules/forecaster/analytics_subtabs.js` (`2,099` lines), and `style.css` (`4,426` lines, `91 KB`) have accumulated large monolithic functions and duplicate mobile `@media (max-width: 767px)` / `@media (max-width: 768px)` blocks (`lines 934, 1630, 2071, 2197, 3934, 4314`). Yield/portion/AOV specs are replicated across `unit_conversions.py`, `food_cost_engine.py`, `portion_transformer.py`, `recipe_bom.json`, `scripts/meat_forecast.py`, `core_utils.js`, `app.js`, `telegram_dispatcher.py`, and `agent/unit_conversions.ts`.
- **Actionable Fix:** Split `app.js` and `analytics_subtabs.js` into focused `modules/` submodules (`date_presets.js`, `kpi_blending.js`, `forecast_chart.js`, `plate_explorer.js`, `sync_manager.js`), consolidate `style.css` breakpoints, and generate `KITCHEN_UNIT_SPECS` (JS/TS) from a single JSON schema (`unit_conversions.json` + Python check in `test_calculations.py`).
- **Acceptance Criteria:**
  - No single frontend module exceeds ~700 lines, zero duplicate `@media (max-width: 767px)` rules exist, and JS/TS/Python spec parity passes cleanly on CI.

---

### Kitchen UX & Mobile Ergonomics

#### `P3-UX-1` — Gate Debug Drawer Behind `?debug=1` & Compute Sell-Out Face Callouts Dynamically
- **Observed Gap:** `index.html:26-28` renders `#btn-toggle-debug-drawer` ("UI & Viewport Controls") prominently in the top kitchen header on every production load, sacrificing screen height on small phones (`tests/e2e/v2_facelift_mobile.spec.js:71-106` relies on it). Meanwhile `modules/forecaster/analytics_subtabs.js:281-283` injects hardcoded mobile face callouts `'Brisket (~7:45 PM)', 'Ribs (~6:30 PM)', 'Sausage (In Stock)'` on `#plotly-sellout-chart` regardless of live trace data.
- **Actionable Fix:** Reveal `#btn-toggle-debug-drawer` only when `?debug=1` or `localStorage.yrb_debug === '1'` (updating `tests/e2e/v2_facelift_mobile.spec.js` to visit `/?debug=1`), and compute `#plotly-sellout-chart` mobile face callouts from actual inflection hours in `advanced_payload.json` once `P0-FCST-1` fixes the ET hour shift.
- **Acceptance Criteria:**
  - Default `/` header has zero debug clutter; `/?debug=1` preserves full debug drawer functionality in `v2_facelift_mobile.spec.js`; `#plotly-sellout-chart` mobile strip matches plotted trace peaks/sellouts.

---

### Pipeline Reliability & Observability

#### `P3-PIPE-1` — Reconcile `clover_api/analytics/modules/*` Experimental Engines & Monitor Unmapped POS Menu Items
- **Observed Gap:** `clover_api/analytics/modules/` contains experimental packages (`causal/causal_impact_analyzer.py`, `motifs/stumpy_motifs.py`, `probabilistic/darts_pipeline.py`) outside `P1-FCST-1` with varying production wiring. Meanwhile `clover_api/ingest_itemized.py:57` fetches Clover `items` without alerting when active high-revenue Clover menu items fall into `classify_item(...) == "other"` inside `menu_map.py`.
- **Actionable Fix:** Add an unmapped-item audit report during `ingest_itemized.py` / `portion_transformer.py` (logging top unknown Clover items by 30-day revenue so new specials never silently drop out of meat prep), and either write deterministic tests + integrations for `causal/`/`motifs/` modules or archive unused prototypes cleanly.
- **Acceptance Criteria:**
  - Introducing a synthetic top-selling unmapped POS item surfaces a warning naming the item in pipeline logs; zero dead/untested imports remain under `clover_api/analytics/modules/`.

---

## Iterative Execution Order on `staging/recommendations-sandbox` (`http://127.0.0.1:8088`)

1. **Sprint 1 — Zero-Trust Lockdown & Critical Data Fixes (P0):** `P0-SEC-1`, `P0-SEC-2`, `P0-FCST-1`, `P0-FCST-2`, `P0-FCST-3`, `P0-UX-1`.
2. **Sprint 2 — Model Unification, Client Timezone & CI Gate Parity (P1):** `P1-FCST-1`, `P1-FCST-2`, `P1-SEC-1`, `P1-SEC-2`, `P1-UX-1`, `P1-UX-2`, `P1-UX-3`, `P1-PIPE-1`, `P1-PIPE-2`, `P1-TEST-1`.
3. **Sprint 3 — Asset Budgeting, Telemetry & Staging Hardening (P2):** `P2-PERF-1`, `P2-PERF-2`, `P2-PIPE-1`, `P2-PIPE-2`, `P2-TEST-1`.
4. **Sprint 4 — Modular Refactor & UX/Pipeline Polish (P3):** `P3-ARCH-1`, `P3-UX-1`, `P3-PIPE-1`.

### Standard Verification Checklist Per Sprint on Staging
```bash
npm run check
node --check sync_trigger/src/index.js
(cd access_agent && npm run check && npm test)
(cd agent && npm test)
.venv/bin/python -m unittest discover -s clover_api/tests
.venv/bin/python scripts/verify_bi_insight_engine.py
.venv/bin/python scripts/verify_pork_butt_backtest.py
.venv/bin/python scripts/secure_data_vault.py audit
bash scripts/test_staging_suite.sh
git status -sb   # Verify tests did not dirty clover_api/analytics/*.json or local_server.py
```
