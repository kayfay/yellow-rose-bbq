# SPEC.md — 200-Point Staff Site Recommendations (Staging Sandbox)

Source brief: `SSD.md` (2026-12-01). Previous spec archived at `archive/SPEC.md.20261201.56pct_audit.orig`.
Branch: `staging/recommendations-sandbox`. Preview: `http://127.0.0.1:8088` (container), E2E `127.0.0.1:8013`.

## 0. Decisions from the alignment interview (override SSD.md where they differ)

| # | SSD.md asked for | Decision | Why |
|---|---|---|---|
| D1 | Customer catering funnel, PDF quotes, ordering drawer, public SEO + Restaurant JSON-LD | Staff versions: catering **prep** calculator with printable prep sheet, platter/upsell **insights**, accessibility. No public SEO/JSON-LD. | `sausage.allen.tools` is a staff tool behind Cloudflare Zero Trust; staff access unchanged. |
| D2 | Port 8080, charcoal/amber/bone palette everywhere, 640/1024/1280 breakpoints | Keep port **8088**, Okabe-Ito for **charts**, **768px** chart breakpoint. Charcoal/amber/bone for **page chrome only**. | Existing invariants in `AGENTS.md` / `.loop/patterns.md`. |
| D3 | Pork forecast must output 3–4 butts on weekdays | **No fixed range.** Typical demand comes from Clover sales history; verified by backtest vs. real sales. Replay the "7 butts" day and explain it. | 3–4 was a one-off comment from the owner, not a rule. Current baselines were hand-tuned to hit 3–4. |
| D4 | — | Keep **one extra unit** per meat, always shown separately ("3 expected + 1 extra"). No other buffers stacked on top. | Owner choice. |
| D5 | — | Catering defaults: **½ lb cooked meat/guest** split across chosen meats + **two 4 oz sides/guest**; every number editable. | Owner choice. |
| D6 | "Full COGS" card, Clover API helpers in client | UI says "Est. Meat Cost" / "Full Menu Cost". Browser never calls Clover; it reads precomputed payloads. | Banned jargon; API key must not reach the browser. |
| D7 | — | Public GitHub repo exposure of cost/revenue files is **accepted** by the owner; no remediation in this backlog. New UI still shows no per-item wholesale costs. | Owner choice. |

## 1. Requirements in EARS syntax (one block per category)

### Cat 1 — Visual Brand Identity, page chrome only (Items 1–25)
- **R1.1** The system shall define chrome tokens `--yrb-charcoal: #1A1A1A`, `--yrb-amber: #E5A93C`, `--yrb-bone: #FDFBF7` in `:root` and shall leave Okabe-Ito chart tokens unchanged.
- **R1.2** When any button, tab, or card renders, the system shall use corner radius ≤ 4px, no glow shadows, and no decorative gradients.
- **R1.3** The system shall render no emoji as decoration in UI copy, headings, or favicon.

### Cat 2 — Forecaster & Yield Engine (Items 26–50)
- **R2.1** When the pipeline runs, the system shall compute each weekday's typical cooked demand per meat from Clover sales history, excluding closed days, partial days, pre-opening dates, and flagged catering/event spikes.
- **R2.2** When fewer than 4 qualifying same-weekday days exist, the system shall fall back to the stored table, log `[WARN]`, and show "Limited history" on the card.
- **R2.3** When computing units for any meat, the system shall output `expected = round(cooked_demand / cooked_per_unit)` (min 1 when demand > 0) plus exactly 1 extra unit, and shall apply no other percentage buffer.
- **R2.4** When the backtest runs, the system shall report mean absolute error in whole units per meat per weekday over the last 12 open weeks and shall fail if the new pork error exceeds the old hand-typed baseline's error on the same days.
- **R2.5** When a meat card renders, the system shall show piece counts first with raw lbs in parentheses and the extra unit separately.

### Cat 3 — Catering Prep Calculator, staff tool (Items 51–75)
- **R3.1** When staff enter guests and pick meats, the system shall compute cooked lbs = guests × lb/guest × meat share and convert to whole units (brisket 5.75 lb/packer, pork 3.52 lb/butt, ribs 3.36 lb/rack, turkey 3.0 lb/breast, sausage 3 links/lb) using `KITCHEN_UNIT_SPECS` as the only source.
- **R3.2** When computing catering units, the system shall round up to whole units and shall not add the daily extra unit.
- **R3.3** When staff choose Print, the system shall produce a one-page black-on-white prep sheet with counts first and no prices or costs.
- **R3.4** When a pickup date is a Monday, the system shall block it with "Closed Monday".
- **R3.5** If any input is empty, zero, or out of range, the system shall show an inline message and shall never render `NaN`.

### Cat 4 — Mobile Viewport & Touch (Items 76–100)
- **R4.1** When the viewport is 390×844 or 360×740, every tab and subtab shall have `scrollWidth <= innerWidth`.
- **R4.2** The system shall size every interactive target ≥ 48×48 px with ≥ 8 px spacing, and body text ≥ 16 px below 768 px.
- **R4.3** While the viewport is < 768 px, every chart shall be static with Peak/Low/Now badges beside it.

### Cat 5 — Menu Mix, Platters & Upsell Insights (Items 101–125)
- **R5.1** When the pipeline runs, `clover_api/analytics/menu_mix.py` shall write `menu_mix.json` with add-on, drink, and platter-mix rates from POS line items, or an empty default plus `[WARN]` on missing input.
- **R5.2** When an insight card renders, the system shall state its basis ("Based on N tickets, Oct 1 – Nov 30") and use plain English with no ML jargon.

### Cat 6 — Payload Resilience & Offline (Items 126–150)
- **R6.1** If a payload section is missing or malformed, the system shall show "No data yet" for that section only and log `console.warn`, never `console.error`.
- **R6.2** While the device is offline, the system shall serve the last cached payload and show "Offline — showing data from h:mm AM/PM EST".
- **R6.3** The system shall never call Clover APIs or embed credentials in client code or payloads.

### Cat 7 — Performance & Asset Paths (Items 151–175)
- **R7.1** The system shall reference every CSS/JS/font/image asset by a relative path (no leading `/`, no absolute host).
- **R7.2** When any tab or subtab loads, the system shall produce zero 4xx/5xx network responses.
- **R7.3** When `app.js`, `style.css`, or a module changes, the `?v=` query in `index.html` shall change.

### Cat 8 — Accessibility (WCAG 2.1 AA) & Staff-Site Hygiene (Items 176–200)
- **R8.1** The system shall meet 4.5:1 contrast for text (3:1 for large text and UI boundaries).
- **R8.2** When an element receives keyboard focus, the system shall show a visible 3 px focus ring.
- **R8.3** The system shall mark itself `noindex, nofollow` and publish no public structured data.
- **R8.4** When the rendered DOM is scanned on every tab, the system shall contain zero banned jargon terms from `.loop/patterns.md`.

## 2. The 200-item backlog

Each item becomes one `.loop/prd.json` task with `passes: false` after approval. "Check" = acceptance criterion.

### Cat 1 — Visual Brand Identity (chrome only)
| # | Recommendation | Check |
|---|---|---|
| 1 | Add `--yrb-charcoal/amber/bone` tokens to `:root` | grep finds 3 tokens; Okabe-Ito tokens unchanged |
| 2 | Self-hosted condensed display face (OFL) for headings only; body stays Inter | `fonts.css` has new `@font-face`; h1–h3 computed family matches |
| 3 | Header bar charcoal with 3 px amber bottom rule | screenshot + computed style |
| 4 | Cards: charcoal surface, 1 px warm border, ≤ 2 KB inline SVG grain texture | computed background; no external image |
| 5 | Corner radius ≤ 4 px on buttons, tabs, cards (remove pill shapes) | CSS audit script: no `border-radius` > 4px except ≤ 12px badges |
| 6 | Remove decorative `linear-gradient`/`radial-gradient` | grep count = 0 outside data-viz rules |
| 7 | Remove emoji from UI copy and headings | DOM scan: zero emoji code points |
| 8 | Replace 🔥 favicon with inline SVG "YR" monogram | `<link rel=icon>` has no emoji |
| 9 | Section headings uppercase condensed, letter-spacing token | computed style |
| 10 | Spacing scale tokens 4/8/12/16/24/32 | tokens exist; new rules use them |
| 11 | Type scale tokens; no text below 14 px desktop / 16 px mobile body | E2E computed font-size |
| 12 | Tabs styled as stamped labels; active = amber 3 px underline | screenshot |
| 13 | Exactly 3 button variants: primary (amber on charcoal), secondary (outline), text | CSS audit |
| 14 | Remove neon/glow `box-shadow`; one flat shadow token max | grep |
| 15 | `font-variant-numeric: tabular-nums` on KPI numbers | computed style |
| 16 | Mono font only for numbers and IDs, not labels | CSS audit |
| 17 | Small inline SVG icon set (≤ 8 icons) replaces emoji icons | DOM scan |
| 18 | Empty states: one plain sentence, no illustration | screenshot |
| 19 | Subdued version badge | screenshot |
| 20 | Card header pattern: title + one-line takeaway | E2E: every `.card` has header + takeaway |
| 21 | Map hard-coded hex literals to tokens (≤ 20 literals left outside `:root`) | grep count |
| 22 | Primary kitchen readouts (counts) ≥ 7:1 contrast | contrast script |
| 23 | Print stylesheet: black on white, nav hidden | print-emulated screenshot |
| 24 | Loading placeholders flat, no shimmer; honors reduced motion | CSS audit |
| 25 | Before/after screenshots at 390 and 1280 in `progress.html` | file updated |

### Cat 2 — Forecaster & Yield Engine
| # | Recommendation | Check |
|---|---|---|
| 26 | Typical cooked pulled pork per weekday from Clover history (median of last 8 qualifying same-weekday days) | unit test with fixture |
| 27 | Same data-driven baselines for brisket, turkey, ribs, sausage, dino ribs, tacos, Rosebuds → `dow_baselines.json` | file written; schema test |
| 28 | Exclude flagged catering/event spike days from baselines | test: spike day excluded |
| 29 | Exclude closed, partial, and pre-opening (before Jul 21) days | test |
| 30 | < 4 qualifying days → fallback table + `[WARN]` + "Limited history" | test + E2E text |
| 31 | One rounding rule: `round(demand/unit)` (min 1) + 1 extra, all meats | test per meat |
| 32 | Turkey: remove `(1 + buf)` 10% multiplier; use expected + 1 extra breast | test |
| 33 | Remove `safety_buffer_pct`; update stale `F_t * 1.10` line in `patterns.md` | grep; patterns ≤ 40 lines |
| 34 | Revenue multiplier uses weekday median revenue, not hard-coded 2800/3500 | test |
| 35 | `scripts/backtest_meat_forecast.py`: walk-forward 12 weeks, MAE in units per meat/weekday, old vs new | printed table; pork new ≤ old |
| 36 | Replace 3–4 assertion in `verify_pork_butt_backtest.py` with real-sales backtest; keep yield-constant asserts | script exits 0 |
| 37 | Replay the 7-butt day; write cause to `data/reports/pork_7_butt_replay.json` (0600) and log | file + log entry |
| 38 | Card copy: "3 butts + 1 extra (4 total)" | E2E text |
| 39 | Basis line: "Based on last 8 Tuesdays" | E2E text |
| 40 | Raw lbs in parentheses after counts: "4 butts (32 lb raw)" | E2E text |
| 41 | Cases to order round up to whole cases with leftover shown | test |
| 42 | "Est. Meat Cost" and "Full Menu Cost" cards side by side ≥ 768, stacked < 768 | E2E layout |
| 43 | Sausage weight slider: text updates on `input`, recompute on `change`/`pointerup` | E2E |
| 44 | Parity test JS `KITCHEN_UNIT_SPECS` ↔ `unit_conversions.py` incl. ribs 3.36, turkey 3.0 | unittest |
| 45 | One-line plain-English "why" under each forecast | E2E text; jargon scan |
| 46 | Saved catering orders add as a separate line on that day's prep | E2E |
| 47 | No caps/warnings on weekend or weekday counts | test asserts none |
| 48 | Monday closed invariant kept (`$0 (Closed)`, zero prep, no alarms) | existing tests |
| 49 | `schema_version` on forecast payload + validation | test |
| 50 | Kitchen directive strings pass banned-jargon test | test |

### Cat 3 — Catering Prep Calculator (staff)
| # | Recommendation | Check |
|---|---|---|
| 51 | New subtab "Catering Prep" `#subtab-view-catering` (in-place switch) | E2E |
| 52 | Guest count input 10–1000, step 5, `inputmode=numeric`, 48 px | E2E |
| 53 | Meat picker: Brisket, Pulled Pork, Ribs, Turkey, Sausage | E2E |
| 54 | Default ½ lb cooked meat/guest, editable 0.25–1.0 | E2E |
| 55 | Even split; per-meat shares editable and normalized to 100% | E2E math |
| 56 | Unit conversion via `KITCHEN_UNIT_SPECS` only | code review + test |
| 57 | Round up to whole units; no extra unit added | E2E math |
| 58 | Raw lbs to pull and cases to order per meat | E2E |
| 59 | Sides: default 2 × 4 oz per guest, editable; servings + lbs per side | E2E |
| 60 | Side list from menu payload, static fallback | test |
| 61 | Optional cornbread count = guests (toggle) | E2E |
| 62 | Pickup date + 12-hour EST time slots (30 min) within open hours | E2E |
| 63 | Pickup < 24 h → "Short notice — check walk-in stock" | E2E |
| 64 | Print prep sheet via `window.print()` + print CSS, one page | print emulation |
| 65 | Button label "Print / Save PDF" (browser dialog; no PDF library) | E2E |
| 66 | "Add to that day's prep" stores order | E2E |
| 67 | Saved orders list (`yrb_catering_orders_v1`), edit/delete, max 50 | E2E |
| 68 | Out-of-range guests → inline message; no NaN | E2E |
| 69 | No meat picked → "Pick at least one meat" | E2E |
| 70 | Summary line "120 guests × ½ lb = 60 lb cooked meat" | E2E |
| 71 | Monday pickup blocked "Closed Monday" | E2E |
| 72 | No prices or wholesale costs on prep sheet | DOM scan |
| 73 | `tests/e2e/catering_calc.spec.js` with 3 worked scenarios | passes |
| 74 | Single column < 768; sticky results summary | E2E |
| 75 | Labels associated; fully keyboard-operable | a11y spec |

### Cat 4 — Mobile Viewport & Touch
| # | Recommendation | Check |
|---|---|---|
| 76 | Zero horizontal overflow at 390×844 on every tab/subtab | E2E loop |
| 77 | Same at 360×740 | E2E loop |
| 78 | All interactive targets ≥ 48×48 | E2E bounding-box audit |
| 79 | Button text 13 px → ≥ 16 px below 768 | E2E |
| 80 | `p, li, td` ≥ 16 px below 768 | E2E |
| 81 | Cards single column below 768 | E2E |
| 82 | Sticky bottom quick bar on mobile: Today's Prep / Catering / Reports | E2E |
| 83 | Subtab bar scrolls horizontally inside itself with snap + edge fade | E2E: page has no overflow |
| 84 | `env(safe-area-inset-bottom)` padding for sticky bar | CSS |
| 85 | Tables become stacked rows with `data-label` below 768 | E2E |
| 86 | Numeric inputs use `inputmode`; ≥ 16 px to prevent iOS zoom | E2E |
| 87 | No hover-only affordances | audit |
| 88 | Every chart static with Peak/Low/Now badges below 768 | E2E per chart |
| 89 | `touch-action: pan-y` on every chart and slider | E2E |
| 90 | Landscape phone layout check | `landscape.spec.js` |
| 91 | Reserve chart heights (min-height) so layout doesn't shift | CLS < 0.1 measured |
| 92 | Long roll-ups collapsed by default on mobile; state remembered | E2E |
| 93 | Native `type=date` pickers | E2E |
| 94 | Tab/subtab in URL hash; refresh/back returns to same view | E2E |
| 95 | No fixed widths > 360 px in CSS | CSS audit script |
| 96 | `img, svg { max-width: 100% }` | CSS |
| 97 | `:active` tap feedback | CSS |
| 98 | Orientation change → ≤ 1 chart re-render (debounced) | E2E counter |
| 99 | Compact money on mobile (`$12.4k`) | E2E |
| 100 | Mobile screenshots per subtab in `progress.html` | file updated |

### Cat 5 — Menu Mix, Platters & Upsell Insights
| # | Recommendation | Check |
|---|---|---|
| 101 | Add-on rate: % of tickets with Rosebuds, sausage link, or cornbread | unittest |
| 102 | Add-on rate by weekday sparkline | E2E |
| 103 | Top 5 items bought together (pair counts) | unittest |
| 104 | Platter mix: share of 1-, 2-, 3-meat plates sold | unittest |
| 105 | Platter portion reference card (oz per meat per platter) from menu map | E2E |
| 106 | Drink attach rate on food tickets | unittest |
| 107 | Top drink per entrée from co-purchase data | unittest |
| 108 | Rosebuds forecast in batches (45–50 pcs per 3.5 lb brisket + 2 lb cheese) | test |
| 109 | Sausage forecast linked to batch size (50 lb block ≈ 60 lb stuffed) | test |
| 110 | Upsell gap in $ (attach gap vs. best weekday × actual prices) | unittest |
| 111 | Item tiers "High / Medium / Low left after meat cost" (no cost breakdown shown) | DOM scan |
| 112 | Unmapped POS items list in Shop Reports | E2E |
| 113 | Slow sellers: bottom 5 by weekly units over 8 weeks | unittest |
| 114 | Ticket size distribution | E2E |
| 115 | Lunch vs. dinner mix per item | unittest |
| 116 | One-line counter suggestion per weekday from attach gaps | E2E jargon scan |
| 117 | Likely sell-outs: items whose last sale is well before close on busy days | unittest |
| 118 | Sides popularity ranking feeds catering side defaults order | test |
| 119 | Every insight shows "Based on N tickets, dates" | E2E |
| 120 | Fault-isolated `clover_api/analytics/menu_mix.py` → `menu_mix.json` | runs with/without input |
| 121 | Unit tests for `menu_mix.py` with fixture | unittest |
| 122 | Insufficient-data state | E2E |
| 123 | Rewrite ML-jargon insight copy ("Machine learning clustering… 'Super Star'") in plain English | DOM jargon scan |
| 124 | Same headline never repeated across subtabs | E2E |
| 125 | Max 3 insights per section + "Show more" | E2E |

### Cat 6 — Payload Resilience & Offline
| # | Recommendation | Check |
|---|---|---|
| 126 | Service worker: cache app shell; network-first for payloads | E2E offline mode |
| 127 | Offline banner with last-data time in EST | E2E |
| 128 | Sync badge gains "offline" state | E2E |
| 129 | `validatePayload()` checks required keys per section | Playwright broken-payload fixture |
| 130 | Each renderer isolated in try/catch with `console.warn` | broken fixture: page still renders |
| 131 | Refresh uses `AbortController` 10 s timeout | E2E |
| 132 | Refresh retries 3× with backoff | E2E |
| 133 | `safeStorage` wrapper (private mode / quota errors) | E2E with storage disabled |
| 134 | Namespaced, versioned keys `yrb_*_v1` + migration | test |
| 135 | Storage cap: evict oldest catering orders | test |
| 136 | Persist last date + subtab | E2E |
| 137 | > 24 h old data → "Data is a day old" | E2E |
| 138 | Audit every analytics script writes an empty default on missing input | unittest per script |
| 139 | `build_payloads.py` per-stage try/except + `[WARN]` summary count | run with a stage broken |
| 140 | `payloads.js` carries `generated_at` + `schema_version` | test |
| 141 | Payload size budget warning > 1.5 MB; prune keys unused by JS | build output |
| 142 | Lazy-load Shop Reports payload on first open | E2E network log |
| 143 | Dates outside data range → "No data for this date" | E2E |
| 144 | DST boundary tests (Nov 1 2026, Mar 8 2026) through `tz_utils` | test |
| 145 | Replace `innerHTML` with payload strings → `textContent`/`escapeHTML` | grep audit |
| 146 | CSP in report-only mode on staging nginx | header present |
| 147 | Build fails if payloads contain secret-like patterns | test |
| 148 | Test: no `clover.com` URL in client JS | test |
| 149 | Last 20 warnings visible in `?debug=1` drawer | E2E |
| 150 | Broken-payload Playwright spec | passes |

### Cat 7 — Performance & Asset Paths
| # | Recommendation | Check |
|---|---|---|
| 151 | `scripts/verify_asset_paths.py`: all paths relative | exits 0 |
| 152 | Zero 4xx/5xx responses across all tabs | E2E network listener |
| 153 | Swap 4.5 MB Plotly for the cartesian partial bundle if all traces are cartesian | trace audit + E2E |
| 154 | Inter/JetBrains TTF → WOFF2 | file sizes printed |
| 155 | Subset fonts to Latin | sizes printed |
| 156 | Preload primary heading/body font | `<link rel=preload>` |
| 157 | `defer` on all non-critical scripts | grep |
| 158 | Render hidden-subtab charts on first open | E2E counter |
| 159 | Docs screenshots → WebP | sizes printed |
| 160 | `loading=lazy decoding=async` on all `<img>` | grep |
| 161 | `scripts/bump_asset_versions.py` sets `?v=` from content hash | run; diff |
| 162 | Remove dead CSS (selectors absent from HTML/JS), verified by screenshots | line count printed |
| 163 | Remove dead JS functions | `npm run check` + E2E |
| 164 | Prune unused payload keys (with 141) | size printed |
| 165 | gzip on staging nginx for js/css/json | header present |
| 166 | Staging desktop LCP < 2.5 s | Playwright perf entry |
| 167 | Throttle scroll/resize listeners | code review |
| 168 | Batch DOM reads/writes in stat-card hydration | code review |
| 169 | `Plotly.react` instead of `newPlot` on updates | grep |
| 170 | Purge charts in hidden tabs on mobile | E2E memory counter |
| 171 | `requestIdleCallback` for glossary/insights | code review |
| 172 | Font fallback `size-adjust` to cut swap shift | CLS measured |
| 173 | JS/CSS size budget check script | exits 0 |
| 174 | Perf numbers at 390 and 1280 recorded in `progress.html` | file updated |
| 175 | Staging nginx cache headers mirror GitHub Pages (`max-age=600`) | header present |

### Cat 8 — Accessibility & Staff-Site Hygiene
| # | Recommendation | Check |
|---|---|---|
| 176 | Contrast ≥ 4.5:1 text / 3:1 large + UI | contrast script or axe |
| 177 | 3 px amber `:focus-visible` ring on all interactive elements | a11y spec |
| 178 | Tabs: `role=tablist/tab/tabpanel`, `aria-selected`, arrow keys | a11y spec |
| 179 | Skip link "Skip to today's prep" | a11y spec |
| 180 | Every input has `<label for>` | a11y spec |
| 181 | Charts: `aria-label` summary + visually hidden data table | a11y spec |
| 182 | `aria-live=polite` for refresh/sync results | a11y spec |
| 183 | Status never color-only (text label too) | DOM audit |
| 184 | `prefers-reduced-motion` disables animation | CSS |
| 185 | One `h1`, no skipped heading levels | a11y spec |
| 186 | Landmarks header/nav/main/footer | a11y spec |
| 187 | Clickable `div`s → `<button>` | grep + a11y spec |
| 188 | Roll-up headers `aria-expanded` + `aria-controls` | a11y spec |
| 189 | Debug drawer non-modal; focus returns to opener | a11y spec |
| 190 | `Intl.NumberFormat('en-US')` everywhere | grep |
| 191 | 200% zoom without clipped text | E2E |
| 192 | ≥ 8 px gap between adjacent targets | E2E |
| 193 | Field errors linked via `aria-describedby` | a11y spec |
| 194 | Desktop tooltips also open on keyboard focus | a11y spec |
| 195 | `<meta name="robots" content="noindex, nofollow">` + `robots.txt` disallow | grep |
| 196 | `document.title` updates per tab ("Catering Prep — Yellow Rose BBQ") | E2E |
| 197 | Web app manifest + charcoal `theme-color` for Add to Home Screen | manifest valid |
| 198 | Home-screen icons generated locally from the SVG monogram | files exist |
| 199 | `tests/e2e/a11y.spec.js`: keyboard walk of all tabs, focus visible, labels | passes |
| 200 | Rendered-DOM banned-jargon scan across all tabs | zero hits |

## 3. Out of scope
Public SEO/JSON-LD, customer ordering, payments, repo visibility changes, CI workflow edits, Worker deploys, pushes to `master`/`gh-pages`.
