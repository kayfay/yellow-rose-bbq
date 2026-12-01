# PLAN.md — Implementation Milestones (200-Point Recommendations)

Previous plan archived at `archive/PLAN.md.20261201.56pct_audit.orig`.
Branch: `staging/recommendations-sandbox`. Preview: `http://127.0.0.1:8088`.

## Milestone 0 — Pre-Flight & Specs (DONE)
- [x] Workspace healthcheck, baseline backup (`backups/archive_pre_200_recs_20261201.tar.gz`, `0600`).
- [x] Alignment interview completed (D1–D7 locked).
- [x] Archived previous specs and wrote `SPEC.md`, `DESIGN.md`, `PLAN.md`.
- [ ] **Pause Gate:** User approves specs before `.loop/prd.json` is populated or app code is edited.

## Milestone 1 — Harness & Staging Setup
1. Append the 200 discrete tasks (`id: 103..302`, `passes: false`) to `.loop/prd.json`.
2. Update `scripts/nginx_staging.conf` (gzip, `max-age=600`, `Content-Security-Policy-Report-Only`) and verify `docker-compose.staging.yml` on `127.0.0.1:8088` once Docker is running.
3. Add deterministic verification scripts: `scripts/verify_asset_paths.py`, `scripts/bump_asset_versions.py`, and CSS/jargon/size budget checks.
- **Verify:** `python3 -m json.tool .loop/prd.json > /dev/null`; `scripts/verify_asset_paths.py` exits 0.

## Milestone 2 — Batch 1: Visual Brand, Mobile Touch & Performance (Cats 1, 4, 7 — Items 1–25, 76–100, 151–175)
1. Apply charcoal/amber/bone chrome tokens, self-hosted condensed display font, flat cards (`<= 4px` radius, no gradients/glow/emoji), inline SVG monogram favicon + icon set, and print stylesheet.
2. Enforce `< 768px` mobile layout: single-column cards, `>= 48px` targets, `>= 16px` body/button text, horizontal-snap subtab bar, sticky bottom quick bar with safe-area padding, stacked tables, zero overflow at `390x844` and `360x740`.
3. Performance & assets: relative path enforcement, WOFF2/Latin font subsetting, Plotly cartesian bundle audit, lazy chart rendering in hidden tabs, `Plotly.react` updates, dead CSS/JS pruning, `?v=` hash bumping, before/after screenshots in `progress.html`.
- **Verify:** `npm run check`; `npm test` (including overflow/target/console-cleanliness specs).

## Milestone 3 — Batch 2: Forecaster, Catering Prep & Menu Mix (Cats 2, 3, 5 — Items 26–75, 101–125)
1. Replace hand-typed `DOW_BASELINES` in `scripts/meat_forecast.py` with Clover-derived median baselines (`dow_baselines.json`), excluding closed/partial/pre-opening/spike days; remove `safety_buffer_pct` and unify `+1 extra` across all meats; update `.loop/patterns.md` (<= 40 lines).
2. Build `scripts/backtest_meat_forecast.py` (12-week walk-forward MAE, new vs. old), update `scripts/verify_pork_butt_backtest.py`, and replay the 7-butt day into `data/reports/pork_7_butt_replay.json` (`0600`).
3. Build `#subtab-view-catering` (`modules/forecaster/catering_calc.js`) with `KITCHEN_UNIT_SPECS` math, sides/cornbread, Monday block, print prep sheet, saved orders (`yrb_catering_orders_v1`), and `tests/e2e/catering_calc.spec.js`.
4. Build fault-isolated `clover_api/analytics/menu_mix.py` -> `menu_mix.json` + unit tests, rewrite ML-jargon insights in plain English, and wire platter/upsell/add-on cards (max 3 + "Show more").
- **Verify:** `.venv/bin/python -m unittest discover -s clover_api/tests`; `.venv/bin/python scripts/backtest_meat_forecast.py`; `.venv/bin/python scripts/verify_pork_butt_backtest.py`; `npm test -- tests/e2e/catering_calc.spec.js`.

## Milestone 4 — Batch 3: Payload Resilience, Offline & Accessibility (Cats 6, 8 — Items 126–150, 176–200)
1. Add service worker (app shell cache, network-first payloads), offline banner/badge, `validatePayload()`, per-renderer `try/catch`, `AbortController` 10 s timeout + 3× retry, `safeStorage` + `yrb_*_v1` keys, payload secret/URL/size checks, and DST boundary tests.
2. Add WCAG 2.1 AA compliance: 4.5:1/7:1 contrast, 3 px amber `:focus-visible`, `role=tablist/tab/tabpanel` + arrow keys, skip link, `<label for>`, chart `aria-label` + hidden data tables, `aria-live=polite`, `prefers-reduced-motion`, `<meta name="robots" content="noindex, nofollow">` + `robots.txt`, web app manifest + monogram icons, `tests/e2e/a11y.spec.js`, and rendered-DOM banned-jargon scan.
- **Verify:** `npm run check`; `node --check tz_utils.js`; full `unittest`; full `npm test` (including `a11y.spec.js` and broken-payload spec).

## Milestone 5 — Verification, Critic Gate & Human Walkthrough Pause
1. Run full verification suite (`npm run check`, `unittest`, `backtest_meat_forecast.py`, `verify_pork_butt_backtest.py`, `verify_asset_paths.py`, full Playwright `npm test`).
2. Run Adversarial Critic inspection on diffs and `progress.html` screenshots (`>= 9/10` required before flipping `passes: true`).
3. Update `.loop/prd.json` and `.loop/log.md` with exact pass/fail counts.
4. Start/verify local staging container on `http://127.0.0.1:8088` and pause for human interactive walkthrough.
