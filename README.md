# TableSuppress

**Hide small counts without giving them away through the totals.**

TableSuppress helps analysts prepare statistical tables for publication in [Python](https://github.com/ThomasHepworth/table_suppression/blob/main/API.md) and [R](https://github.com/ThomasHepworth/table_suppression/blob/main/R_API.md). Both use the same Rust engine.

Suppose 15 people left a team for three different reasons. You replace the smallest count with `[c]` for confidential. Can a reader still work it out?

| Central team | A | B | C | Total |
|---|---:|---:|---:|---:|
| Original counts | 2 | 9 | 4 | 15 |
| Hide counts of 2 or fewer | [c] | 9 | 4 | 15 |
| TableSuppress | [c] | [c] | 4 | 15 |

In the middle row, **15 − 9 − 4 = 2**. In the last row, A and B could be 2 and 9 or 1 and 10. The full example below shows how that works across the table.

![Three small counts are hidden. The totals reveal them, so TableSuppress hides three more counts and checks the result.](https://raw.githubusercontent.com/ThomasHepworth/table_suppression/main/examples/suppression.gif)

[Download the step-by-step example](https://raw.githubusercontent.com/ThomasHepworth/table_suppression/main/examples/suppression.html) and open it in your browser to pause or step backwards.

## Why use TableSuppress?

- **Keep useful figures visible.** The engine looks for the fewest hidden cells. If two choices hide the same number, it prefers the smaller hidden sum. Remaining ties follow the input order, row by row.
- **Check what a reader could deduce.** By default, every hidden cell must have at least two possible values. The check accounts for the totals and the way the software chose which cells to hide.
- **Know when to stop.** If the engine cannot verify the result, it withholds the whole table and raises an error.

In a [benchmark based on MoJ workforce statistics](https://github.com/ThomasHepworth/table_suppression/blob/main/benchmarks/README.md), TableSuppress verified **1,984 of 2,000 synthetic tables** and held 16 for review. We tested each table separately. Of 100 batches of 20, 84 completed without a referral.

## Try it

Start with non-negative whole counts. Leave out totals, subtotals and percentages. Here the rows represent North, Central and South. The columns are three mutually exclusive reasons for leaving.

### Python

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

Both examples return the same counts. The R data frame also keeps the labels shown here.

| Team | A | B | C | Total |
|---|---:|---:|---:|---:|
| North | [c] | [c] | 25 | 31 |
| Central | [c] | [c] | 4 | 15 |
| South | [c] | [c] | 3 | 9 |
| Total | 8 | 15 | 32 | 55 |

Three counts meet the threshold (**primary suppression**). TableSuppress hides three more (**secondary suppression**). Each row needs at least two gaps, so six is the fewest possible here.

To see why the totals still leave room for different answers, change North’s first two counts from `5, 1` to `6, 0` and Central’s from `2, 9` to `1, 10`. Run the example again. Every visible count, every total and every gap stays the same.

## Choose your rules

Use the threshold and protection level in your team’s publication policy.

| Setting | Default | Meaning |
|---|---|---|
| `threshold` | `2` | Hide counts up to and including this value. |
| `suppress_zero` | Yes | Include zeros in the threshold rule. |
| `known_totals` | `"both"` | Assume readers already know row and column totals, even if you omit them. |
| `add_totals` | `"none"` | Choose which totals to display. The engine checks any totals it adds. |
| `min_values` | `2` | Require at least this many distinct possible values for every hidden count. |

Both totals settings accept `"row"`, `"column"`, `"both"` or `"none"`. Only add counts that belong together. For example, adding monthly staff snapshots can count the same person repeatedly.

Python accepts lists, pandas, Polars and DuckDB. R accepts matrices, data frames, lists, Polars and DuckDB-backed tables. By default, hidden counts become missing values. A string marker such as `"[c]"` turns the counts and totals into text.

## Before you publish

**Standard suppression checks one table at a time.** If one table reports 5 people across A, B and C and another reports 3 across B and C, readers can work out that A contains 2. Review related tables, subtotals and earlier releases together. The [experimental linked-table checker](https://github.com/ThomasHepworth/table_suppression/blob/main/docs/linked.md) covers small grids with explicit shared counts.

Keep original data, primary-only previews and diagnostic reports private. Displaying the Python `table` object shows the original counts. If a check reaches its search limit, hold the table for review.

[Python formats and errors](https://github.com/ThomasHepworth/table_suppression/blob/main/API.md) · [R functions and policies](https://github.com/ThomasHepworth/table_suppression/blob/main/R_API.md)

## Development

[Contributing](https://github.com/ThomasHepworth/table_suppression/blob/main/CONTRIBUTING.md) · [Roadmap](https://github.com/ThomasHepworth/table_suppression/blob/main/ROADMAP.md) · [Security](https://github.com/ThomasHepworth/table_suppression/blob/main/SECURITY.md) · [Changelog](https://github.com/ThomasHepworth/table_suppression/blob/main/CHANGELOG.md)

See [testing and releases](https://github.com/ThomasHepworth/table_suppression/blob/main/docs/releases.md) for the R checks, expensive tests and release builds. Run these checks from a local checkout.

```sh
uv sync --locked --all-extras --no-editable
uv run --no-sync pytest
rustc --edition 2021 -D warnings -O --test engine/lib.rs -o engine_tests
./engine_tests --include-ignored
```
