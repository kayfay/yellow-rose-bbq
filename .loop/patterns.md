# Yellow Rose BBQ — Floor v3 & Architecture Invariants (<= 40 Lines)

## 1. Floor Investigation v3 SSoT (Overrides `fix-formulas-cogs.md` & Legacy Constants)
- **Whole Packer Brisket**: 30% trim loss, 40% post-trim yield (`6–7 lb` cooked; `~8 lb/packer` avg; trimmings -> sausage); Clover `$30.00/lb`.
- **Pork Boston Butt**: `5 lb` raw -> `~3 lb` usable (`~30%` loss / `~60%` yield); Clover `$20.00/lb`.
- **Turkey Breast Roast**: `4.5 lb` raw -> `3.5 lb` cooked (`77.8%` net yield); Clover `$21.00/lb`.
- **Pork Spareribs**: `10–12` clean bones per `5 lb` slab.
- **Beef Dino Rib**: `1` large bone chuck plate (`~1 lb` total plate wt); no short ribs sold.
- **House Sausage Batch**: `~60 lb` total batch weight (w/ spices, milk, water), `1–3` casing blowouts (`3.0 links/lb`, `85%` smoke yield).
- **Rosebuds**: `3.5–4.0 lb` chopped brisket : `2.0 lb` cream cheese blocks only (never 10 lb blocks); `~7 oz/pc` individual sale; `2` whole bacon strips/pc; `45–50` busy / `20–30` slow; 1.5 oz sauce cups only if asked (not auto-included).
- **Sandwiches, Plates & Sides**: Brisket sw `6.5 oz` (`$14`); Pulled Pork sw `7.5–8.0 oz` actual vs `7.0 oz` target (`$14`); Turkey sw `6.5–7.0 oz` / 2–3 slices (`$14`); Two-Step `6 oz` brisket + `2 oz` sausage; 1-Meat plate `7.2 oz` actual vs `6.0 oz` target; 2-Meat plate `5.0 + 5.0 oz`; sides = `6 oz` fill inside `8 oz` deli cup (prevents spills/lid fit); Brisket taco `$5.50`.
- **Prep Margin & Closed Day**: `expected + 1 extra` unit per meat (no `1.10x` buffer stacking). Monday = `$0 (Closed)`.

## 2. Plain-English Smokehouse Copy & Zero-Jargon Mandate
- **Banned UI Terms**: `"MultiMeatForecaster"`, `"variance"`, `"safety buffer"`, `"model evaluation"`, `"DOW Base"`, `"Z-Score"`, `"Sigma"`, `"COGS"`, `"Velocity"`, `"Elasticity"`, `"Stadium Lift"`, raw `.csv` filenames.
- **Approved Terms**: `"Pitmaster Daily Forecast"`, `"Difference from Target"`, `"Cook Accuracy Audit"`, `"Typical [Day]"`, `"Est. Meat Cost"`, `"Left After Meat Cost"`, `"Sales vs. Typical Day"`.
- **Time Standard**: `America/New_York` (`h:00 AM/PM EST/EDT`); never naive UTC bucketing or 24-hour military time.

## 3. Executive Viz, Mobile Touch & Okabe-Ito Palette
- **Okabe-Ito**: Orange `#E69F00`, Sky `#56B4E9`, Green `#009E73`, Amber `#F0E442`, Blue `#0072B2`, Vermillion `#D55E00`, Purple `#CC79A7`.
- **Viewport Invariant**: Desktop (`>= 768px`) = tooltips; Mobile (`< 768px`) = static (`staticPlot: true`, `pointer-events: none`, `touch-action: pan-y`) w/ Peak/Low/Now badges beside (not inside) Plotly, `>= 48px` taps, `>= 16px` body text.
- **Sliders**: `#time-travel-slider`, `#weight-slider` use `touch-action: pan-y` and commit on `pointerup`/`change`.

## 4. Zero-Trust Security, Pipeline & PAL Verification
- **Public Repo Secrecy (P0)**: Public GitHub Pages (`sausage.allen.tools`). Never track or bundle raw US Foods prices, customer IDs, `STAFF_ROSTER.md`, `archive/*.orig` COGS CSVs, `plate_cost_explorer.json`, or `.env` secrets.
- **Permissions & DBs**: `.env`, `*.db`, `data/vendor_invoices/*`, `backups/*.enc` = `0600`; files `0644`; dirs/scripts `0755`. All read-only analytics use SQLite `?mode=ro` (`uri=True`) and parameterized SQL (`?`).
- **Sync & Projection**: `Projected = POS_to_Date + remainingHoursWeight * historicalDayAvg` anchored to `min(now, lastSyncedAt)`; `predicted_revenue` never copies `actual_revenue`. Sync badge: `<30m` fresh, `30-120m` warning, `>120m` stale.
- **Verification**: `npm run check`, `npm test` (port `8013`), `.venv/bin/python -m unittest discover -s clover_api/tests`, PAL math scripts.
