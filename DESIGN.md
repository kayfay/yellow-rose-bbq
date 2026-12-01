# DESIGN.md — Architecture, Wireframe & State Contracts (200-Point Recommendations)

Previous design archived at `archive/DESIGN.md.20261201.56pct_audit.orig`.
Branch: `staging/recommendations-sandbox`. Preview: `http://127.0.0.1:8088` (Docker Nginx), E2E: `127.0.0.1:8013`.

## 1. End-to-End Execution & Gating Flow

```
+-------------------------------------+
| Git Branch:                         |
| staging/recommendations-sandbox     |
| (Production firewall: no push to    |
|  origin/master or origin/gh-pages)  |
+------------------+------------------+
                   |
                   v
+-------------------------------------+
| 200-Item Backlog (.loop/prd.json)   |
| 8 Categories, discrete tasks        |
+------------------+------------------+
                   |
                   v
+-------------------------------------+
| Batched Implementation              |
|  B1: Visual, Mobile & Assets (1,4,7)|
|  B2: Forecaster, Catering & Mix     |
|      (2, 3, 5)                      |
|  B3: Resilience, Offline & A11y     |
|      (6, 8)                         |
+------------------+------------------+
                   |
                   v
+-------------------------------------+
| Local Staging Preview               |
| http://127.0.0.1:8088               |
| (docker-compose.staging.yml +       |
|  scripts/nginx_staging.conf)        |
+------------------+------------------+
                   |
                   v
+-------------------------------------+
| Deterministic Gates & Critic        |
| - npm run check / node --check      |
| - unittest + backtest_meat_forecast |
| - Playwright E2E (127.0.0.1:8013)   |
| - Adversarial Critic >= 9/10        |
+------------------+------------------+
                   |
                   v
+-------------------------------------+
| System Pause for Human Walkthrough  |
| http://127.0.0.1:8088               |
+-------------------------------------+
```

## 2. 2D Layout Wireframe (Single-Page Staff App)

### Desktop (`>= 768px`)
```
+------------------------------------------------------------------------+
| [YR] YELLOW ROSE BBQ  [Today's Prep] [Sausage Calc]       [Sync: 2m]   |
| ============================================================ (3px #E5A93C)
| [Predictive] [Catering Prep] [Shift] [Weather] [ARIMA] [Adv] [Reports] |
+------------------------------------------------------------------------+
| [ Date Picker: Tue Dec 1 ]   [ Refresh ]                               |
| +----------------------------------+ +-------------------------------+ |
| | Est. Meat Cost                   | | Full Menu Cost                | |
| | $X,XXX  (XX.X%)  [bullet+spark]  | | $X,XXX  (XX.X%) [bullet+spark]| |
| +----------------------------------+ +-------------------------------+ |
| +--------------------------------------------------------------------+ |
| | Pitmaster Daily Forecast (Based on last 8 Tuesdays)                | |
| |  Pork:    3 butts + 1 extra (4 total, 32 lb raw)   [1 case]        | |
| |  Brisket: 5 packers + 1 extra (6 total, 98 lb raw) [2 cases]       | |
| |  + Saved Catering Orders (separate line, if any)                   | |
| +--------------------------------------------------------------------+ |
| [ Hourly Pace Chart (Okabe-Ito, tooltips enabled) ]                    |
| [ Insight Buttons / Menu Mix & Upsell Cards (max 3 + Show more) ]      |
+------------------------------------------------------------------------+
```

### Mobile (`< 768px`, tested at `390x844` and `360x740`)
```
+-----------------------------------+
| [YR] YELLOW ROSE BBQ   [Sync: 2m] |
| ================================= |
| < [Pred] [Catering] [Shift] ... > |  <- horizontal scroll-snap, no page overflow
+-----------------------------------+
| [ Date Picker (native, 48px) ]    |
| +-------------------------------+ |
| | Est. Meat Cost (stacked)      | |
| +-------------------------------+ |
| | Full Menu Cost (stacked)      | |
| +-------------------------------+ |
| | Pitmaster Daily Forecast      | |
| |  4 butts (32 lb raw)          | |
| |  3 expected + 1 extra         | |
| +-------------------------------+ |
| | Peak | Low | Now (beside)     | |
| | [Static Chart, pan-y]         | |
| +-------------------------------+ |
+-----------------------------------+
| [Today's Prep] [Catering] [Report]|  <- sticky bottom bar (>=48px, safe-area)
+-----------------------------------+
```

## 3. Design Tokens & Breakpoints

- **Page Chrome Tokens (new in `:root`):**
  - `--yrb-charcoal: #1A1A1A` (header, card surfaces)
  - `--yrb-amber: #E5A93C` (3 px header rule, active tab underline, primary button, 3 px `:focus-visible` ring)
  - `--yrb-bone: #FDFBF7` (primary high-contrast text on charcoal, >= 7:1 for kitchen readouts)
  - Radius cap: `<= 4px` on buttons, tabs, cards. No decorative gradients or glow shadows.
- **Chart Tokens (unchanged — Okabe-Ito):**
  - Orange `#E69F00`, Sky `#56B4E9`, Green `#009E73`, Amber `#F0E442`, Blue `#0072B2`, Vermillion `#D55E00`, Purple `#CC79A7`.
- **Breakpoints:**
  - `< 768px`: single-column cards, `>= 16px` body/button text, `>= 48px` tap targets, static charts (`staticPlot: true`, `pointer-events: none`, `touch-action: pan-y`) with Peak/Low/Now badges beside the chart, sticky bottom quick bar.
  - `>= 768px`: 2-column cost cards, interactive chart tooltips (also keyboard-focusable), full tab strip.

## 4. Forecaster & Catering Math Contracts

- **Single Source of Truth:** `clover_api/analytics/unit_conversions.py` mirrored in JS `KITCHEN_UNIT_SPECS` (`modules/shared/core_utils.js`), enforced by `clover_api/tests/test_calculations.py`.
  - Brisket: `16.4 lb raw`, `0.35` yield -> `5.75 lb cooked/packer`, `5/case`.
  - Pork Butt: `8.0 lb raw`, `0.44` yield -> `3.52 lb cooked/butt`, `4/case`.
  - Pork Spare Ribs: `5.6 lb raw`, `0.60` yield -> `3.36 lb cooked/rack`, `6/case`.
  - Smoked Turkey: `4.29 lb raw`, `0.70` yield -> `3.0 lb cooked/breast`, `20 lb/case`.
  - Sausage: `3.0 links/lb`, `50 lb` meat block (`~60 lb` stuffed).
- **Daily Forecast (`scripts/meat_forecast.py` + `dow_baselines.json`):**
  - Typical cooked demand = median of last 8 qualifying same-weekday days from Clover history (excluding Monday/closed, partial days, pre-Jul 21 pre-opening, and flagged catering/event spikes). Fallback to stored table + `[WARN]` + `"Limited history"` if `< 4` days.
  - `expected = max(1, round(cooked_demand / cooked_per_unit))` (when `cooked_demand > 0`); `extra = 1`; `total = expected + extra`. Zero compound percentage buffers (`safety_buffer_pct` removed).
- **Catering Prep Calculator (`#subtab-view-catering`, `modules/forecaster/catering_calc.js`):**
  - Defaults: `0.5 lb` cooked meat/guest (editable `0.25–1.0`) split across selected meats (editable shares normalized to 100%) + `2 × 4 oz` sides/guest (editable).
  - Units = `Math.ceil(cooked_lbs / cooked_per_unit)` — **no** daily `+1 extra` added.
  - Saved orders persisted in `localStorage['yrb_catering_orders_v1']` (max 50, FIFO eviction) via `safeStorage`.

## 5. Local Staging Container (`docker-compose.staging.yml`)

- Already configured on `127.0.0.1:8088` (`STAGING_PORT:-8088`) with read-only repo mount and `scripts/nginx_staging.conf` blocking dotfiles, private dirs, and sensitive extensions.
- Additions in this roadmap: gzip for js/css/json, `Cache-Control: max-age=600` mirroring GitHub Pages, and `Content-Security-Policy-Report-Only`.
- Note: Docker daemon is currently stopped; start Docker before running `docker compose -f docker-compose.staging.yml up -d`.
