# TableSuppress for Python

Hide small counts in a table and check what a reader could work out from the totals.

```python
from table_suppress import TableSuppression

counts = [[5, 1, 25], [2, 9, 4], [1, 5, 3]]
table = TableSuppression(counts, threshold=2, add_totals="both")
public = table.suppress(placeholder="[c]")
print(public)
```

In the middle row, hiding only the 2 would leave 15 − 9 − 4 = 2. The package hides the 9 as well and checks the remaining gaps against both sets of totals.

You can also pass a pandas or Polars DataFrame or a DuckDB relation. See the [Python API](https://github.com/ThomasHepworth/table_suppression/blob/main/docs/python.md) for settings and limits.
