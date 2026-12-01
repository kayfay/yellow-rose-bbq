# DESIGN.md — Architecture, Mathematical Proofs & Contracts

## 1. 2D Flow & Gating Blueprint

```
+-------------------------------------------------------+
|  1. Master Workbook & POS Ingestion (0600 Vault)      |
|  - YRBBQ_Gemini_Notebook_Master_Data.xlsx (27 Tabs)   |
|  - yellow-rose-bbq-floor-investigation-guide-v3.docx  |
|  - data/clover_sales_master.db (9,737 orders)         |
+---------------------------+---------------------------+
                            |
                            v
+-------------------------------------------------------+
|  2. Deterministic Formula & Cell Trace (PAL)          |
|  - scripts/drill_down_56_pct.py                       |
|  - Primary Hit: 01_Exec_6Mo_Financial_Kpis!H5         |
|    $339,820.89 US Foods / $607,157.22 Norm Rev = 56%  |
|  - Secondary Checks: Lunch/Dinner Split & Daily Cost% |
+---------------------------+---------------------------+
                            |
                            v
+-------------------------------------------------------+
|  3. Root-Cause & Floor v3 Margin Synthesis            |
|  - Pre-opening stock-up vs. steady-state food cost    |
|  - 8 oz level side cups (+33% vol), $0.50 Consomme,   |
|    uncharged Double Brisket, $14/$30/$21/$20 reprices |
+---------------------------+---------------------------+
                            |
                            v
+-------------------------------------------------------+
|  4. Dr. Cox Jittered Recap Synthesizer (Isolated)     |
|  - Preserves randomized jitter (±8–12 min)            |
|  - ~2:00 PM EST Slump Recap & ~8:00 PM EST Close      |
|  - Strictly isolated to agents/dr_cox/memory/         |
+---------------------------+---------------------------+
                            |
                            v
+-------------------------------------------------------+
|  5. Floor & Counter Recovery Interventions            |
|  - Individual $5 Rosebuds (+$3.24 GP, cap sauce cups) |
|  - $7 Sausage Links (+$5.75 GP, ~60 lb batch)         |
|  - $14 -> $23 2-Meat Plate upgrades (5+5 oz scale)    |
+-------------------------------------------------------+
```

## 2. Mathematical Proofs

### 2.1 Primary Isolated 56.0% Marker (`01_Exec_6Mo_Financial_Kpis!H5`)
$$\text{Weekly Itemized POS Pace} = \frac{\$385,863.09}{16.714\text{ wks}} = \$23,085.83/\text{wk}$$
$$\text{Normalized 26.3-Week Sales} = \$23,085.83 \times 26.30\text{ wks} = \$607,157.22$$
$$\text{US Foods Procurement Ratio} = \frac{\$339,820.89}{\$607,157.22} = 0.55969 \approx \mathbf{56.0\%}$$

### 2.2 Intraday Pacing Gap (~2:00 PM EST Check-In)
$$\text{Pacing Gap} = \max\!\Big(0,\; \text{Typical Weekday Sales} - \big(\text{Sales Through Now} + \text{Expected Remaining Pace}\big)\Big)$$

### 2.3 Floor v3 Weighted Add-On Margin & Ticket Recovery Target
Using Floor Investigation v3 verified unit margins:
- Individual Rosebud (`$5.00` ring − `$1.76` base food cost) = **`+$3.24`** gross profit
- Single Smoked Sausage Link (`$7.00` ring − `$1.25` base food cost) = **`+$5.75`** gross profit
- Sandwich (`$14.00`) → 2-Meat Plate (`$23.00`, `10–11 oz` floor build = `$7.62` food cost) incremental profit = **`+$6.89`**

Blended counter upsell margin $\bar{M}_{\text{upsell}} \approx \$5.30$:
$$\text{Upsell Attachments Needed} = \left\lceil \frac{\text{Pacing Gap}}{\$5.30} \right\rceil$$

## 3. Dr. Cox Alert Payload JSON Schema

```json
{
  "alert_time_est": "2:07 PM EST",
  "checkpoint": "2pm_slump_recap",
  "jitter_seconds": 420,
  "metric_name": "us_foods_procurement_to_normalized_sales_pct",
  "metric_value": 0.56,
  "lunch_share_pct": 0.542,
  "current_sales_usd": 1840.50,
  "target_day_sales_usd": 3327.57,
  "gap_dollars": 412.00,
  "cover_upsell_target": 78,
  "cox_message": "Listen up, newbie...",
  "immediate_action": "Push 30 individual $5 Rosebuds (cap sauce cups at 2!) and 25 $7 sausage links, keep briskets at 6.5 oz on the scale, and upgrade single sandwiches to $23 2-Meat Plates."
}
```
