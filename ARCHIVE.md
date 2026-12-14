# InsightBoard — ARCHIVED as a learning fixture (14 Dec 2026)

**Decision:** archive. Not a standalone portfolio product, not a flagship,
not maintained. Superseded by **IntegrityIQ** for CSV intake, profiling,
KPI/dashboard work and data-quality checks, and by **Messy Intelligence**
for messy-text extraction. The code stays here, runnable, as a learning
fixture — archiving is not deleting.

Decided 14 Dec 2026 after a four-AI review (ChatGPT, Claude, Gemini,
DeepSeek — unanimous: archive, do not finish standalone). Two review
errors were discarded before deciding: Gemini/ChatGPT misread the Dec 2026
audit fixes as *outstanding* (they were already implemented — see
`test_insightboard.py`, 22/22), and DeepSeek confused Jahin's IntegrityIQ
with an unrelated external ethics/compliance product of the same name.

## What it is

A generic CSV dashboard (Python, Streamlit, port 8505): upload one flat
CSV → type profiling, completeness/duplicates quality score, KPI cards,
Plotly charts with sidebar slicers, a DuckDB SQL playground over the
filtered view, and rule-based story sentences. Sample:
`sample_sales.csv`, 20 rows × 7 columns, synthetic, currency unspecified.
Verified sample numbers: total revenue 33,550, avg 1,677.50/row, Dhaka
19,540 (58.2%), quality 100/100 (completeness/duplicates only).
Definitions and caveats: `KPI_DICTIONARY.md`. Demo script: `HOW-TO-DEMO.md`.

## Why archived

- Its core (CSV intake → KPIs → charts) duplicates IntegrityIQ v8, which
  does profiling, rules, quarantine, certification and retail BI properly.
- A generic dashboard has no distinct business problem (stated in README
  before this decision) and dilutes the flagship projects on a CV.
- Finishing it to peer standard means rebuilding IntegrityIQ's front door.

## Harvested / not harvested

- **Harvested now:** nothing into IntegrityIQ. IntegrityIQ v8.0.0 shipped
  as-is; this archive does not modify it.
- **Gated future harvest (v8.1 candidate, only if a real need appears):**
  the DuckDB SQL playground idea — as a *read-only* SQL workbench over
  IntegrityIQ's working dataset, single statement, row cap, external
  access disabled, SQL-vs-pandas rule counts cross-checked by test.
  The playground code here is **not** safe to copy as-is: it runs
  arbitrary user SQL via the global `duckdb.register`/`duckdb.sql`
  (writes, `COPY`, `ATTACH` not blocked). Local single-user demo only —
  never host it as-is.
- **Also reusable as ideas:** rule-based story sentences with caveats,
  standardise-before-grouping, one-filtered-view-everywhere.
- **Not harvested:** dashboard UI, KPI engine, quality score (two checks
  only — IntegrityIQ's rule engine supersedes it), sample insights
  (20 synthetic rows, illustrative only).

## Known limitations (frozen, will not be fixed here)

- One flat CSV at a time; no joins, Excel, PDF export, or semantic
  column understanding. It will total an ID/rating column if pointed at
  one (measure selector warns; default is first numeric column).
- Numbers stored as strings (`"1,000"`) are not parsed as measures.
- Date detection needs >80% parseable; categorical = ≤20 distinct values,
  so high-cardinality dimensions get no slicer. A 100%-null column is
  classified categorical.
- Quality score checks missing cells + exact duplicates only — no
  validity, consistency, standardisation or freshness checks.
- Monthly trend shows months present only (absent months not zero-filled);
  sparse/partial months make the story's monthly change volatile.
- SQL playground: arbitrary SQL, local use only (see above).
- Streamlit UI not run live in the audit environment; pure logic is
  tested headlessly (`test_insightboard.py` 22/22, incl. fixture shapes:
  no date column, all-text, 100%-null, single row, numbers-as-strings).
  First launch on Windows is the UI test; stop any old copy fully before
  replacing files.

## Portfolio / CV wording

- ✅ "InsightBoard: exploratory CSV dashboard prototype (Python,
  Streamlit, DuckDB, Plotly) — archived learning fixture, superseded by
  IntegrityIQ."
- Keep behind "View all" on the portfolio site; not in the flagship row,
  not a headline CV project.
- ❌ No "AI-powered", "automated insights", performance/scale/user
  metrics, or peer-of-IntegrityIQ framing. No invented numbers.

## Run it anyway

```bash
pip install -r requirements.txt
streamlit run app.py          # port 8505 via .streamlit/config.toml
python -m unittest test_insightboard -v   # 22 tests, headless
```
