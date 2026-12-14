# InsightBoard — KPI Dictionary

Every number the app shows, defined. "Grain" = what one unit of the number
refers to. The app is generic (any CSV), so several KPIs are only as
meaningful as the column the user points them at — those caveats are stated,
not hidden.

## Scope rules (apply to all KPIs below)

- **Filtered vs loaded:** KPI cards, dashboard, custom visual, SQL table
  `data` and the story all describe the **filtered view** (after sidebar
  slicers). The data-quality score and duplicate count describe the
  **loaded file** and are labelled as such. (Before the Dec 2026 audit,
  KPI cards and the story silently ignored the slicers while charts
  obeyed them — fixed.)
- **Standardisation before grouping:** categorical labels are stripped,
  internal whitespace collapsed, and case variants merged
  (`Dhaka` / ` dhaka ` / `DHAKA` = one group, shown under the most
  frequent original label; ties break arbitrarily) before any grouping,
  ranking or share is computed.
- **Measure selection:** "Total/Avg" and the dashboard/story use a
  user-selected measure, defaulting to the first numeric column. The app
  cannot tell a measure from an ID or a rating — summing `customer_id`
  or `customer_rating` would be arithmetically valid and meaningless.
  Check the measure before quoting a total.

## KPI cards

| KPI | Definition | Formula | Grain | Caveats |
|---|---|---|---|---|
| Rows (after slicers) | Records in the filtered view | `len(filtered)` | file rows | A "row" is whatever the file's grain is (see sample model in README); it is not automatically an order or a customer. |
| Columns | Fields in the loaded file | `len(df.columns)` | file | Includes ID/text columns. |
| Data-quality score (loaded file) | Completeness minus duplicate-row share, 0–100 | `(100 − missing_cell_%) − (exact_duplicate_rows / rows × 100)`, floored at 0 | loaded file | **Only** checks missing cells and exact duplicate rows. No validity (negative revenue, rating > 5), consistency (revenue ≠ price × units), standardisation or freshness checks. A clean-looking 100 can still be wrong data. Duplicate rows also double-count: a duplicated row with a missing cell is penalised twice. This is a smoke alarm, not IntegrityIQ. |
| Duplicate rows (loaded file) | Rows identical across **all** columns to an earlier row | `df.duplicated().sum()` | loaded file | Near-duplicates (same sale, different rating) are not caught. Legitimate repeated records at a coarse grain look like duplicates. |
| Total {measure} | Sum of the selected measure over the filtered view, missing values skipped | `SUM(measure)` | filtered rows | Currency/unit come from the file and are **not stated by the app** — sample `revenue` has no currency. Meaningless for IDs/ratings (see scope rules). |
| Avg {measure} per row | Mean of the selected measure over non-missing filtered rows | `SUM(measure) / COUNT(non-missing measure)` | per record | Per **record**, not per order/customer/unit. If rows are aggregated sales lines, this is "average line value", nothing more. Sensitive to skew: sample revenue mean 1,677.50 vs median 1,180. |

## Dashboard / custom visual aggregates

| Visual | Definition | Caveats |
|---|---|---|
| {measure} by month | Sum of measure per calendar month present in the filtered view | Months with no rows are absent, **not zero**; first/last months may be partial. With sparse data the line mostly plots how many rows fell in each month. |
| Top {category} by {measure} | Sum of measure per standardised category, top 10 | First categorical column by file order (sample: `region`). Missing category forms a `(missing)` group rather than vanishing. |
| Scatter {other} vs {measure} | One point per filtered row | Raw rows; overplotting and group-mix confounding apply (see correlation caveat). |
| Distribution of {measure} | Histogram of raw filtered values | Binning is Plotly's default; shape claims need the row count beside them. |
| Custom bar/line/pie | **Sum of Y grouped by X** (aggregated) | Pie requires non-negative group sums and is refused otherwise. Before the audit these plotted raw rows, which stacks/overlaps misleadingly. |
| Custom scatter/box | Raw filtered rows | Box quartiles on tiny groups are decorative, not statistical. |

## Story sentences

| Sentence | Definition | Formula | Caveats |
|---|---|---|---|
| Leader + share % | Largest standardised group of the first categorical column by summed measure, as % of the filtered total | `group_sum / total_sum × 100`, missing-category rows included in both via a `(missing)` group | Suppressed when the total is ≤ 0 (share of a zero/negative total is meaningless). Share reflects row-count concentration as much as performance — sample Dhaka holds 11 of 20 rows. |
| Monthly change % | First vs last **calendar month present** in the filtered view | `(last_month_sum − first_month_sum) / \|first_month_sum\| × 100` | Before the audit this compared the first and last **single dates** while calling them "periods" (sample: +46.0% by date vs −67.9% by month — both artefacts of 20 sparse rows). Even monthly, sparse/partial months make it volatile; the sentence says so. Not a growth rate, not seasonally adjusted. |
| Strongest relationship | Largest absolute pairwise Pearson correlation among numeric columns, complete pairs only, ≥3 paired rows, constant columns excluded | Pearson r per pair | Association, not causation; easily confounded by group mix (sample revenue↔rating r = 0.83 largely because Electronics is both expensive and highly rated). IDs included if numeric — check the pair names. |
| Missing-data caution | Shown when loaded-file missing cells > 5% | — | Threshold is a rule of thumb, not a standard. |

## Sample-file measures (for the insights in README)

| Measure | Definition | Caveats |
|---|---|---|
| Revenue | As recorded per row; **currency and tax/discount treatment unspecified** | No cost column exists, so no margin/profit claim is possible anywhere in this project. |
| Units | Items per row | Product pack sizes differ (`Rice 5kg`, `Oil 2L` vs `Laptop`); unit counts are not comparable across categories. |
| Revenue per unit | `SUM(revenue) / SUM(units)` for a group (ratio of sums, not mean of row ratios) | Overall sample value 45.15 mixes 8.01 groceries with 524.29 laptops — only meaningful within a product/category. |
| Customer rating | Per-row score, observed 4.0–4.9; **scale maximum unstated** (assumed 5) | Averaging method matters: sample simple mean 4.55, units-weighted 4.46, revenue-weighted 4.71. The app, if pointed at this column, shows the simple per-row mean. No rating count per row is recorded, so no weighting is provably correct. |
