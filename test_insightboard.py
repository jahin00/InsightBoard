"""Regression tests for InsightBoard's archived pure data logic.

Covers the Dec 2026 audit fixes (filtered-view KPIs/story, monthly totals,
missing-category share denominator, category standardisation, measure
selection contract, aggregated bar/line/pie data, pairwise correlation
guards, empty-filter safety) plus fixture shapes: no date column, all-text,
100%-null column, single row, numbers-as-strings. Headless: pandas/numpy
only, no Streamlit/DuckDB/Plotly. Run: python -m unittest test_insightboard -v
"""
import math
import os
import unittest

import pandas as pd

import app

BASE = os.path.dirname(os.path.abspath(__file__))


def load_sample():
    raw = pd.read_csv(os.path.join(BASE, "sample_sales.csv"))
    df, numeric, dates, cats, text = app.infer_types(raw)
    df, merged = app.standardise_categories(df, cats)
    return df, numeric, dates, cats, text, merged


class TestSampleRegression(unittest.TestCase):
    def test_sample_shape_and_types(self):
        df, numeric, dates, cats, text, merged = load_sample()
        self.assertEqual(df.shape, (20, 7))
        self.assertEqual(numeric, ["revenue", "units", "customer_rating"])
        self.assertEqual(dates, ["date"])
        self.assertEqual(cats, ["region", "category", "product"])
        self.assertEqual(text, [])
        self.assertEqual(merged, 0)  # sample labels already standardised

    def test_sample_kpis(self):
        df, *_ = load_sample()
        q = app.quality_metrics(df)
        self.assertEqual(q, {"missing_pct": 0.0, "dup_rows": 0,
                             "completeness": 100.0, "quality_score": 100.0})
        k = app.kpi_summary(df, "revenue")
        self.assertEqual((k["rows"], k["columns"]), (20, 7))
        self.assertEqual(k["total"], 33550.0)
        self.assertEqual(k["average"], 1677.5)

    def test_filtered_view_kpis_and_story(self):  # audit fix 1
        df, numeric, dates, cats, _, _ = load_sample()
        dhaka = df[df["region"] == "Dhaka"]
        k = app.kpi_summary(dhaka, "revenue")
        self.assertEqual((k["rows"], k["total"]), (11, 19540.0))
        story = app.story_lines(dhaka, len(df), app.quality_metrics(df),
                                cats, dates, numeric, "revenue")
        self.assertIn("11 of 20 rows", story[0])
        self.assertIn("Dhaka", story[1])
        self.assertIn("100.0%", story[1])  # filtered: Dhaka is all of it

    def test_monthly_totals_not_single_dates(self):  # audit fix 2
        df, *_ = load_sample()
        ts = app.monthly_totals(df, "date", "revenue")
        self.assertEqual(len(ts), 10)
        self.assertEqual(ts.iloc[0], 5630)
        self.assertEqual(ts.iloc[-1], 1810)
        self.assertAlmostEqual((ts.iloc[-1] - ts.iloc[0]) / ts.iloc[0] * 100,
                               -67.9, places=1)

    def test_top_group_share_sample(self):
        df, *_ = load_sample()
        top = app.top_group_share(df, "region", "revenue")
        self.assertEqual(top["group"], "Dhaka")
        self.assertEqual(top["value"], 19540.0)
        self.assertAlmostEqual(top["share_pct"], 58.24, places=2)
        self.assertEqual(top["total"], 33550.0)

    def test_strongest_correlation_sample(self):  # audit fix 7
        df, numeric, *_ = load_sample()
        a, b, r = app.strongest_correlation(df, numeric)
        self.assertEqual((a, b), ("revenue", "customer_rating"))
        self.assertAlmostEqual(r, 0.826, places=3)

    def test_aggregate_for_chart_sums(self):  # audit fix 6
        df, *_ = load_sample()
        agg = app.aggregate_for_chart(df, "category", "revenue")
        self.assertEqual(agg.iloc[0]["category"], "Electronics")
        self.assertEqual(agg.iloc[0]["revenue"], 26540)
        self.assertEqual(agg["revenue"].sum(), 33550)


class TestAuditFixes(unittest.TestCase):
    def test_missing_category_in_share_denominator(self):  # fix 3
        df = pd.DataFrame({"g": ["A", None, "B"], "v": [10.0, 30.0, 10.0]})
        top = app.top_group_share(df, "g", "v")
        self.assertEqual(top["group"], "(missing)")
        self.assertEqual(top["total"], 50.0)
        self.assertEqual(top["share_pct"], 60.0)

    def test_share_suppressed_nonpositive_total(self):  # fix 3
        for vals in ([0.0, 0.0], [-5.0, 1.0]):
            df = pd.DataFrame({"g": ["A", "B"], "v": vals})
            self.assertIsNone(app.top_group_share(df, "g", "v"))

    def test_standardise_case_spacing_variants(self):  # fix 4
        df = pd.DataFrame({"city": ["Dhaka", " dhaka ", "DHAKA", "Sylhet", None],
                           "v": [1, 2, 3, 4, 5]})
        out, merged = app.standardise_categories(df, ["city"])
        self.assertEqual(merged, 2)
        self.assertEqual(out["city"].iloc[:3].nunique(), 1)
        self.assertTrue(pd.isna(out["city"].iloc[4]))  # missing stays missing
        self.assertEqual(df["city"].iloc[1], " dhaka ")  # caller not mutated

    def test_standardise_pandas_string_dtype(self):  # pandas>=2 string dtype
        df = pd.DataFrame({"city": pd.array(["Dhaka", " dhaka ", "DHAKA", None],
                                            dtype="string"),
                           "v": [1, 2, 3, 4]})
        out, merged = app.standardise_categories(df, ["city"])
        self.assertEqual(merged, 2)
        self.assertEqual(out["city"].iloc[:3].nunique(), 1)

    def test_measure_is_explicit_argument(self):  # fix 5 (contract)
        df = pd.DataFrame({"id": [1, 2], "revenue": [100.0, 50.0]})
        self.assertEqual(app.kpi_summary(df, "revenue")["total"], 150.0)
        self.assertNotIn("total", app.kpi_summary(df, None))

    def test_correlation_guards(self):  # fix 7
        const = pd.DataFrame({"a": [1, 1, 1, 1], "b": [1.0, 2, 3, 4]})
        self.assertIsNone(app.strongest_correlation(const, ["a", "b"]))
        few = pd.DataFrame({"a": [1.0, 2], "b": [3.0, 4]})
        self.assertIsNone(app.strongest_correlation(few, ["a", "b"]))
        with_nan = pd.DataFrame({"a": [1.0, 2, 3, None], "b": [2.0, 4, 6, 8]})
        a, b, r = app.strongest_correlation(with_nan, ["a", "b"])
        self.assertAlmostEqual(r, 1.0)

    def test_empty_filter_no_crash(self):  # fix 8 (logic side)
        df, numeric, dates, cats, _, _ = load_sample()
        empty = df.iloc[0:0]
        self.assertEqual(app.kpi_summary(empty, "revenue")["rows"], 0)
        self.assertIsNone(app.top_group_share(empty, "region", "revenue"))
        self.assertTrue(app.monthly_totals(empty, "date", "revenue").empty)
        story = app.story_lines(empty, len(df), app.quality_metrics(df),
                                cats, dates, numeric, "revenue")
        self.assertIn("0 of 20 rows", story[0])


class TestFixtureShapes(unittest.TestCase):
    def test_no_date_column(self):
        df = pd.DataFrame({"g": ["A", "B", "A"], "v": [1.0, 2, 3]})
        out, numeric, dates, cats, _ = app.infer_types(df)
        self.assertEqual(dates, [])
        self.assertEqual(numeric, ["v"])
        self.assertEqual(cats, ["g"])

    def test_all_text_high_cardinality(self):
        df = pd.DataFrame({"note": [f"free text {i}" for i in range(30)]})
        _, numeric, dates, cats, text = app.infer_types(df)
        self.assertEqual((numeric, dates, cats), ([], [], []))
        self.assertEqual(text, ["note"])  # no slicer, by design (<=20 rule)

    def test_all_null_column(self):
        df = pd.DataFrame({"a": [None, None], "b": [1, 2]})
        _, numeric, dates, cats, _ = app.infer_types(df)
        self.assertEqual(numeric, ["b"])
        self.assertEqual(cats, ["a"])  # 0 distinct -> categorical (limitation)
        q = app.quality_metrics(df)
        self.assertEqual(q["missing_pct"], 50.0)
        self.assertEqual(q["quality_score"], 50.0)

    def test_single_row(self):
        df = pd.DataFrame({"g": ["A"], "v": [42.0]})
        self.assertEqual(app.kpi_summary(df, "v")["total"], 42.0)
        self.assertEqual(app.top_group_share(df, "g", "v")["share_pct"], 100.0)
        self.assertIsNone(app.strongest_correlation(df, ["v"]))

    def test_numbers_as_strings_not_numeric(self):
        # Known limitation: "1,000" is not parsed as a measure.
        df = pd.DataFrame({"amt": ["1,000", "2,000", "3,000"], "x": [1, 2, 3]})
        _, numeric, _, cats, _ = app.infer_types(df)
        self.assertEqual(numeric, ["x"])
        self.assertEqual(cats, ["amt"])

    def test_quality_duplicates_and_missing(self):
        df = pd.DataFrame({"a": [1, 1, None], "b": ["x", "x", "y"]})
        q = app.quality_metrics(df)
        self.assertEqual(q["dup_rows"], 1)
        self.assertAlmostEqual(q["missing_pct"], 100 / 6)
        self.assertAlmostEqual(q["quality_score"],
                               round(100 - 100 / 6 - 100 / 3, 2))

    def test_kpi_average_skips_missing(self):
        df = pd.DataFrame({"v": [10.0, None, 20.0]})
        k = app.kpi_summary(df, "v")
        self.assertEqual((k["total"], k["average"]), (30.0, 15.0))
        k2 = app.kpi_summary(pd.DataFrame({"v": [None, None]}), "v")
        self.assertTrue(math.isnan(k2["average"]))

    def test_infer_types_does_not_mutate_caller(self):
        raw = pd.DataFrame({"d": ["2026-01-01", "2026-02-01"], "v": [1, 2]})
        out, _, dates, _, _ = app.infer_types(raw)
        self.assertEqual(dates, ["d"])
        self.assertEqual(raw["d"].iloc[0], "2026-01-01")  # still strings
        self.assertTrue(pd.api.types.is_datetime64_any_dtype(out["d"]))


if __name__ == "__main__":
    unittest.main()
