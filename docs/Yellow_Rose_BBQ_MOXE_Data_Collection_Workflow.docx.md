**Yellow Rose BBQ — MOXE Data Collection SOP**

*Standard Operating Procedure: Monthly Vendor Invoices & Pricing Archival*

| STANDARD OPERATING PROCEDURE: US Foods MOXE does not offer a direct public API for automated POS syncing. To keep food costs, meat batch formulas, and packaging matrices accurate, follow this monthly 5-minute procedure at the close of every billing cycle. |
| :---- |

**1\. Overview & Timing**

Primary Vendor: US Foods (Customer Account ID — see local `.env`).

Schedule: Run on the 1st of every month for the prior calendar month.

Required Outputs: Two distinct CSV reports (Purchase Detail and Detail Data).

Target Storage: yellow-rose-bbq/data/vendor\_invoices/ (Local Repository Vault).

**2\. Step-by-Step MOXE Export Instructions**

**Step 2.1: Log in to US Foods MOXE**

1\. Open your browser and navigate to https\://www\.usfoods.com/order.html.

2\. Log in using your primary store credentials.

3\. Verify the active account displayed is Yellow Rose BBQ (Account ID in local `.env`).

**Step 2.2: Export Report \#1 — "Purchase Detail" (Item Summaries)**

This report summarizes total dollars, cases, and catch weights purchased per item across the month.

1\. From the top navigation bar, click Reports \-\> Purchase Analysis.

2\. Set Report Type to "Purchase Detail (Summary by Item)".

3\. Under Date Range, select Custom Dates (e.g., 08-01-2026 to 08-31-2026).

4\. Ensure all Product Classes (Meat, Produce, Disposables, Grocery, Dairy) are checked.

5\. Click Export \-\> CSV (Do NOT choose PDF or Print view).

6\. Rename the downloaded file to: YRBBQ\_Purchase\_Detail\_YYYY-MM-DD.csv (using the end date of the month).

**Step 2.3: Export Report \#2 — "Detail Data" (Invoice Transactions)**

This report captures individual delivery dates, invoice numbers, catch weight tags, and price changes.

1\. In the same Reports section, click Order History / Detail Data.

2\. Set Date Range to the exact same calendar window as Report \#1.

3\. Select format: CSV.

4\. Export and rename to: YRBBQ\_Detail\_Data\_YYYY-MM-DD.csv.

**3\. File Placement & Security Invariant**

Because US Foods invoices contain proprietary wholesale contract pricing, strict repository security rules apply:

1\. Move the downloaded CSVs to: yellow-rose-bbq/data/vendor\_invoices/

2\. Set file permissions to 0600 (Restricted read/write for owner only):

   *chmod 0600 data/vendor\_invoices/YRBBQ\_\*.csv*

3\. Run the project verification script to ensure the new files are recognized:

   *.venv/bin/python scripts/verify\_cogs\_with\_clover.py*

4\. (Optional) Run the local encryption tool to create an offsite encrypted backup:

   *.venv/bin/python scripts/secure\_data\_vault.py encrypt*

**4\. Quality Checklist Before Handoff**

**\[X\]**  File is CSV format (opens in Excel/text editor, not HTML or corrupted PDF).

**\[X\]**  File size is greater than 10 KB (confirms actual transaction rows exist).

**\[X\]**  Date range covers full month without overlapping or skipping weeks.

**\[X\]**  Delivered cases match physical delivery slips received at the back door.