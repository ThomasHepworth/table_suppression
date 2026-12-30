import unittest
from importlib.util import find_spec
from itertools import product

from table_suppress import (
    NoVerifiedResult,
    PrimaryOnlyWarning,
    SearchLimitReached,
    TableSuppression,
    UnsafeTable,
)

DATA = [[5, 1, 25], [2, 9, 4], [1, 5, 3]]
PUBLIC = [[None, None, v] for v in (25, 4, 3)]


class Tables(unittest.TestCase):
    def test_readme(self):
        table = TableSuppression(DATA, add_totals="both")
        self.assertEqual(table.suppress(placeholder="[c]"), [
            ["[c]", "[c]", "25", "31"], ["[c]", "[c]", "4", "15"],
            ["[c]", "[c]", "3", "9"], ["8", "15", "32", "55"],
        ])
        self.assertEqual(table.report["hidden_cells"], 6)
        self.assertEqual(TableSuppression(DATA).suppress(), PUBLIC)

    def test_ties_and_sums(self):
        for top, expected in [([1,2,1], [[None]*3,[3,14,3],[None]*3]),
                              ([1,8,1], [[None,8,None],[None,14,None],[4,11,4]])]:
            self.assertEqual(TableSuppression([top,[3,14,3],[4,11,4]]).suppress(), expected)
        t = TableSuppression([[1,7,7]], known_totals="row")
        self.assertEqual(t.suppress(), [[None,None,7]])

    def test_fallback(self):
        t = TableSuppression([[1,2,2,3]], known_totals="row")
        self.assertEqual(t.suppress(), [[None,None,None,3]])
        self.assertEqual(t.suppress(min_values=3), [[None]*4])
        self.assertEqual(t.policy["min_values"], 2)

    def test_preview_and_isolation(self):
        t = TableSuppression(DATA, placeholder=-1)
        t.suppress()
        with self.assertWarns(PrimaryOnlyWarning):
            preview = t.suppress(suppression="primary", threshold=5)
        self.assertEqual(preview[0], [-1,-1,25])
        self.assertEqual(t.report["status"], "preview")
        with self.assertRaises(NoVerifiedResult):
            _ = t.suppressed
        self.assertEqual(t.suppress(placeholder=None), PUBLIC)
        self.assertEqual(t.suppress()[0], [-1,-1,25])

    def test_selection(self):
        t = TableSuppression([["secret",1,7,9]], known_totals="row", count_columns=[1,2,3])
        self.assertEqual(t.shape, (1,4))
        self.assertEqual(t.suppress(), [[None,None,9]])

    def test_axes(self):
        axes = ["none","row","column","both"]
        for known, add in product(axes,repeat=2):
            with self.subTest(known=known,add=add):
                t = TableSuppression(DATA,known_totals=known,add_totals=add)
                out = t.suppress()
                self.assertEqual(len(out), 3+int(add in ("column","both")))
                self.assertEqual(len(out[0]), 3+int(add in ("row","both")))
                effective = axes[axes.index(known)|axes.index(add)]
                body = [row[:3] for row in out[:3]]
                self.assertEqual(body,t.suppress(known_totals=effective,add_totals="none"))

    def test_overrides(self):
        t = TableSuppression([[0,1,2,3]],known_totals="none")
        self.assertEqual(t.suppress(suppress_zero=False),[[0,None,None,3]])
        self.assertEqual(t.suppress(threshold=0,suppress_zero=False),[[0,1,2,3]])
        with self.assertRaises(UnsafeTable):
            t.suppress(threshold=0)
        with self.assertRaises(NoVerifiedResult):
            _ = t.suppressed

    def test_snapshot(self):
        a = [r.copy() for r in DATA]
        t = TableSuppression(a)
        a[0][0] = 12
        t.table[0][0] = 15
        t.suppress()[0][0] = 15
        self.assertEqual(t.table,DATA)
        self.assertEqual(t.suppressed,PUBLIC)

    def test_large_grid_releases_only_verified_results(self):
        # A balanced 2x2 change gives each hidden 1 three values (0, 1, 2).
        t = TableSuppression([[1]*9]*8)
        self.assertEqual(t.suppress(), [[None]*9]*8)
        self.assertEqual(t.suppress(min_values=3), [[None]*9]*8)
        with self.assertRaises(SearchLimitReached):
            t.suppress(min_values=4)
        self.assertEqual(t.report["status"], "limit")
        with self.assertRaises(NoVerifiedResult):
            _ = t.suppressed

    def test_large_grid_with_both_axes_cannot_be_split(self):
        grid = [[14]*9 for _ in range(8)]
        grid[0][:2] = [1, 2]
        t = TableSuppression(grid, known_totals="row")
        self.assertEqual(t.suppress()[0], [None, None] + [14]*7)
        with self.assertRaises(SearchLimitReached):
            t.suppress(add_totals="column")
        with self.assertRaises(NoVerifiedResult):
            _ = t.suppressed

    def test_errors(self):
        for a in [[],[[]],[[True]],[[1.5]],[[None]],[[-1]],[[2**31]],[[1],[1,2]]]:
            with self.assertRaises(ValueError):
                TableSuppression(a)
        t = TableSuppression(DATA)
        for args in [dict(placeholder=0),dict(placeholder="2"),dict(suppression="auto"),
                     dict(min_values=1),dict(known_totals="bad")]:
            with self.assertRaises(ValueError):
                t.suppress(**args)
        with self.assertRaises(UnsafeTable):
            TableSuppression([[1]]).suppress()
        with self.assertRaises(UnsafeTable):
            TableSuppression([[1,1]],known_totals="row",add_totals="row").suppress()

    @unittest.skipUnless(find_spec("pandas"), "optional pandas")
    def test_dataframe(self):
        import pandas as pd
        df = pd.DataFrame(DATA,columns=list("ABC"),index=["<North>","Central","South"])
        df["id"] = "secret"
        t = TableSuppression(df,count_columns=list("ABC"),add_totals="both")
        out = t.suppress()
        self.assertTrue(all(str(v)=="Int64" for v in out.dtypes))
        self.assertTrue(pd.isna(out.iloc[0,0]))
        self.assertEqual(out.loc["Total","Total"],55)
        self.assertNotIn("id",out)
        self.assertNotIn("<North>",t._repr_html_())
        self.assertEqual(t.suppress(placeholder="~").iloc[0,2],"25")

    def test_alternative_inputs(self):
        alternatives = [DATA,
            [[6,0,25],[1,10,4],[1,5,3]],
            [[4,2,25],[2,9,4],[2,4,3]],
        ]
        for a in alternatives:
            self.assertEqual(list(map(sum, a)), [31,15,9])
            self.assertEqual(list(map(sum, zip(*a))), [8,15,32])
            self.assertEqual(TableSuppression(a).suppress(), PUBLIC)
        for i in range(3):
            for j in range(2):
                self.assertGreater(len({x[i][j] for x in alternatives}), 1)
