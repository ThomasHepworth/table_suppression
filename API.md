# Python API

```python
TableSuppression(
    table, *,
    threshold=2,
    suppress_zero=True,
    min_values=2,
    known_totals="both",
    add_totals="none",
    count_columns=None,
    placeholder=None,
)
```

The constructor copies the input. Supply a non-empty rectangular sequence of rows, a pandas or Polars DataFrame, or a DuckDB relation. Counts must be whole numbers from 0 to 2,147,483,647. Missing counts, existing redactions and fractional counts are unsupported. Exclude subtotals, percentages and overlapping periods. The library cannot detect these from the numbers alone.

For pandas, use a unique, single-level index containing only public labels. Select fields by name with `count_columns`. For lists, use zero-based positions. The selection defines the entire table and its totals. Unselected columns are excluded from the output. Account for any related information published elsewhere separately.

## Table formats

`table.suppress(output="same")` keeps the input format. The choice applies to one call. Any supported input can produce any of these outputs.

| `output` | Return type | Default count type | Optional extra |
|---|---|---|---|
| `"list"` | List of rows | Python integers and `None` | None |
| `"pandas"` | pandas DataFrame | Nullable `Int64` | `pandas` |
| `"polars"` | Polars DataFrame | Nullable `Int64` | `polars` |
| `"duckdb"` | DuckDBPyRelation | `BIGINT` with `NULL` | `duckdb` |

A string placeholder converts every count and total to text. A negative integer keeps numeric output. The selected columns keep their order. List input gets names such as `column_0` based on the original positions when converted to a named table. Polars and DuckDB require distinct string names after conversion. DuckDB also ignores case when comparing names.

Only pandas-to-pandas output carries the original index. List output has no labels. Column totals are always the last row, labelled `Total` in pandas. Row totals are always the last column, named `Total` in named outputs.

Pass an eager Polars frame or call `.collect()` first. For DuckDB, pass a relation from `con.sql(...)` or `con.table(...)`. Use an explicit order with a unique tie-breaker for reproducible results. The constructor reads the relation into memory once, including unselected fields for the private `.table` property. Select only the fields you need upstream. The returned relation is built on DuckDB’s default connection from the result rows alone. No table is written to your database.

## Run suppression

Call `table.suppress()` for the full check. Override any constructor setting except the data and column selection by keyword for one call. Omitting a setting inherits it. Passing `placeholder=None` explicitly restores native missing values. Select the policy before inspecting private results.

`suppression="primary"` issues a `PrimaryOnlyWarning` and returns an unchecked preview. The default `"full"` considers the declared and requested totals together. A requested total that is itself sensitive blocks a full release.

`min_values=2` requires at least two distinct feasible integers for every hidden cell. Increase this setting up to 100 for stronger protection. For example, if only the row total is known, the final 3 below must also be hidden when three alternatives are required.

```python
from tablesuppress import TableSuppression

t = TableSuppression([[1, 2, 2, 3]], known_totals="row")
assert t.suppress() == [[None, None, None, 3]]
assert t.suppress(min_values=3) == [[None, None, None, None]]
```

When both totals settings are `"none"`, the model assumes there are no public equations. It checks how many values the primary rule permits. Use this only if even the grand total is unknown.

## Inspect privately

| Property | Meaning |
|---|---|
| `.table` | Copy of the full original, including any unselected columns |
| `.shape` | Input dimensions |
| `.count_columns` | Selected fields in order |
| `.policy` | Read-only constructor defaults |
| `.suppressed` | Copy of the latest successful full output in the chosen format |
| `.report` | Private status and effective settings for the latest attempt |

A preview or a failed suppression clears the previous result. Reading an unavailable result raises `NoVerifiedResult`. The original remains visible in text and notebook representations.

## Limits

For tables with known totals and sensitive cells, this initial build supports up to 64 body cells. It will not silently switch to an approximate solution. The general input limit is one million selected cells. Public margins with no sensitive counts need no complementary search.

The engine orders patterns by hidden cell count, hidden sum and then original row-major positions. It uses integer flow to test feasible changes. It checks alternative inputs against the same selection rule, excluding inputs that would have produced an earlier verified pattern. A failed pattern can lead to another of the same size or a larger one.

For the first candidate, the engine can use spare planning time to check a set of alternative tables directly. Each must preserve every declared total, vary every hidden count and choose the same pattern first. If this cannot establish enough alternatives, the engine runs the full check with its original budget.

The search can be exponential. Limits include 64 candidates per selection, a million work units per planning or full verification call, a bounded cache and a recursion cap.

Handle `UnsafeTable` by withholding the result. Its subtype `SearchLimitReached` means the search was inconclusive. Invalid inputs raise `ValueError` or `TypeError`. Do not automatically retry with weaker settings.

The checks concern individual cells. They do not cover linked releases, extra subtotal equations, structural zeros, known contributors, inferred attributes or the probability of a guess. No file handling is included.
