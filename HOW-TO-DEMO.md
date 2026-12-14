# How to demo InsightBoard (3 minutes)

Matches the actual app (audited Dec 2026 — earlier versions of this file
described a healthcare sample, a Code Lab tab and paste-CSV input that do
not exist in this code; do not demo those).

## Run it first
```bash
pip install -r requirements.txt
streamlit run app.py
```
The sample sales data loads by default (checkbox on, no upload needed).
If you replaced `app.py` while an old copy was running, fully stop and
relaunch — a browser refresh keeps the old build in memory.

## Try it in this order
1. **Sample sales (opens by default)** — KPI cards: 20 rows, quality
   100/100 (completeness/duplicates only), total revenue 33,550, avg
   1,677.50 per row. Measure selector defaults to `revenue`, the first
   numeric column.
2. **Slicers** — sidebar, pick Region = Dhaka: rows drop to 11, total
   revenue to 19,540, and charts, SQL table and story all follow the
   same filtered view. Clear the slicer to restore.
3. **Dashboard** — revenue by month (note: months present only, sparse
   data — say so), top region by revenue (Dhaka 58.2%), units vs
   revenue scatter, revenue histogram.
4. **Build your own visual** — e.g. bar, X = category, Y = revenue:
   Electronics 26,540 (79.1%). Bar/line/pie aggregate; scatter/box are
   raw rows.
5. **SQL playground** — table `data` is the filtered view. Run:
   `SELECT category, SUM(revenue) AS total FROM data GROUP BY 1 ORDER BY 2 DESC`
6. **Story** — plain-English, rule-based sentences (leader share,
   monthly change with its sparsity warning, strongest correlation with
   its confounding warning). Downloadable as `story.md` — that is the
   only download.
7. **Your own CSV** — upload any flat CSV; types, slicers, KPIs and
   story rebuild from its columns. Check the measure selector landed on
   a real measure, not an ID or rating, before quoting totals.

## What to point at
- **Story section** — checkable sentences, not just charts; every number
  traces to the dashboard above it, caveats included.
- **One filtered view everywhere** — slicers drive KPIs, charts, SQL and
  story together, like Power BI.
- **Standardisation before grouping** — `Dhaka` / ` dhaka ` / `DHAKA`
  merge into one group; the app reports how many label variants merged.
- **Honest quality score** — completeness minus duplicates only, labelled
  as such; deep quality work lives in IntegrityIQ.

## Interview lines (honest, defensible)
- "It's a first-look tool for an unfamiliar CSV — profile, slice, query,
  story — built to learn pandas, DuckDB SQL, Plotly and Streamlit. My
  depth projects are TowerIQ for Power BI modelling, MarketIQ for real
  telecom data, and IntegrityIQ for data quality and retail BI."
- "The same aggregation in three languages: SQL groups and sums in
  DuckDB, pandas does it in Python, DAX would do it in Power BI."
- "Scope is honest: one flat CSV, no joins, no semantic understanding —
  it will happily total an ID column if you point it at one, so the
  measure selector warns about that."

## Don't claim
- Don't say it replaces Power BI — it *mirrors* Power BI ideas (slicers,
  cards, fields pane) in the browser; TowerIQ is the real Power BI proof.
- Don't say the story is AI — it's rule-based from the actual numbers.
- Don't quote sample insights as business findings — 20 synthetic rows,
  currency unspecified, no cost data; they are illustrative only
  (see README).
- Don't present it as a peer of TowerIQ/MarketIQ/IntegrityIQ — the
  decision (14 Dec 2026) is archive this as a learning fixture;
  DuckDB workbench is only a gated future harvest (see ARCHIVE.md).
