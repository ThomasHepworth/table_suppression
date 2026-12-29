# TableSuppress

Hide small counts in a statistical table and check whether readers could work them out from the totals.

![With one count hidden in Central, 15 − 9 − 4 reveals the 2. After a second count is hidden in each row, Central could be 2 + 9 + 4 or 1 + 10 + 4. Both total 15.](examples/suppression.gif)

[Download the interactive walkthrough](https://raw.githubusercontent.com/ThomasHepworth/table_suppression/main/examples/suppression.html) and open it in a browser to pause, go back or step through each decision.

## Why use this library?

- **Keep more of the table.** Hide as few cells as possible. When two options hide the same number, choose the smaller sum.
- **Check the whole table.** A reader can combine several rows and columns to recover a missing count.
- **Use your own tools.** Work with Python lists, pandas, Polars or DuckDB. Keep the input format or choose another for the result.

## What does TableSuppress do?

Suppose a row contains 2, 9 and 4, and the total is 15. Hiding the 2 leaves a simple calculation for the reader. They can subtract 9 and 4 from 15.

TableSuppress hides small counts first (primary suppression). It then finds other cells to hide (secondary suppression). It checks whether different underlying counts could produce the same published table, even if a reader knows how the cells were chosen.

This is an **alpha for single count tables**. It checks only the information you declare. It cannot account for other publications, linked tables or outside knowledge. Review disclosure risk before publishing.

## How large a table can I check?

Table size is only part of the problem. A reader who knows both row and column totals can combine them, which can make even small tables hard to verify. TableSuppress withholds the whole result if it cannot finish the check.

The [workforce benchmark](benchmarks/README.md) shows how often a batch of 20 tables completes, how long it takes and which cases need review.

## Installation

Building from source requires Python 3.10+, Rust 1.70+ and a linker. The Rust library is bundled in the built wheel.

```sh
git clone --branch main https://github.com/ThomasHepworth/table_suppression.git
cd table_suppression
python -m pip install .
```

Lists work with the base install. Install only the extras you need, for example `python -m pip install ".[duckdb,polars]"` or `python -m pip install ".[pandas]"`.

## Inputs

Supply non-negative integer counts, without totals or subtotals. The default threshold includes 0, 1 and 2. Set `suppress_zero=False` to exclude zero from the primary rule.

- `known_totals` describes totals a reader already knows. It defaults to `"both"`.
- `add_totals` chooses totals to show. It defaults to `"none"`.

Both accept `"row"`, `"column"`, `"both"` or `"none"`. A row total goes on the right. A column total goes at the bottom. Added totals are always checked. Only add counts that belong together.

## Example

```python
from tablesuppress import TableSuppression

counts = [
    [5, 1, 25],
    [2, 9,  4],
    [1, 5,  3],
]

table = TableSuppression(counts, threshold=2, add_totals="both")
public = table.suppress(placeholder="[c]")
```

| | A | B | C | Total |
|---|---:|---:|---:|---:|
| North   | [c] | [c] | 25 | 31 |
| Central | [c] | [c] | 4  | 15 |
| South   | [c] | [c] | 3  | 9  |
| Total   | 8   | 15  | 32 | 55 |

Here `[c]` means confidential. Each row needs at least two gaps. The six hidden counts add up to 23. Hiding seven cells could lower the sum to 21, but would remove one more figure.

By default hidden counts are missing values (`None`, `<NA>` or null). A negative integer such as `-1` keeps the output numeric. A string marker turns all counts and totals into strings.

```python
# Private preview only. A reader may still recover the small counts.
preview = table.suppress(suppression="primary", threshold=5)

# Overrides apply to one call. The threshold is back to 2.
public = table.suppress()
```

`table.table` returns a copy of the original. **Displaying the object shows private data.** Keep previews and `table.report` out of shared logs. See the [Python API and limits](API.md) for selection, verification and refusals.

## Choose the output format

By default, `suppress()` returns the same kind of table you put in. Set `output` for one call to get a different format.

```python
import duckdb
from tablesuppress import TableSuppression

counts = duckdb.sql("""
    SELECT a, b, c FROM (VALUES
        (1, 5, 1, 25), (2, 2, 9, 4), (3, 1, 5, 3)
    ) AS t(id, a, b, c) ORDER BY id
""")
table = TableSuppression(counts)
public = table.suppress()                 # DuckDB relation
frame = table.suppress(output="polars")   # Polars DataFrame
```

You can also request `output="pandas"` or `output="list"`. Use `count_columns` to select counts in order. Unselected columns stay private. A pandas index is kept only for pandas output.

## Development

From the checkout, install the package and run both test suites.

```sh
python -m pip install ".[pandas,polars,duckdb]"
python -m unittest discover -s tests
rustc --edition 2021 -O --test engine/lib.rs -o engine_tests
./engine_tests --nocapture
```

The [Rust grid tests](tests/grids.rs) show each input alongside its expected result. `X` marks a hidden count. The workforce examples use synthetic counts inspired by tables 8a, 14b and 14c of the [December 2025 HMPPS workforce statistics](https://www.gov.uk/government/statistics/hm-prison-probation-service-workforce-quarterly-december-2025).

Run `./engine_tests grids::` for the focused cases or `./engine_tests grids::tertiary` for the inference checks. The full suite also compares the engine with an independent search over small tables.

The Python tests cover all input and output formats. [Shared test cases](tests/suppression_cases.json) give the expected results and refusals for other language bindings.
