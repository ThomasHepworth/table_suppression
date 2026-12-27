# TableSuppress

Hide small counts in a statistical table and check whether readers could work them out from the totals.

![Hiding three small counts still leaves Central’s missing count easy to calculate (15 − 9 − 4 = 2). Hiding three more cells lets all six counts vary while the totals stay the same.](examples/suppression.gif)

[Download the interactive walkthrough](https://raw.githubusercontent.com/ThomasHepworth/table_suppression/main/examples/suppression.html) and open it in a browser to pause, go back or step through each decision.

## Why use this library?

- **Keep more of the table.** Hide as few cells as possible. When two options hide the same number, choose the smaller sum.
- **Check the whole table.** A reader can combine several rows and columns to recover a missing count.
- **Use your own tools.** Pass in a list of rows or a pandas DataFrame and get the same kind of object back.

## What does TableSuppress do?

Suppose a row contains 2, 9 and 4, and the total is 15. Hiding the 2 leaves a simple calculation for the reader. They can subtract 9 and 4 from 15.

TableSuppress hides small counts first (primary suppression). It then finds other cells to hide (secondary suppression). It checks whether different underlying counts could produce the same published table, even if a reader knows how the cells were chosen.

This is an **alpha for single count tables**. It checks only the information you declare. It cannot account for other publications, linked tables or outside knowledge. Review disclosure risk before publishing.

## Installation

Building from source requires Python 3.10+, Rust 1.70+ and a linker. The Rust library is bundled in the built wheel.

```sh
git clone --branch main https://github.com/ThomasHepworth/table_suppression.git
cd table_suppression
python -m pip install .
```

For pandas support use `python -m pip install ".[pandas]"`.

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

By default the result uses `None` or pandas nullable integers. A negative integer such as `-1` keeps the output numeric. A string marker turns all counts and totals into strings.

```python
# Private preview only. A reader may still recover the small counts.
preview = table.suppress(suppression="primary", threshold=5)

# Overrides apply to one call. The threshold is back to 2.
public = table.suppress()
```

`table.table` returns a copy of the original. **Displaying the object shows private data.** Keep previews and `table.report` out of shared logs. See the [Python API and limits](API.md) for selection, verification and refusals.

## Development

From the checkout, install the package and run both test suites.

```sh
python -m pip install ".[pandas]"
python -m unittest discover -s tests
rustc --edition 2021 -O --test engine/lib.rs -o engine_tests
./engine_tests --nocapture
```

The Rust tests compare the engine with an independent search over small tables. The Python tests exercise the installed package and the example.
