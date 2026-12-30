# TableSuppress for R

Use `suppress_table()` with a table of non-negative whole counts. It returns a new table and leaves the input alone. It calls the same Rust engine as the [Python class](API.md). You can use either interface independently.

## Install

The R binary includes the compiled Rust engine. The package requires R 4.1 or later. Base R is sufficient for matrices, data frames and lists.

1. Run `R.version.string` and `R.version$platform` to check your R version and platform.
2. Until the first release, sign in to GitHub and open the latest successful [Package builds](https://github.com/ThomasHepworth/table_suppression/actions/workflows/build.yml) run on `main`. Download the [R artifact for your platform](docs/releases.md#choose-a-build) and unzip the outer archive once.
3. On Windows, keep the original `tablesuppress_<version>.zip` filename. On macOS and Linux, match the R series and platform in the filename, for example `_R4.6_x86_64-pc-linux-gnu`. The shorter `tablesuppress_<version>.tar.gz` is the source package.

### Windows and macOS

Run this in R and select the inner `.zip` on Windows or `.tgz` on macOS.

```r
install.packages(file.choose(), repos = NULL, type = "binary")
```

Once a matching binary is available on CRAN, you can use `install.packages("tablesuppress", type = "binary")`.

### Linux

On compatible x64 systems, run this in a terminal from the directory containing the matching Linux binary.

```sh
R CMD INSTALL tablesuppress_*_R*_x86_64-pc-linux-gnu.tar.gz
```

Prebuilt packages target specific R versions and platforms. For other configurations, [building from source](CONTRIBUTING.md#work-locally) requires Rust and the R build tools.

## Suppress a table

```r
counts <- data.frame(
  A = c(5, 2, 1),
  B = c(1, 9, 5),
  C = c(25, 4, 3),
  row.names = c("North", "Central", "South")
)

public <- counts |>
  suppress_table(threshold = 2, add_totals = "both", placeholder = "[c]")
```

| | A | B | C | Total |
|---|---:|---:|---:|---:|
| North | [c] | [c] | 25 | 31 |
| Central | [c] | [c] | 4 | 15 |
| South | [c] | [c] | 3 | 9 |
| Total | 8 | 15 | 32 | 55 |

Three counts fall at or below 2. Publishing just those three gaps would let a reader recover them by subtraction. Full suppression chooses six gaps, checks all the declared totals and tests what the choice of gaps reveals.

For a **private preview** of just the primary cells, use `suppress_table(counts, suppression = "primary")`. This warns because those counts may be recoverable. Full suppression includes all further checks automatically.

## Reuse settings

```r
rules <- suppression_policy(known_totals = "row", threshold = 2)
line <- matrix(c(1, 2, 2, 3), nrow = 1)

suppress_table(line, policy = rules)                  # NA NA NA  3
suppress_table(line, policy = rules, min_values = 3)  # NA NA NA NA
```

Only the second call requires three possible values. The policy is unchanged. Name every argument after the table. See `?suppress_table` for the full signature.

| Argument | Default | Meaning |
|---|---|---|
| `suppression` | `"full"` | Verify the release or use `"primary"` for an unchecked preview |
| `threshold` | `2` | Hide counts up to and including this value |
| `suppress_zero` | `TRUE` | Include zero in the primary rule |
| `min_values` | `2` | Require 2 to 100 possible values for each hidden cell |
| `known_totals` | `"both"` | Totals a reader knows |
| `add_totals` | `"none"` | Totals to append and always check |
| `count_columns` | `NULL` | Select all counts or supply names or one-based positions in the desired order |
| `placeholder` | `NA` | Missing value, negative whole number or text marker |
| `output` | `"same"` | Keep the input format or request a conversion |
| `return_report` | `FALSE` | Return the result and its private report together |

Both totals options accept `"none"`, `"row"`, `"column"` and `"both"`. A row total goes on the right. A column total goes at the bottom. Supply only the body of the table. Exclude subtotals, percentages and missing counts. Never add overlapping periods together.

## Choose the output

| Format | Input | Output |
|---|---|---|
| `"matrix"` | Numeric matrix or two-way `table()` | Matrix |
| `"data.frame"` | Data frame, including tibbles | Base data frame |
| `"list"` | List of rows | List of unnamed row vectors |
| `"polars"` | Eager Polars data frame | Polars data frame using `polars` |
| `"duckdb"` | DuckDB-backed table, such as a duckplyr data frame | DuckDB-backed data frame using `duckplyr` |

```r
source_data <- data.frame(internal_id = c(101, 102, 103), counts)
public <- suppress_table(source_data, count_columns = c("A", "B", "C"),
                         output = "matrix")
```

Unselected columns stay private. Matrix and data frame outputs retain public row names. A string placeholder converts the counts and totals to text. Use `NA` or a negative whole number to keep the output numeric. Numeric markers must be between `-2^53` and `-1` so R can represent them exactly.

Install the optional packages only for the formats you use. Order database results explicitly, including a unique tie-breaker. The function reads the table into memory and builds a fresh result from the masked data. It does not write to a database.

## Review the result privately

```r
check <- suppress_table(counts, return_report = TRUE)
public <- check$table
check$report$status        # "verified"
check$report$hidden_cells  # 6
```

Keep the original input, reports and previews private. Reports contain the effective settings, original dimensions and selected columns. Only the requested result is returned by default.

A failed full check raises an error and returns no table. Catch `SearchLimitReached` before its parent `UnsafeTable`. Both carry a private `report` field.

```r
review <- tryCatch(
  suppress_table(counts, return_report = TRUE),
  SearchLimitReached = function(e) list(table = NULL, report = e$report),
  UnsafeTable = function(e) list(table = NULL, report = e$report)
)
```

Keep a refused or inconclusive table out of the release. The [same limits](API.md#limits) apply in both languages. Check linked publications and outside information separately.

## Review privately

```r
x <- matrix(c(1, 7, 7), nrow = 1)
p <- suppression_policy(known_totals = "row")
review <- explain_suppression(x, policy = p)
audit <- audit_table(x, matrix(c(NA, 7, 7), nrow = 1), policy = p)
stopifnot(audit$status == "unsafe", audit$cells$maximum == 1)
```

Use the complete original and a candidate in identical position order including any requested totals. Check labels separately. Only `verified` reproduces the full decision. Keep all diagnostic values private. The [audit statuses and bounds](API.md#reuse-settings-and-review-a-proposed-table) apply to both languages.

See [experimental linked tables](docs/linked.md) to evaluate a collection with explicitly shared counts.
