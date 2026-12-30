# TableSuppress

`tablesuppress` applies primary and secondary suppression to tables of counts in [Python](https://github.com/ThomasHepworth/table_suppression/blob/main/API.md) and [R](https://github.com/ThomasHepworth/table_suppression/blob/main/R_API.md). You can suppress across rows, down columns or both. The two packages use the same Rust code.

## How does it work?

Say we want to publish the number of people who left each team, broken down by reason (A, B or C). Our rule is to suppress counts of 2 or fewer, so we replace them with `[c]`.

| Team | A | B | C | Total |
|---|---:|---:|---:|---:|
| North | 5 | [c] | 25 | 31 |
| Central | [c] | 9 | 4 | 15 |
| South | [c] | 5 | 3 | 9 |
| Total | 8 | 15 | 32 | 55 |

That's the **primary suppression** done. We can still work out all three missing figures, though. Take Central, for example. We know 15 people left, so the figure for A must be 15 − 9 − 4 = 2.

We need to suppress at least one more figure in each row. This is **secondary suppression**.

If you're doing this by hand, you might pick the 4 in Central as it's smaller than the 9. That works for the row, but now there's only one missing figure in column C. We're back where we started (32 − 25 − 3 = 4).

The package picks the **9**. We need a second suppression in column B anyway, as we've already suppressed the 1 for North.

![Three small counts are hidden. The totals reveal them, so TableSuppress hides three more counts and checks the result.](https://raw.githubusercontent.com/ThomasHepworth/table_suppression/main/examples/suppression.gif)

[Download the step-by-step example](https://raw.githubusercontent.com/ThomasHepworth/table_suppression/main/examples/suppression.html) and open it in your browser to pause or step backwards.

## Using the package

Pass in a table of non-negative whole numbers. Leave out totals, subtotals and percentages. Both examples apply primary and secondary suppression in one go and add the totals back in.

### Python

You can pass in a list of rows, a pandas or Polars DataFrame, or a DuckDB relation.

Use Python 3.10 or later. Installing from source requires Rust 1.70 or later and a linker.

```sh
python -m pip install "git+https://github.com/ThomasHepworth/table_suppression.git@main"
```

```python
from tablesuppress import TableSuppression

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

You can use a matrix, data frame, list of rows, Polars data frame or DuckDB-backed table.

Use R 4.1 or later with Rust 1.70 or later, GNU make and the [R build tools](https://github.com/ThomasHepworth/table_suppression/blob/main/R_API.md#install). Install once with `remotes::install_github("ThomasHepworth/table_suppression")`.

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

Both examples give the same figures. The R data frame also retains the row and column names.

| Team | A | B | C | Total |
|---|---:|---:|---:|---:|
| North | [c] | [c] | 25 | 31 |
| Central | [c] | [c] | 4 | 15 |
| South | [c] | [c] | 3 | 9 |
| Total | 8 | 15 | 32 | 55 |

We've suppressed six cells, two in each row. Any fewer and we'd be able to work out at least one of the missing figures.

We could only include Central's 4 in those six by suppressing North's 25 as well. The six figures would then add up to 38. The ones we've suppressed here add up to 23.

Try changing the first two figures in North from `5, 1` to `6, 0` and the first two in Central from `2, 9` to `1, 10`. Run the code again and you'll get exactly the same table, right down to the positions of the suppressed cells.

## Suppression rules

By default, a reader must be left with at least two possible values for each suppressed count, even if they know the totals and how the package chooses which cells to suppress.

The package minimises the number of suppressed cells first, then the sum of the figures in those cells. If there's still a tie, it uses the order of the cells, reading left to right, row by row.

If the package can't verify a result, it raises an error and returns no table.

| Setting | Default | Meaning |
|---|---|---|
| `threshold` | `2` | Hide counts up to and including this value. |
| `suppress_zero` | Yes | Include zeros in the threshold rule. |
| `known_totals` | `"both"` | Assume readers already know row and column totals, even if you omit them. |
| `add_totals` | `"none"` | Choose which totals to display. The engine checks any totals it adds. |
| `min_values` | `2` | Require at least this many distinct possible values for every hidden count. |

Both totals settings accept `"row"`, `"column"`, `"both"` or `"none"`.

You might already have published the number of leavers by team for the same period. If those are the only totals readers know, use `known_totals="row"`. Leave `add_totals="none"` if you don't want to print them again.

By default, suppressed values are missing (`None` in a Python list or `NA` in R). Setting `placeholder="[c]"` converts all the counts and totals to text.

## Before you publish

Check that it makes sense to add the counts together. Summing monthly staff headcounts, for instance, can count the same person several times.

Both examples check one table at a time. Check related tables and earlier releases together. If one table gives a total of 5 for A, B and C and another gives 3 for B and C, anyone with both tables can work out that A is 2.

There's [experimental support for linked tables](https://github.com/ThomasHepworth/table_suppression/blob/main/docs/linked.md) for small examples where you can identify the shared counts.

Keep the original data, primary-only previews and diagnostic reports private. In Python, printing `table` displays the original counts. Print `public` to see the suppressed table.

## Development

We [tested the package on 2,000 synthetic tables](https://github.com/ThomasHepworth/table_suppression/blob/main/benchmarks/README.md) based on MoJ workforce statistics. It verified 1,984 tables individually and reached its search limit on the remaining 16. In 84 of the 100 batches, all 20 tables passed.

[Contributing](https://github.com/ThomasHepworth/table_suppression/blob/main/CONTRIBUTING.md) · [Roadmap](https://github.com/ThomasHepworth/table_suppression/blob/main/ROADMAP.md) · [Security](https://github.com/ThomasHepworth/table_suppression/blob/main/SECURITY.md) · [Changelog](https://github.com/ThomasHepworth/table_suppression/blob/main/CHANGELOG.md)

See [testing and releases](https://github.com/ThomasHepworth/table_suppression/blob/main/docs/releases.md) for the R checks, expensive tests and release builds. Run these checks from a local checkout.

```sh
uv sync --locked --all-extras --no-editable
uv run --no-sync pytest
rustc --edition 2021 -D warnings -O --test engine/lib.rs -o engine_tests
./engine_tests --include-ignored
```
