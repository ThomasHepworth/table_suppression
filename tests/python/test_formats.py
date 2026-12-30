"""The same policy and verified counts must survive every format conversion."""
import json
import unittest
from importlib.util import find_spec
from itertools import product
from pathlib import Path

import pytest
from table_suppress import (
    NoVerifiedResult,
    PrimaryOnlyWarning,
    TableSuppression,
    UnsafeTable,
)

DATA = [[5, 1, 25], [2, 9, 4], [1, 5, 3]]
NAMES = ["A", "B", "C"]
OPTIONAL = ["pandas", "polars", "duckdb"]
FORMATS = ["list"] + [name for name in OPTIONAL if find_spec(name)]


def source(kind, data=DATA):
    if kind == "list":
        return [row.copy() for row in data]
    if kind == "pandas":
        import pandas as pd
        return pd.DataFrame(data, columns=NAMES)
    if kind == "polars":
        import polars as pl
        return pl.DataFrame(data, schema=NAMES, orient="row")
    import duckdb
    return duckdb.sql('SELECT * FROM (VALUES (?, ?, ?), (?, ?, ?), (?, ?, ?)) '
                      'AS t("A", "B", "C")', params=sum(data, []))


def values(out, kind):
    if kind == "list":
        assert isinstance(out, list)
        return out
    if kind == "pandas":
        import pandas as pd
        assert isinstance(out, pd.DataFrame)
        return out.to_numpy(dtype=object, na_value=None).tolist()
    if kind == "polars":
        import polars as pl
        assert isinstance(out, pl.DataFrame)
        return [list(row) for row in out.rows()]
    import duckdb
    assert isinstance(out, duckdb.DuckDBPyRelation)
    return [list(row) for row in out.fetchall()]


class Formats(unittest.TestCase):
    def test_shared_cases(self):
        cases = Path(__file__).resolve().parents[1] / "data/suppression_cases.json"
        for case, dst in product(json.loads(cases.read_text()), FORMATS):
            with self.subTest(case=case["name"], dst=dst):
                table = TableSuppression(case["rows"], **case["policy"])
                if "error" in case:
                    with self.assertRaises(UnsafeTable) as error:
                        table.suppress(output=dst)
                    self.assertEqual(type(error.exception).__name__, case["error"])
                else:
                    self.assertEqual(values(table.suppress(output=dst), dst), case["expected"])

    @pytest.mark.expensive
    def test_all_pairs(self):
        for src in FORMATS:
            table = TableSuppression(source(src))
            self.assertEqual(values(table.table, src), DATA)
            self.assertEqual(table.shape, (3, 3))
            self.assertIn("PRIVATE ORIGINAL", repr(table))
            for dst, marker, totals in product(FORMATS, (None, -1, "[c]"),
                                                ("none", "row", "column", "both")):
                with self.subTest(src=src, dst=dst, marker=marker, totals=totals):
                    args = dict(placeholder=marker, add_totals=totals)
                    expected = TableSuppression(DATA).suppress(**args)
                    out = table.suppress(output=dst, **args)
                    self.assertEqual(values(out, dst), expected)
                    # Audit under the exact policy used for this release. The
                    # overrides on suppress() do not change table's defaults.
                    reviewer = TableSuppression(source(src), **args)
                    self.assertEqual(reviewer.audit(out)["status"], "verified")
                    self.assertEqual(values(table.suppressed, dst), expected)
                    self.assertEqual(table.report["output"], dst)
                    self.assertEqual(table.report["hidden_cells"], 6)
                    if dst != "list":
                        names = ["column_0", "column_1", "column_2"] if src == "list" else NAMES
                        extra = ["Total"] if totals in ("row", "both") else []
                        self.assertEqual(list(out.columns), names + extra)
            self.assertEqual(values(table.suppress(), src), TableSuppression(DATA).suppress())

    def test_preview_and_refusal(self):
        for dst in FORMATS:
            with self.subTest(dst=dst):
                table = TableSuppression([[1]], known_totals="none")
                self.assertEqual(values(table.suppress(output=dst), dst), [[None]])
                with self.assertRaises(UnsafeTable):
                    table.suppress(output=dst, known_totals="both")
                with self.assertRaises(NoVerifiedResult):
                    _ = table.suppressed
                with self.assertWarns(PrimaryOnlyWarning):
                    preview = table.suppress(output=dst, suppression="primary")
                self.assertEqual(values(preview, dst), [[None]])
                with self.assertRaises(NoVerifiedResult):
                    _ = table.suppressed

    def test_invalid_format(self):
        table = TableSuppression(DATA)
        table.suppress()
        with self.assertRaisesRegex(ValueError, "output"):
            table.suppress(output="csv")
        with self.assertRaises(NoVerifiedResult):
            _ = table.suppressed

    def test_missing_optional_packages(self):
        for dst in set(OPTIONAL) - set(FORMATS):
            with self.assertRaisesRegex(ImportError, r"table_suppress\[" + dst):
                TableSuppression(DATA).suppress(output=dst)

    def test_numeric_and_text_types(self):
        for dst in FORMATS[1:]:
            table = TableSuppression([[1, 2, 2147483647, 2147483647]], known_totals="none")
            out = table.suppress(output=dst, add_totals="row")
            self.assertEqual(values(out, dst), [[None, None, 2147483647, 2147483647, 4294967297]])
            self.assertEqual({str(x) for x in out.dtypes},
                             {"BIGINT" if dst == "duckdb" else "Int64"})
            out = table.suppress(output=dst, placeholder="*")
            self.assertEqual({str(x).lower() for x in out.dtypes},
                             {"varchar" if dst == "duckdb" else "string"})

    def test_private_fields_and_column_order(self):
        for src in FORMATS:
            data = source(src, [[5, 1, 10001], [2, 9, 10002], [1, 5, 10003]])
            selected = [1, 0] if src == "list" else ["B", "A"]
            table = TableSuppression(data, count_columns=selected, known_totals="none")
            for dst in FORMATS:
                out = table.suppress(output=dst)
                self.assertEqual(values(out, dst), [[None, 5], [9, None], [5, None]])
                if dst != "list":
                    names = ["column_1", "column_0"] if src == "list" else ["B", "A"]
                    self.assertEqual(list(out.columns), names)
                if dst == "duckdb":
                    self.assertNotIn("10001", out.sql_query())

    @unittest.skipUnless(find_spec("duckdb"), "optional duckdb")
    def test_duckdb_snapshot(self):
        import duckdb
        with duckdb.connect() as con:
            with self.assertRaisesRegex(TypeError, "relation"):
                TableSuppression(con)
            con.execute("CREATE TABLE t AS SELECT 'private' AS note, 1 AS a, 4 AS b")
            table = TableSuppression(con.table("t"), count_columns=["a", "b"], known_totals="none")
            con.execute("UPDATE t SET a=7")
        self.assertEqual(table.table.fetchall(), [("private", 1, 4)])
        out = table.suppress()
        self.assertEqual(out.fetchall(), [(None, 4)])
        self.assertEqual(out.fetchall(), [(None, 4)])
        self.assertEqual(table.suppressed.fetchall(), [(None, 4)])
        self.assertNotIn("private", out.sql_query())
        self.assertEqual(out.filter("b > 2").fetchall(), [(None, 4)])

    @unittest.skipUnless(find_spec("duckdb"), "optional duckdb")
    def test_duckdb_names_and_markers(self):
        import duckdb
        with self.assertRaises(ValueError):
            TableSuppression(duckdb.sql('SELECT 3 AS x, 4 AS "X"'))
        with self.assertRaises(ValueError):
            TableSuppression(duckdb.sql('SELECT 3 AS total'), add_totals="row").suppress()
        src = duckdb.sql('SELECT 1 AS "A""B", 3 AS "select"')
        out = TableSuppression(src, known_totals="none").suppress(placeholder="it's hidden")
        self.assertEqual(out.columns, ['A"B', "select"])
        self.assertEqual(out.fetchall(), [("it's hidden", "3")])
        for expr in ["NULL", "true", "1.2", "-1", "2147483648"]:
            with self.assertRaises(ValueError):
                TableSuppression(duckdb.sql("SELECT " + expr + " AS n"))

    @unittest.skipUnless(find_spec("polars"), "optional polars")
    def test_polars_snapshot(self):
        import polars as pl
        data = source("polars")
        with self.assertRaises(TypeError):
            TableSuppression(data.lazy())
        table = TableSuppression(data)
        data[0, 0] = 777
        table.table[0, 0] = 111
        table.suppress()[0, 2] = 888
        self.assertEqual(table.table[0, 0], 5)
        self.assertEqual(table.suppressed[0, 2], 25)
        for bad in [True, None, -1, 1.5, 2**31]:
            with self.assertRaises(ValueError):
                TableSuppression(pl.DataFrame({"n": [bad]}))

    @unittest.skipUnless(find_spec("pandas"), "optional pandas")
    def test_index_policy(self):
        data = source("pandas")
        data.index = ["North", "Central", "South"]
        table = TableSuppression(data, add_totals="both")
        self.assertEqual(list(table.suppress().index), [*data.index, "Total"])
        for dst in FORMATS:
            if dst != "pandas":
                self.assertEqual(values(table.suppress(output=dst), dst),
                                 TableSuppression(DATA, add_totals="both").suppress())
        data.columns = [1, "1", "B"]
        for dst in set(FORMATS) & {"polars", "duckdb"}:
            with self.assertRaises(ValueError):
                TableSuppression(data).suppress(output=dst)
