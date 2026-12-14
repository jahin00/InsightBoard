"""
InsightBoard — Universal CSV Analytics
========================================
Upload ANY csv -> get a Power BI-style dashboard, SQL playground,
data-quality score, and auto storytelling.

Stack (the same trio employers ask for):
  Python / pandas  -> loading, cleaning, profiling
  DuckDB (SQL)     -> run real SQL on your file, table name is `data`
  Plotly           -> interactive charts (the web equivalent of Power BI visuals)
  Streamlit        -> the app shell / dashboard layout

Run it:
  pip install -r requirements.txt
  streamlit run app.py

Design note (audit, Dec 2026): all data logic lives in pure functions
below that only need pandas/numpy, so it can be imported and tested
headlessly without Streamlit. Streamlit/Plotly/DuckDB are imported
inside main(). KPI definitions: see KPI_DICTIONARY.md.

Learning map for Jahin:
  Step 1 load -> Step 2 profile types -> Step 3 quality score ->
  Step 4 KPI cards -> Step 5 auto charts -> Step 6 SQL -> Step 7 story
"""

import os
import numpy as np
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
import pandas as pd
from pandas.api.types import is_numeric_dtype, is_string_dtype


# ------------------------------------------------------------ pure data logic
def infer_types(frame: pd.DataFrame):
    """Classify columns; return (converted_copy, numeric, dates, cats, text).

    Rules, in order: numeric dtype -> numeric; >80% parseable as dates ->
    date (converted in the copy); <=20 distinct values -> categorical;
    otherwise text/other. The caller's frame is never mutated.
    """
    frame = frame.copy()
    numeric, dates, cats, text = [], [], [], []
    for col in frame.columns:
        s = frame[col]
        if is_numeric_dtype(s):
            numeric.append(col)
            continue
        parsed_date = pd.to_datetime(s, errors="coerce", format="mixed")
        if len(s) and parsed_date.notna().mean() > 0.8:
            frame[col] = parsed_date
            dates.append(col)
        elif s.nunique(dropna=True) <= 20:
            cats.append(col)
        else:
            text.append(col)
    return frame, numeric, dates, cats, text


def standardise_categories(frame: pd.DataFrame, cat_cols):
    """Merge case/spacing variants of category labels before grouping.

    'Dhaka', ' dhaka ' and 'DHAKA' become one group, displayed with the
    most frequent stripped original label. Missing values stay missing.
    Returns (frame_copy, n_labels_merged).
    """
    frame = frame.copy()
    merged = 0
    for col in cat_cols:
        s = frame[col]
        if not (s.dtype == object or is_string_dtype(s)):
            continue
        stripped = s.map(lambda v: " ".join(str(v).split()) if pd.notna(v) else v)
        key = stripped.map(lambda v: v.casefold() if isinstance(v, str) else v)
        labels = {}
        for k, label in zip(key, stripped):
            if isinstance(k, str):
                labels.setdefault(k, []).append(label)
        canonical = {k: pd.Series(v).mode().iat[0] for k, v in labels.items()}
        merged += sum(len(set(v)) - 1 for v in labels.values())
        frame[col] = [canonical[k] if isinstance(k, str) else orig
                      for k, orig in zip(key, stripped)]
    return frame, merged


def quality_metrics(frame: pd.DataFrame):
    """Completeness-minus-duplicates score. NOT a full quality audit:
    it checks missing cells and exact duplicate rows only (no validity,
    consistency or standardisation checks). See KPI_DICTIONARY.md."""
    total_cells = frame.size
    missing_pct = float(frame.isna().mean().mean() * 100) if total_cells else 0.0
    dup_rows = int(frame.duplicated().sum())
    completeness = 100 - missing_pct
    score = round(max(0.0, completeness - (dup_rows / max(len(frame), 1)) * 100), 2)
    return {"missing_pct": missing_pct, "dup_rows": dup_rows,
            "completeness": completeness, "quality_score": score}


def kpi_summary(frame: pd.DataFrame, measure):
    """Rows plus total/average of the chosen measure over `frame`
    (the filtered view). Average is per non-missing row — the row grain
    is whatever the file's grain is, so read it as 'per record'."""
    out = {"rows": len(frame), "columns": len(frame.columns)}
    if measure is not None and len(frame):
        s = pd.to_numeric(frame[measure], errors="coerce")
        out["total"] = float(s.sum(skipna=True))
        out["average"] = float(s.mean(skipna=True)) if s.notna().any() else float("nan")
    return out


def top_group_share(frame: pd.DataFrame, cat_col, measure):
    """Largest group by summed measure, with share of the frame total.
    Rows with a missing category form a '(missing)' group so the share
    denominator is the true total. Returns None when the total is not
    positive (a share of a zero/negative total is meaningless)."""
    if not len(frame):
        return None
    grouped = (frame.assign(**{cat_col: frame[cat_col].fillna("(missing)")})
               .groupby(cat_col, dropna=False)[measure].sum()
               .sort_values(ascending=False))
    total = float(grouped.sum())
    if total <= 0:
        return None
    return {"group": grouped.index[0], "value": float(grouped.iloc[0]),
            "share_pct": float(grouped.iloc[0] / total * 100), "total": total}


def monthly_totals(frame: pd.DataFrame, date_col, measure):
    """Measure summed by calendar month (months present in the data only;
    absent months are NOT zero-filled, and edge months may be partial)."""
    if not len(frame):
        return pd.Series(dtype=float)
    return (frame.dropna(subset=[date_col])
            .groupby(frame[date_col].dt.to_period("M"))[measure].sum()
            .sort_index())


def strongest_correlation(frame: pd.DataFrame, numeric_cols):
    """Strongest absolute pairwise Pearson correlation, computed pair by
    pair on complete rows. Needs >=3 paired rows and non-constant columns.
    Returns (col_a, col_b, r) or None. (Replaces the old fill_diagonal on
    corr.values, which can be read-only on newer pandas/numpy.)"""
    best = None
    for i, a in enumerate(numeric_cols):
        for b in numeric_cols[i + 1:]:
            pair = frame[[a, b]].dropna()
            if len(pair) < 3 or pair[a].nunique() < 2 or pair[b].nunique() < 2:
                continue
            r = float(pair[a].corr(pair[b]))
            if np.isnan(r):
                continue
            if best is None or abs(r) > abs(best[2]):
                best = (a, b, r)
    return best


def aggregate_for_chart(frame: pd.DataFrame, x, y):
    """Sum y by x for bar/line/pie visuals (raw rows would stack/overlap
    misleadingly). Scatter and box keep raw rows."""
    return (frame.groupby(x, dropna=False, as_index=False)[y].sum()
            .sort_values(y, ascending=False))


def story_lines(filtered: pd.DataFrame, loaded_rows: int, quality: dict,
                cat_cols, date_cols, numeric_cols, measure):
    """Rule-based story sentences computed on the FILTERED view.
    Every number is checkable against the dashboard above it."""
    story = [f"Showing **{len(filtered):,} of {loaded_rows:,} rows** after slicers, "
             f"with a loaded-file data-quality score of "
             f"**{quality['quality_score']}/100** "
             f"({quality['missing_pct']:.1f}% missing cells, "
             f"{quality['dup_rows']} duplicate rows — completeness/duplicates only)."]
    if cat_cols and measure:
        top = top_group_share(filtered, cat_cols[0], measure)
        if top:
            story.append(f"**{top['group']}** leads {cat_cols[0]}, contributing "
                         f"**{top['share_pct']:.1f}%** of total {measure}.")
    if date_cols and measure:
        ts = monthly_totals(filtered, date_cols[0], measure)
        if len(ts) >= 2 and ts.iloc[0] != 0:
            change = (ts.iloc[-1] - ts.iloc[0]) / abs(ts.iloc[0]) * 100
            story.append(f"Monthly {measure} moved **{change:+.1f}%** from "
                         f"{ts.index[0]} to {ts.index[-1]} "
                         f"({len(ts)} months present; sparse or partial months "
                         f"make this volatile — check rows per month first).")
    corr = strongest_correlation(filtered, numeric_cols)
    if corr:
        story.append(f"Strongest relationship: **{corr[0]} ↔ {corr[1]}** "
                     f"(Pearson correlation {corr[2]:.2f}; association, not causation, "
                     f"and easily confounded by group mix).")
    if quality["missing_pct"] > 5:
        story.append(f"⚠️ Caution: {quality['missing_pct']:.1f}% missing cells in the "
                     f"loaded file — clean or explain this before trusting conclusions.")
    return story


# ------------------------------------------------------------------ Streamlit UI
def main():
    import duckdb
    import plotly.express as px
    import streamlit as st

    st.set_page_config(page_title="InsightBoard — Universal CSV Analytics", layout="wide")
    st.title("📊 InsightBoard — Universal CSV Analytics")
    st.caption("Drop any CSV. Get KPIs, charts, a data-quality score, SQL, and a story — no setup per file.")

    # ------------------------------------------------------------ Step 1: Load
    uploaded = st.file_uploader("Upload a CSV (or use the sample)", type=["csv"])
    use_sample = st.checkbox("Use built-in sample sales data", value=not uploaded)

    if uploaded:
        raw = pd.read_csv(uploaded)
    elif use_sample:
        raw = pd.read_csv(os.path.join(BASE_DIR, "sample_sales.csv"))
    else:
        st.info("Upload a CSV to begin.")
        st.stop()

    # --------------------------------------------------- Step 2: Profile types
    df, numeric_cols, date_cols, cat_cols, text_cols = infer_types(raw)
    df, merged_labels = standardise_categories(df, cat_cols)
    st.success(f"Loaded {len(df):,} rows × {len(df.columns)} columns")
    if merged_labels:
        st.caption(f"Standardised categories before grouping: merged "
                   f"{merged_labels} case/spacing label variant(s).")

    with st.expander("🔎 Data profile — types detected automatically"):
        st.write({"numeric": numeric_cols, "date": date_cols,
                  "categorical": cat_cols, "text/other": text_cols})
        st.dataframe(df.head(50), use_container_width=True)
        st.write(df.describe(include="all").T)

    # --------------------------------------- Slicers (the Power BI idea, in code)
    # Options come from the loaded data so choices don't disappear as you
    # filter; KPIs, charts, SQL and story all use the same filtered view.
    st.sidebar.header("Slicers (Power BI-style filters)")
    filtered = df.copy()
    for col in cat_cols[:4]:
        vals = st.sidebar.multiselect(
            col, sorted(df[col].dropna().astype(str).unique()))
        if vals:
            filtered = filtered[filtered[col].astype(str).isin(vals)]
    st.caption(f"Showing {len(filtered):,} of {len(df):,} rows after slicers")

    # ------------------------------------------------- Step 3: Data-quality score
    quality = quality_metrics(df)  # of the loaded file, not the filtered view

    # ------------------------------------------------------------ Step 4: KPIs
    measure = None
    if numeric_cols:
        measure = st.selectbox(
            "Measure for KPI cards, dashboard and story "
            "(defaults to the first numeric column — check it is a real "
            "measure, not an ID or a rating, before trusting a total)",
            numeric_cols, index=0)
    kpis = kpi_summary(filtered, measure)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Rows (after slicers)", f"{kpis['rows']:,}")
    c2.metric("Columns", kpis["columns"])
    c3.metric("Data-quality score (loaded file)", f"{quality['quality_score']}/100")
    c4.metric("Duplicate rows (loaded file)", quality["dup_rows"])
    st.caption("Quality score = completeness − duplicate-row share only. "
               "It does not check validity or consistency — see KPI_DICTIONARY.md.")
    if measure:
        c1.metric(f"Total {measure}", f"{kpis['total']:,.2f}")
        c2.metric(f"Avg {measure} per row", f"{kpis['average']:,.2f}")

    if filtered.empty:
        st.warning("No rows match the current slicers — widen the filters to continue.")
        st.stop()

    # --------------------------------------------------------- Step 5: Charts
    st.subheader("Dashboard")
    col_a, col_b = st.columns(2)

    if date_cols and measure:
        ts = monthly_totals(filtered, date_cols[0], measure).rename_axis(date_cols[0]).reset_index()
        ts[date_cols[0]] = ts[date_cols[0]].astype(str)
        col_a.plotly_chart(px.line(ts, x=date_cols[0], y=measure,
                                   title=f"{measure} by month (months present only)"),
                           use_container_width=True)
    if cat_cols and measure:
        agg = aggregate_for_chart(filtered, cat_cols[0], measure).head(10)
        col_b.plotly_chart(px.bar(agg, x=cat_cols[0], y=measure,
                                  title=f"Top {cat_cols[0]} by {measure}"),
                           use_container_width=True)
    others = [c for c in numeric_cols if c != measure]
    if measure and others:
        st.plotly_chart(px.scatter(filtered, x=measure, y=others[0],
                                   title=f"{others[0]} vs {measure}"),
                        use_container_width=True)
    if measure:
        st.plotly_chart(px.histogram(filtered, x=measure,
                                     title=f"Distribution of {measure}"),
                        use_container_width=True)

    # Custom chart builder — this is your Power BI 'choose fields' pane.
    # Bar/line/pie aggregate (sum Y by X); scatter/box show raw rows.
    st.subheader("Build your own visual")
    chart_type = st.selectbox("Chart type", ["bar", "line", "scatter", "pie", "box"])
    x = st.selectbox("X axis", df.columns)
    y = st.selectbox("Y axis (numeric)", numeric_cols or df.columns)
    if st.button("Render visual"):
        if chart_type in ("bar", "line", "pie"):
            agg = aggregate_for_chart(filtered, x, y)
            if chart_type == "pie" and (agg[y] < 0).any():
                st.warning("Pie needs non-negative values — pick another chart type.")
            elif chart_type == "pie":
                st.plotly_chart(px.pie(agg, names=x, values=y), use_container_width=True)
            else:
                fn = px.bar if chart_type == "bar" else px.line
                st.plotly_chart(fn(agg, x=x, y=y, title=f"Sum of {y} by {x}"),
                                use_container_width=True)
        elif chart_type == "scatter":
            st.plotly_chart(px.scatter(filtered, x=x, y=y), use_container_width=True)
        else:
            st.plotly_chart(px.box(filtered, x=x, y=y), use_container_width=True)

    # ---------------------------------------------------------------- Step 6: SQL
    st.subheader("SQL playground (DuckDB) — table name: `data` (the filtered view)")
    query = st.text_area("SQL", "SELECT * FROM data LIMIT 100", height=110)
    if st.button("Run SQL"):
        try:
            duckdb.register("data", filtered)
            st.dataframe(duckdb.sql(query).df(), use_container_width=True)
        except Exception as e:  # show the error, don't hide it — good analyst habit
            st.error(str(e))
    st.caption("Try: SELECT category, SUM(revenue) AS total FROM data GROUP BY 1 ORDER BY 2 DESC")

    # ------------------------------------------------------ Step 7: Storytelling
    st.subheader("📖 Story — auto-generated, then you edit it")
    story = story_lines(filtered, len(df), quality, cat_cols, date_cols,
                        numeric_cols, measure)
    for line in story:
        st.markdown(f"- {line}")
    st.download_button("Download story as .md", "\n".join(story), file_name="story.md")


if __name__ == "__main__":
    main()
