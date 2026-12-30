# Python API

## Install

Use Python 3.10 or later. The wheel includes the compiled Rust engine and has no required third-party Python dependencies.

Until the first release, sign in to GitHub and open the latest successful [Package builds](https://github.com/ThomasHepworth/table_suppression/actions/workflows/build.yml) run on `main`. Download the [Python artifact for your platform](docs/releases.md#choose-a-build) and unzip it. From the folder containing the wheel, run

```sh
python -m pip install --pre --no-index --find-links=. --only-binary=:all: tablesuppress
```

After the first PyPI release, use `python -m pip install tablesuppress`. For a uv project, use `uv add tablesuppress`.

We build wheels for Windows x64, macOS on Intel and Apple Silicon, and Linux x64 and ARM64 with compatible glibc. If no wheel matches your system, pip stops. [Building from source](CONTRIBUTING.md#work-locally) requires Rust.

## TableSuppression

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
    policy=None,
)
```

The constructor copies the input. These defaults apply without a policy. When you supply a `SuppressionPolicy`, only explicitly supplied settings override it. Supply a non-empty rectangular sequence of rows, a pandas or Polars DataFrame, or a DuckDB relation. Counts must be whole numbers from 0 to 2,147,483,647. Missing counts, existing redactions and fractional counts are unsupported. Exclude subtotals and percentages. Never sum overlapping periods. The library cannot detect these from the numbers alone.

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

Call `table.suppress()` for the full check. Override individual policy settings by keyword for one call. Select the data, columns and policy object when constructing the table. Omitting a setting inherits it. Passing `placeholder=None` explicitly restores native missing values. Select the policy before inspecting private results.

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

The input limit is one million selected cells. Whether the engine can verify a release depends on the counts and known totals. A table with no primary cells needs no complementary search.

- With row totals alone, a table above 64 cells is treated as independent rows. Column totals alone work the same way down each column. A line with up to 64 cells can use the full search. A longer line needs a direct proof that each primary can vary enough while keeping the same hidden sum and all gaps primary.
- With both totals known, the engine always checks the grid jointly. It first looks for rows or columns with one primary or a hidden sum of zero. Each needs another gap. It tries the cheapest combination that could attain the resulting lower bound and checks that enough alternative inputs would choose the same gaps. This proof has a separate limit on graph size and repeated flow checks.
- If that joint proof fails, grids of up to 64 cells can use the full search. Larger grids raise `SearchLimitReached`. No partial grid is returned.

For example, if a column has three hidden counts totalling 4, the splits (2, 1, 1), (1, 2, 1) and (1, 1, 2) keep all three counts within the default primary rule. This proves two possible values per gap if only that column total is known. Row totals could rule out those splits.

The engine orders patterns by hidden cell count, hidden sum and then original row-major positions. It uses integer flow to test feasible changes. It checks alternative inputs against the same selection rule, excluding inputs that would have produced an earlier verified pattern. A failed pattern can lead to another of the same size or a larger one.

For the first candidate, the engine can use spare planning time to check a set of alternative tables directly. Each must preserve every declared total, vary every hidden count and choose the same pattern first. If this cannot establish enough alternatives, the engine runs the full check with its original budget.

The full search can be exponential. The limits count operations and levels of recursion. There is no elapsed-time cutoff. They include 64 candidates per selection, a million work units per planning or full verification call, a bounded cache and a recursion cap.

Handle `UnsafeTable` by withholding the result. Its subtype `SearchLimitReached` means the search was inconclusive. Invalid inputs raise `ValueError` or `TypeError`. Do not automatically retry with weaker settings.

The checks concern individual cells. They do not cover linked releases, extra subtotal equations, structural zeros, known contributors, inferred attributes or the probability of a guess. No file handling is included.

## Reuse settings and review a proposed table

```python
from tablesuppress import SuppressionPolicy, TableSuppression

policy = SuppressionPolicy(threshold=2, known_totals="row")
table = TableSuppression([[1, 7, 7]], policy=policy)
public = table.suppress()
decision = table.explain()
check = table.audit([[None, 7, 7]])
assert check["status"] == "unsafe"
assert check["cells"][0]["minimum"] == check["cells"][0]["maximum"] == 1
```

A policy is immutable. Constructor keywords override it for one object. Suppression keywords apply only to that call. The private explanation includes the effective policy, counts of primary and additional gaps and the sum of the hidden counts. After a verified call, `table.walkthrough()` returns a private, offline HTML string showing the actual counts, the primary gaps, the additional gaps and the final pattern. It uses numbered rows and columns and a uniform [c] marker. It embeds original values even on the final slide. Never publish it.

`table.audit(candidate, placeholder=...)` requires the original, the same selected row and column order and exactly the totals requested by the constructor. It checks values by position. Verify labels separately. Use the constructor policy of the release being reviewed, including any one-off overrides. An audit leaves the last suppression unchanged.

The private result lists one-based positions, exposed sensitive values by position and arithmetic minimum and maximum counts. These endpoints use only non-negative 32-bit integer counts, visible values and declared totals. They ignore the choice of gaps. Only `verified` means the full engine reproduced the proposed pattern.

| Status | Action |
|---|---|
| verified | Review the scope and related publications before release. |
| unsafe | A primary is visible or the arithmetic range is too narrow. Withhold. |
| arithmetic_only | The counts vary enough arithmetically but the engine chose different gaps. Withhold. |
| unverified | The engine refused. Withhold. |
| limit | Selection was inconclusive. Withhold. |

An invalid shape or changed value raises an error. Joint arithmetic audits with more than 2,048 gaps or more than four million gap–vertex pairs raise `SearchLimitReached` without partial output. Do not infer another publisher’s original counts from this tool.

See [experimental linked tables](docs/linked.md) to evaluate a collection with explicitly shared counts.
