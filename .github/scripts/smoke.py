"""Run in a fresh environment with only the release wheel installed."""

from tablesuppress import TableSuppression, UnsafeTable

table = TableSuppression([[5, 1, 25], [2, 9, 4], [1, 5, 3]], add_totals="both")
assert table.suppress() == [
    [None, None, 25, 31],
    [None, None, 4, 15],
    [None, None, 3, 9],
    [8, 15, 32, 55],
]
assert table.report["hidden_cells"] == 6

try:
    TableSuppression([[1]]).suppress()
except UnsafeTable:
    pass
else:
    raise AssertionError("A recoverable count was released")
