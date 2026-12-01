# SPEC.md — 56% Revenue Marker Investigation & Dr. Cox Pacing System

## 1. Functional Requirements (EARS Syntax)

### 1.1 Formula Isolation & Master Workbook / POS Audit
- **FR-1 (Master Workbook & DB Trace):** When inspecting `data/reports/YRBBQ_Gemini_Notebook_Master_Data.xlsx` (updated 27-tab workbook incorporating `yellow-rose-bbq-floor-investigation-guide-v3.docx` + House Sausage Batch addendum), `data/clover_sales_master.db`, and `data/*.csv`, `scripts/drill_down_56_pct.py` shall trace every `56%` (`0.555–0.565`) metric — starting with `01_Exec_6Mo_Financial_Kpis!H5` (`$339,820.89` 26.3-week US Foods procurement ÷ `$607,157.22` normalized 26.3-week sales = `55.97%` → **`56.0% of normalized sales`**) alongside POS daypart splits (Lunch vs. Dinner) and protein/packaging ratios — outputting exact numerators and denominators to `data/reports/56_pct_metric_breakdown.json` (`0600`).
- **FR-2 (POS Reconciliation):** When computing revenue totals from `data/clover_sales_master.db` (`orders`, `order_line_items`, `payments`), the system shall reconcile order totals and net sales against `payments` (`result = 'SUCCESS'`, accounting for tips/tax/refunds) within deterministic bounds and print exact reconciliation math.

### 1.2 Root-Cause Classification & Floor Investigation v3 Alignment
- **FR-3 (Metric Classification & Floor Reality):** When the `56.0%` procurement-to-normalized-sales ratio and POS daypart splits are isolated, the system shall decompose the root causes using verified **Floor Investigation v3** ground-truth specs:
  - **Procurement Window Mismatch & Ramp-Up:** 26.3-week US Foods spend (`May 15 – Nov 15, 2026`: `$339,820.89` = `$12,925.86/wk`, including pre-opening inventory build from May–Jul 20) vs. 16.71-week Clover POS window (`Jul 21 – Nov 15, 2026`: `$385,863.09` itemized = `$23,085.83/wk`).
  - **Floor Margin Leaks & Fixes (Audit v3):**
    - Scratch side cups filled to **8.0 oz level** instead of 6.0 oz (+33.3% side volume depletion).
    - **Rosebuds sold individually at $5.00** (`3.5 lb` warm chopped brisket + `2.0 lb` cream cheese + `2 whole bacon strips/pc` → `45–50 pcs` = `$1.76` base food cost, plus up to **4× 1.5 oz BBQ sauce cups** + clamshell/boat).
    - **Uncharged Double Brisket on $23 2-Meat Plate** (54.5% FC vs. 33.1% FC on standard `10–11 oz` 5+5 oz floor build) and **$0.50 Dipping Consommé** (110%+ FC loss).
    - **Owner-Approved Price Lifts:** Brisket/Pork/Turkey Sandwiches → **`$14.00`** (`6.5 oz` weighed brisket), Sliced Brisket → **`$30.00/lb`**, Turkey → **`$21.00/lb`**, Pulled Pork → **`$20.00/lb`**, Brisket Taco → **`$5.50`**, Burnt Ends → **Deactivated**.

### 1.3 Intraday Pace Tracking
- **FR-4 (Median Curve Comparison):** When running intraday telemetry, the system shall compare live day revenue curves against rolling 4-week same-weekday medians in 12-hour Eastern Time (`EST`), calculating the exact dollar gap needed to reach 100% pacing.
- **FR-5 (Closed Day Guard):** When evaluating a closed day (Monday only; Tuesday is open), the system shall output `$0 (Closed)` with zero prep and zero drop alarms.

### 1.4 Dr. Cox Voice & Jittered Briefing Invariant
- **FR-6 (Schedule & Jitter Preservation):** When scheduling Dr. Cox's briefings via the isolated `dr_cox` bridge (`openjarvis/openjarvis-repo/scripts/dr_cox_agent_comms_bridge.py` & `dr_cox_telegram.py`), the system shall preserve randomized time jitter (e.g., `±7–12 minutes`) and deliver two targeted daily recaps:
  1. **~2:00 PM EST Post-Lunch Slump Recap** (lunch share audit, afternoon pacing gap, counter upsell prescription).
  2. **~8:00 PM EST Close Recap** (full-day sales vs. Typical Weekday, meat/side portion discipline audit, next-day pit staging).
- **FR-7 (Persona & Zero-Jargon Grounding):** When generating operational briefings, Dr. Cox shall use medical/surgical metaphors, sarcastic tough love, and physical smokehouse units (packers, butts, slabs, links, 8-oz side cups, individual Rosebuds), strictly prohibiting banned jargon (`"Z-Score"`, `"Sigma"`, `"COGS"`, `"Velocity"`, `"DOW Base"`, `"MultiMeatForecaster"`) and 24-hour military time.
- **FR-8 (Zero Fabricated Numbers):** Every dollar figure, percentage, and unit count in a Dr. Cox message shall be 100% traceable to `data/reports/56_pct_metric_breakdown.json` or `data/clover_sales_master.db`.

### 1.5 Tactical Recovery Recommendations
- **FR-9 (Floor Actions):** When a pacing shortfall is detected at the ~2:00 PM check-in, the system shall prescribe concrete floor actions grounded in Floor Audit v3 margins:
  1. Attach **$5.00 Individual Rosebuds** (`+$3.24` base margin/bite; cap complimentary sauce cups at 1–2) or **$7.00 House Sausage Links** (`+$5.75` margin/link, from ~60 lb stuffed batches).
  2. Upgrade `$14.00` single sandwiches to **$23.00 2-Meat Plates** (`+$9.00` ticket lift; enforce `5 oz + 5 oz` floor portioning and ring Double Brisket upcharge).
  3. Push `$14.00` **Pulled Pork (`+$11.84` GP @ 60% floor yield)** and **Smoked Turkey (`+$11.71` GP @ 77.8% floor yield)** sandwiches/plates when brisket tightens.
