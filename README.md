# InsightBoard — Universal CSV Analytics

> **ARCHIVED 14 Dec 2026 as a learning fixture — not maintained, not a
> flagship project.** Superseded by IntegrityIQ (CSV intake, KPIs,
> dashboards, data quality) and Messy Intelligence (messy text).
> Decision, harvest gate, limitations and CV wording: **ARCHIVE.md**.
> Everything below is the pre-archive record, kept as-is except factual
> corrections.

Upload **any** CSV and get, automatically:

| Layer | What it does | Tech (employer language) |
|---|---|---|
| Profile | Detects numeric / date / category / text columns, missing %, duplicates | Python + pandas |
| Data quality | 0–100 score = completeness − duplicate share (only those two checks — see KPI_DICTIONARY.md) | — |
| Dashboard | KPI cards, monthly trend, top-category bar, scatter, histogram + Power BI-style slicers in the sidebar | Plotly (web Power BI) |
| Custom visual | Pick X, Y and chart type — bar/line/pie aggregate (sum Y by X), scatter/box show raw rows | Plotly Express |
| SQL | Run real SQL on the filtered table (`data`) | DuckDB |
| Story | Rule-based sentences: leader + share %, monthly change %, strongest correlation, quality caution — downloadable as .md | pandas + numpy |

KPI cards, charts, SQL and story all describe the same **filtered view**;
the quality score describes the loaded file and is labelled so. Category
labels are standardised (case/spacing variants merged) before grouping.
Full definitions, formulas and caveats: **KPI_DICTIONARY.md**.

## Run locally
```bash
pip install -r requirements.txt
streamlit run app.py
```
Then try `sample_sales.csv`, then your own CSVs — anything tabular, one
flat file at a time.

## Business problem — stated honestly

InsightBoard does **not** have a distinct business problem of its own. It
is a generic "first look at an unfamiliar CSV" utility: profile the file,
see where the chosen measure concentrates, check whether it is clean
enough to model, and decide what to query next. Target user: an analyst
handed an ad-hoc CSV (in practice, its author learning the
pandas/DuckDB/Plotly/Streamlit stack). Decisions it supports are
*analytical* next steps — which columns are measures vs dimensions,
whether to trust the file, where to drill in — not operational decisions:
the sample has no cost, customer, order or inventory fields, so nothing
here can justify a pricing, stocking or marketing action on its own.

That honesty matters because of the portfolio around it (see
"Keep / merge / drop" below): IntegrityIQ already does data-quality
scoring, auto-KPI detection, dashboards and retail BI properly; TowerIQ
covers Power BI star-schema design + DAX specification on 12,000
synthetic tower-months (500 towers x 24 months; .pbix not yet built); MarketIQ
works on real BTRC/GP/Robi/Banglalink telecom data. A generic CSV
dashboard beside those three must justify itself, and mostly it can't.

## Sample data model (`sample_sales.csv`)

20 rows × 7 columns, 2026-01-03 to 2026-10-05.

| Column | Type | Notes |
|---|---|---|
| `date` | date | 20 distinct dates over 275 days; median gap 11 days, max 38. Months Jul–Oct have 1 row each. |
| `region` | category (4) | Dhaka 11 rows, Cumilla 4, Chattogram 3, Sylhet 2. |
| `category` | category (3) | Electronics 10, Clothing 5, Groceries 5. |
| `product` | category (7) | Headphones, Jacket, Laptop, Oil 2L, Rice 5kg, Smartphone, T-Shirt. |
| `revenue` | numeric | 420–3,910; **currency unspecified**; no cost/discount/tax fields. |
| `units` | numeric | 6–90 per row. |
| `customer_rating` | numeric | 4.0–4.9; scale maximum unstated (assumed 5); no rating count per row. |

**Grain:** undocumented in the file. One row is *not* a single transaction
(31 headphones, 90 rice packs in one row) and not a daily total (regions
and products vary row to row). It reads as a synthetic aggregated sales
line. Implied price (`revenue/units`) is near-constant within product
(T-Shirt exactly 12.00, Rice 5kg ≈ 8.01, Oil 2L ≈ 8.01) except Laptop
(488.75–570.00, ~17% spread) — consistent with generated data, and the
one cross-field inconsistency worth flagging.

**Quality check (verified):** 0 missing cells, 0 exact duplicates, no
negative/zero values, category labels already standardised (no
case/spacing variants to merge), dates sorted. Coverage is thin and
uneven: no Groceries rows for Sylhet, no Clothing for Chattogram;
ratings are suspiciously narrow and high (nothing below 4.0). Quality
score 100/100 therefore means "complete and duplicate-free", not
"realistic" — exactly the limit KPI_DICTIONARY.md states.

## Verified insights from the sample (illustrative only — 20 rows)

Recomputed independently in plain pandas after standardisation (which
changed nothing on this file — no label variants). Totals: revenue
**33,550** (currency unspecified), units **743**, mean revenue/row
1,677.50, median 1,180. **Every action below is a hypothesis to test on
real data, not a decision this sample can carry.**

1. **Concentration by region.** Dhaka 19,540 (**58.2%**), Cumilla 5,540
   (16.5%), Chattogram 4,370 (13.0%), Sylhet 4,100 (12.2%).
   *Action:* verify whether Dhaka's share is demand or just recording
   coverage before shifting stock/marketing. *Limitation:* Dhaka also
   holds 11 of 20 rows; Sylhet's total is 2 rows, one Laptop row being
   3,680 (90%) of it. Shares here measure the sample design as much as
   the market.
2. **Category mix is a price story, not a volume story.** Electronics
   26,540 (**79.1%** of revenue, 28.7% of units, 124.60 revenue/unit);
   Groceries 3,140 (9.4% of revenue, **52.8%** of units, 8.01/unit);
   Clothing 3,870 (11.5%, 28.04/unit). *Action:* manage Electronics for
   revenue protection and Groceries for basket/traffic — different jobs,
   different KPIs. *Limitation:* no cost data, so revenue share says
   nothing about profit share.
3. **Product leaders.** Laptop 11,010 (32.8%, 3 rows, 21 units),
   Smartphone 9,380 (28.0%), Headphones 6,150 (18.3%) — together the
   same 79.1% as Electronics. The top 3 single rows are all Laptop.
   *Action:* availability/pricing checks on these three protect most
   revenue. *Limitation:* 2–4 rows per product; one row moves a product
   by ~10 points of share.
4. **Units vs revenue misleads in aggregate.** Overall correlation
   r = **−0.72**, but within Groceries r ≈ **+1.00** (n=5) and within
   Electronics r = −0.91 — product price mix confounds the pooled
   number. *Action:* never set a units target from the pooled chart;
   analyse within category. *Limitation:* tiny n; correlation on
   aggregated synthetic rows.
5. **Ratings: method changes the answer.** Simple mean **4.55**,
   units-weighted **4.46**, revenue-weighted **4.71**. Leaders: Laptop
   4.87 (n=3), Smartphone 4.77 (n=3); laggard T-Shirt 4.05 (n=2).
   Revenue↔rating r = 0.83 is largely category mix (Electronics is both
   dear and highly rated). *Action:* investigate T-Shirt quality/fit
   before promoting it. *Limitation:* 2–4 ratings per product, scale
   unstated, no rating counts, nothing below 4.0 in the file.
6. **No time pattern is claimable.** Monthly revenue (Jan 5,630 → Oct
   1,810) tracks rows-per-month (4 → 1), not demand. The pre-audit story
   said "+46.0% first to last period" (two single dates); monthly
   first-to-last is −67.9%. Both are artefacts. *Action:* none — get a
   complete daily/monthly series first. *Limitation:* the whole sample.

## How this maps to Power BI (say this in interviews)
- **Slicers sidebar** = Power BI slicers
- **KPI cards** = Power BI Card visuals
- **Custom visual builder** = Power BI fields pane + visual gallery
- **DuckDB SQL** = the query layer you'd do in SQL Server / BigQuery before Power BI
- The `.pbix` version of the same idea: Power Query to load the CSV → model view → same visuals + DAX measures `Total Revenue = SUM(data[revenue])`, `Avg Revenue = AVERAGE(data[revenue])`
- But lead with TowerIQ for Power BI depth — it has the star schema and
  DAX; this app only mirrors the surface ideas.

## Audit fixes (Dec 2026)
1. KPI cards and story ignored the slicers while charts obeyed them →
   everything now uses the filtered view; quality score labelled
   "loaded file".
2. Story "trend" compared first vs last **single dates** labelled as
   periods → calendar-month totals, labelled, with a sparsity warning.
3. Top-group share denominator excluded missing-category rows → they now
   form a `(missing)` group; share suppressed for non-positive totals.
4. Categories grouped raw (`Dhaka` ≠ ` dhaka `) → standardised first.
5. Total/Avg silently used the first numeric column → user-selected
   measure with an explicit ID/rating warning.
6. Custom bar/line/pie plotted raw rows → aggregated sum-by-X; pie
   refused for negative values. Dashboard trend aggregated by month.
7. Correlation mutated `corr.values` in place (read-only on newer
   pandas/numpy) → pairwise computation with constant/NaN guards.
8. Slicer options shrank as you filtered → options from the loaded data;
   empty-filter view no longer crashes the charts/story.
9. `pd.api.is_numeric_dtype` (absent on pandas 2.1) → version-safe import.
10. HOW-TO-DEMO described features that do not exist in this code
    (healthcare sample, Code Lab tab, paste-CSV, cleaned-CSV download) →
    rewritten to match the app. Unused `openpyxl` dropped from
    requirements.

Data logic is in pure pandas/numpy functions and was tested headlessly
(sample + dirty synthetic + 100k-row timing); the Streamlit UI itself
was not run live in the audit environment (Streamlit/DuckDB not
installed there) — first launch is the UI test.

## Keep / merge / drop — DECIDED 14 Dec 2026: archive as learning fixture (see ARCHIVE.md)

Evidence: IntegrityIQ v7.1 already covers auto-KPI detection, dashboards,
retail BI and far deeper data-quality checks than this app's two-check
score; TowerIQ covers the Power BI modelling this app only imitates;
MarketIQ has real domain data this synthetic 20-row sample cannot rival.
External critique agrees (ChatGPT: audit/deprioritise; Gemini:
drop/archive as generic noise). Keeping InsightBoard as a peer portfolio
project dilutes the three flagships and invites interview questions it
cannot answer (grain, currency, margin, scale).

- **Gated future harvest into IntegrityIQ (v8.1 candidate, not done):**
  a read-only DuckDB SQL workbench over the working dataset, and the
  rule-based story sentences as an insights panel. Nothing was merged
  into the shipped IntegrityIQ v8.0.0; the playground code here runs
  arbitrary SQL and must not be copied as-is (see ARCHIVE.md).
- **Keep as a learning/demo fixture, not a CV project:** this repo, the
  sample file, KPI dictionary and verified-insights section — useful for
  "show me pandas/SQL/Plotly quickly" moments and interview warm-ups.
- **Nothing moves to TowerIQ or MarketIQ** — bolting a generic CSV tool
  onto a star-schema BI model or a real-data telecom tracker weakens both.
- **If kept standalone anyway**, the minimum to earn it: a distinct niche
  ("60-second first look at an unfamiliar CSV before modelling"), tested
  on a real 10k+-row file, semantic measure detection (exclude IDs and
  ratings from totals), validity/consistency checks beyond
  completeness/duplicates, and an exportable report. That is rebuilding
  IntegrityIQ's front door — which is why merging wins.

## Honest scope
One flat CSV at a time. No multi-table joins, no Excel, no PDF export, no
semantic column understanding. Date detection needs >80% of a column to
parse as dates; categorical means ≤20 distinct values, so a high-cardinality
dimension (e.g. 500 products) is treated as text and gets no slicer.
