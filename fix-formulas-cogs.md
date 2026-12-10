> **SSoT Override Notice (2026-12-10):** **Floor Investigation v3** (`yellow-rose-bbq-floor-investigation-guide-v3.docx`) and owner operational confirmations supersede any conflicting legacy yields, portions, or retail prices below (Brisket 30% trim / 40% post-trim, Pork Butt 5 lb→~3 lb, Turkey 4.5 lb→3.5 lb / 77.8%, Spareribs 5 lb slab / 10–12 bones, Dino Rib 1-bone ~1 lb, Rosebuds chopped brisket : 2 lb cream cheese, Sandwiches $14, Taco $5.50, Sides = **6 oz fill inside 8 oz deli cup**, 1.5 oz sauce cups **only if asked**). See `.loop/AUDIT_500_PLAN.md` §2 for the full reconciliation table.

No, the accounting for COGS is not 100% accurate.  While the spreadsheet provides a detailed theoretical model, an audit across the menu master, delivery records, daily trackers, and recipe batches reveals significant discrepancies between theoretical targets and actual operational execution. Assumptions Made Live POS Pricing vs. Model Pricing:    represents the actual prices charged at checkout, whereas   represents target financial modeling prices. Inventory Consumption:    reflects real physical inventory received, while   reflects calculated ideal consumption based on menu recipes. Food Cost Formula:  Food Cost Percentage is defined as $\text{Food Cost Pct} = \left(\frac{\text{Portion COGS}}{\text{Retail Price}}\right) \times 100$. Key Takeaways 1. Stale Pricing Models Mask Higher Actual Food Cost Percentages 52.6% of Menu Items (72 out of 137)  have a live POS selling price that differs from the model retail price used in the spreadsheet's formulas. Because the master sheet calculates   against the theoretical  Model Price  rather than the  Live POS Price , food costs are severely understated for key items: Brisket Sandwich (Chopped/Moist/Lean):  Model Price = $17.00, Live POS Price = $13.00, Base COGS = $5.91. The reported Food Cost Pct is  34.8% , but the actual Food Cost Pct at live POS pricing is  45.5%  (+10.7 percentage points higher). Crispy Quesa Taco (Brisket):  Model Price = $6.50, Live POS Price = $5.00, Base COGS = $2.04. Reported Food Cost Pct =  31.4% , actual live Food Cost Pct =  40.8%  (+9.4 percentage points higher). Two-Step Sandwich:  Model Price = $18.50, Live POS Price = $15.00, Base COGS = $5.74. Reported Food Cost Pct =  31.0% , actual live Food Cost Pct =  38.3%  (+7.3 percentage points higher). Texas Half-Pound Burger:  Model Price = $15.00, Live POS Price = $12.00, Base COGS = $3.56. Reported Food Cost Pct =  23.7% , actual live Food Cost Pct =  29.7%  (+6.0 percentage points higher). 25 Menu Items Have $0.00 Live POS Prices:  Standalone sides (e.g.,  Seasoned French Fries ,  Charro Beans ,  Tex-Mex Rice ,  Mac & Cheese ,  Potato Salad ,  Smoked Street Corn ) and combo buttons (e.g.,  BBQ Plate w/ 2 Sides ) are listed at $0.00 in live POS price fields, preventing dynamic revenue and COGS matching. 2. Significant Physical Shrinkage & Uncounted Pit Overhead Comparing theoretical recipe usage against physical US Foods deliveries reveals major inventory shrinkage, packaging over-use, and unrecorded operational overhead: Hardwood Charcoal Briquets:  POS theoretical usage = 2.37 cases vs. US Foods delivered = 49 cases ( +1,967.5% variance / +46.63 uncounted cases ). Pit fuel overhead is almost entirely unrecorded in standard POS recipe COGS models ($0.64 per plate overhead needed). 8 Oz Round Deli Containers:  POS theoretical = 10.73 cases vs. Delivered = 23 cases ( +114.4% variance / +12.27 cases ). 8–32 Oz Flat Deli Lids:  POS theoretical = 11.97 cases vs. Delivered = 25 cases ( +108.9% variance / +13.03 cases ). 3-Compartment Foam Clamshells (9x9.5"):  POS theoretical = 27.74 cases vs. Delivered = 55 cases ( +98.3% variance / +27.26 cases ). T-Shirt Carry-Out Bags:  POS theoretical = 4.60 cases vs. Delivered = 9 cases ( +95.7% variance / +4.40 cases ). 3. Data Structure Inconsistencies & Unmapped Tender Summaries Unmapped Macro Revenue Rows:  The daily tracker includes aggregate payment summaries mixed directly into daily records without line-item COGS mapping: Successful Transactions Summary Row:  Registers  $508,417.00  across 11,129 payments, but has  $0.00 COGS  attached. Failed Transactions Summary Row:  Registers  $3,945.20  across 59 failed payments with  $0.00 COGS . Handwritten & Variable Recipe Batch Yields:  Batch COGS recipes rely on variable handwritten yield estimates (e.g.,  ). Additionally, small kettle batches cost more per portion than commercial pit batches (e.g.,  Charro Beans Kettle Batch  = $0.32/portion vs.  Commercial Pit Batch  = $0.27/portion). Summary Recommendations Sync Live POS Prices with Master COGS Formulas:  Re-bind   calculations to live POS transaction prices ( ) to accurately reflect actual margins. Assign Side & Combo Pricing Buttons:  Update POS price tags for standalone sides and combo buttons currently logged at $0.00. Incorporate Pit Overhead & Packaging Waste:  Factor charcoal/pit fuel ($0.64/plate) and packaging waste buffers directly into theoretical COGS models.

You can fix these COGS accounting gaps in **four targeted steps** across your workbook—starting with replacing the hardcoded numbers in `03_Menu_137_Master_COGS` with dynamic formulas.

-----

### 1\. Replace Hardcoded Numbers & Fix Formatting in `03_Menu_137_Master_COGS`

Right now, the calculated columns in `03_Menu_137_Master_COGS` (`I2:I138` and `M2:Q138`) contain **static hardcoded values** tied to `Model_Retail_Price_USD` (Column `F`), and Columns `I` and `O` are mistakenly formatted as Currency (e.g., `$34.80`) instead of Percentages.

1.  **Use Live POS Price First in `I2` (`Base_Food_Cost_Pct`):**
    Enter this formula in `I2` and drag it down to `I138` so food cost percentage automatically uses `Clover_Live_POS_Price_USD` (`G2`) whenever it is greater than `$0.00`, and falls back to `Model_Retail_Price_USD` (`F2`) otherwise:
    ``` 
    =IFERROR(H2/IF(G2>0,G2,F2),0)
    
    ```
2.  **Make the Remaining Cost & Profit Columns Dynamic (Row 2 down to Row 138):**
      * **`M2` (`Total_ToGo_AddOn_USD`):** `=SUM(J2:L2)`
      * **`N2` (`Full_ToGo_COGS_USD`):** `=H2+M2`
      * **`O2` (`Full_ToGo_Food_Cost_Pct`):** `=IFERROR(N2/IF(G2>0,G2,F2),0)`
      * **`P2` (`Left_After_Full_Cost_USD`):** `=IF(G2>0,G2,F2)-N2`
      * **`Q2` (`Base_Gross_Profit_USD`):** `=IF(G2>0,G2,F2)-H2`
3.  **Fix Number Formatting:** Select `I2:I138` and `O2:O138` and change the format from **Currency** to **Percent (`0.0%`)** via **Format \> Number \> Percent**.

-----

### 2\. Sync the 25 `$0.00` Live POS Prices & Close Price Gaps

  * **Fill in `$0.00` POS Prices:** In `03_Menu_137_Master_COGS`, filter Column `G` (`Clover_Live_POS_Price_USD`) for `0` (such as standalone sides and combo buttons like *BBQ Plate w/ 2 Sides*). Either enter their actual Clover prices or pull the realized average selling price directly from `18_Clover_POS_131_Items` using `Clover_POS_Item_Name` (Column `C`).
  * **Reconcile Price Mismatches:** Review the 72 items where `Clover_Live_POS_Price_USD` is lower than `Model_Retail_Price_USD` (for example, *Brisket Sandwich* at `$13.00` live vs. `$17.00` model). Either update your Clover POS menu prices to match your target model or accept the lower margin in your forecasts.

-----

### 3\. Capture Pit Fuel Overhead & Packaging Shrinkage

  * **Add Pit Overhead to Plate COGS:** In `10_Plate_Combo_Scenarios`, pit overhead is already modeled (e.g., `$0.64` per plate), but it is missing from `03_Menu_137_Master_COGS`. Insert a `Pit_Overhead_USD` column before Column `N` for smoked meat items and include it in `Full_ToGo_COGS_USD` (`N2`) so charcoal and wood costs from `13_POS_vs_Delivered_Audit` are reflected in item margins.
  * **Buffer High-Variance Packaging:** Because items like 8 oz deli containers (`+114.4%`), flat lids (`+108.9%`), 3-compartment clamshells (`+98.3%`), and carry-out bags (`+95.7%`) are consumed at roughly double the theoretical recipe rate, either:
      * Apply a waste/extra-cup multiplier to `ToGo_Packaging_AddOn_USD` (Column `L`), or
      * Enforce portion/packaging rules at the expo station and reconcile weekly physical counts in `12_Walk_The_Shop_176_SKUs`.

-----

### 4\. Clean Up `21_Full_COGS_Daily_Tracker` & Lock Recipe Batches

  * **Separate Macro Tender Rows:** In `21_Full_COGS_Daily_Tracker`, move or exclude the aggregate **Successful Transactions** (`$508,417.00` with `$0.00` COGS) and **Failed Transactions** (`$3,945.20` with `$0.00` COGS) summary rows from the daily table so they do not skew period COGS totals or averages.
  * **Standardize Batch Yields:** In `05_Recipes_34_Batch_COGS`, standardize which batch method (e.g., Commercial Pit Batch vs. Kettle Batch) is the official baseline for each side and link `03_Menu_137_Master_COGS` directly to `Cost_Per_Portion_USD` (Column `I`) so ingredient price changes flow through automatically.

-----

If you'd like, tell me to **"Apply these formula fixes to `03_Menu_137_Master_COGS`"** and I can set up a plan to update the sheet for you.

