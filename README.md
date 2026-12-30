# TableSuppress

TableSuppress hides small counts in a table. If a reader could work out a hidden count from the totals, it hides other counts too. Python and R use the same Rust code to choose which cells to suppress.

![Counts of 2 or less are replaced with the suppression marker. The row total still reveals Central’s 2. Suppressing three more counts leaves at least two possible values for each hidden count.](https://raw.githubusercontent.com/ThomasHepworth/table_suppression/main/docs/assets/suppression.gif)

## Quick install

Both packages are in development. These commands will work after the first releases on PyPI and CRAN.

| Python | R |
|---|---|
| `pip install table_suppress` | `install.packages("tablesuppress")` |

## Using the package

Pass in a table of non-negative whole numbers, without totals, subtotals or percentages. Both examples add row and column totals to the result.

### Python

Use a list of rows, a pandas or Polars DataFrame, or a DuckDB relation.

```python
from table_suppress import TableSuppression

counts = [
    [5, 1, 25],
    [2, 9,  4],
    [1, 5,  3],
]

table = TableSuppression(counts, threshold=2, add_totals="both")
public = table.suppress(placeholder="[c]")
print(public)
```

### R

Use a matrix, data frame, list of rows, Polars data frame or DuckDB-backed table.

```r
library(tablesuppress)

counts <- data.frame(
  A = c(5, 2, 1),
  B = c(1, 9, 5),
  C = c(25, 4, 3),
  row.names = c("North", "Central", "South")
)

public <- suppress_table(counts, threshold = 2, add_totals = "both", placeholder = "[c]")
print(public)
```

### Result

| Team | A | B | C | Total |
|---|---:|---:|---:|---:|
| North | [c] | [c] | 25 | 31 |
| Central | [c] | [c] | 4 | 15 |
| South | [c] | [c] | 3 | 9 |
| Total | 8 | 15 | 32 | 55 |

For UK guidance, see [cell suppression in statistical tables](https://analysisfunction.civilservice.gov.uk/policy-store/sdc-for-tables-produced-from-administrative-data/#panel-cell-suppression) and [The National Archives’ redaction toolkit (PDF)](https://cdn.nationalarchives.gov.uk/documents/information-management/redaction_toolkit.pdf).

## Suppression rules

Choose the threshold and minimum number of possible values to suit your publication’s disclosure policy.

| Setting | Default | Meaning |
|---|---|---|
| `threshold` | `2` | Hide counts up to and including this value. |
| `suppress_zero` | Yes | Include zeros in the threshold rule. |
| `known_totals` | `"both"` | Assume readers already know row and column totals, even if you omit them. |
| `add_totals` | `"none"` | Choose which totals to display. The engine checks any totals it adds. |
| `min_values` | `2` | Require at least this many possible values for each hidden count, given the totals and how the cells were chosen. |
| `placeholder` | Missing | Use a string such as `"[c]"` to return all counts and totals as text. |

Both totals settings accept `"row"`, `"column"`, `"both"` or `"none"`. Include totals published elsewhere in `known_totals`, even if you leave them out of the result.

The package minimises the number of suppressed cells, then the sum of their values. Ties follow the input order, row by row. If the package can't verify the result, it raises an error and returns no table.

## Before you publish

Check related tables and earlier releases together. The examples above check one table at a time. [Linked table support](docs/linked.md) is experimental.

Keep the original counts, primary-only previews and reports private. In Python, `table` shows the original counts and `public` holds the result.

[Python example](examples/suppress_tables.py) · [Python API](docs/python.md) · [R API](docs/r.md)
