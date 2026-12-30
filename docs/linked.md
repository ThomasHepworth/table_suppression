# Linked tables · experimental

Use this feature for method evaluation. The first stable release target covers individual tables. Do not approve a real linked publication on this prototype alone.

## How two individually checked tables can reveal a count

Suppose a workforce breakdown for A, B and C shows a total of 5. Another table for the same period covers B and C and shows 3. Even if all five cells are hidden, the difference reveals 2 people in A. Suppressing either table on its own cannot catch that. The joint call refuses to return either table.

Checking every pair can still miss a disclosure. Imagine three tables with two categories each.

| Table | Published row total |
|---|---:|
| A + B | 4 |
| B + C | 4 |
| C + A | 4 |

Any two totals are consistent with several answers. Add all three and each category appears twice, so A + B + C is 6. Subtract any one row and the missing category must be 2. The engine withholds all three tables. The [native tests](../tests/rust/linked.rs) check the pairs and the full collection.

## Describe the links

Give each underlying count a positive integer ID. Use the same ID whenever that exact count appears in another table. Different cells with equal values need different IDs. Supply one ID grid for each table in the same order, without totals. Each ID may appear only once per table. The engine checks the dimensions and shared values. It cannot detect a missing or mislabelled link.

In this example the first two counts are shared. Only the row totals are public.

```python
from table_suppress import SuppressionPolicy
from table_suppress.experimental import LinkedTables

tables = [[[1, 6, 4]], [[1, 6, 7]]]
links = [[[1, 2, 3]], [[1, 2, 4]]]
policy = SuppressionPolicy(known_totals="row", add_totals="row")
left, right = LinkedTables(tables, links=links, policy=policy).suppress()
assert left == [[None, 6, None, 11]]
assert right == [[None, 6, None, 14]]
```

```r
library(tablesuppress)
row_grid <- function(x) matrix(x, nrow = 1)
tables <- list(row_grid(c(1, 6, 4)), row_grid(c(1, 6, 7)))
links <- list(row_grid(1:3), row_grid(c(1, 2, 4)))
policy <- suppression_policy(known_totals = "row", add_totals = "row")
public <- suppress_linked(tables, links, policy = policy)
stopifnot(all(is.na(public[[1]][1, c(1, 3)])),
          all(is.na(public[[2]][1, c(1, 3)])),
          all(public[[1]][1, c(2, 4)] == c(6, 11)),
          all(public[[2]][1, c(2, 4)] == c(6, 14)))
```

Hiding 1 in both tables costs two gaps. Hiding 6 in both would cost another two and add 12 to the hidden sum. Hiding 4 and 7 instead adds 11 for the same two gaps. Both occurrences of 6 stay visible. Ties follow table order, then row order, then column order.

## What is verified

The shared Rust engine enumerates small non-negative integer grids consistent with every declared total and shared ID. For each proposed release, it groups possible inputs by the values and gaps readers see across all tables. It excludes inputs that would already have produced a better verified release. Every hidden ID must still have enough distinct values. Only a verified collection is returned. A missing proof never falls back to independent calls.

## Current limits

- One policy covers the collection. At least one full set of row or column totals must be declared or added for each grid.
- At least two grids must share a count. Supply at most 12 distinct IDs and 64 displayed body positions. The search also caps enumeration at 250,000 visits and the number of possible assignments times possible masks at 250,000.
- A search limit means the result is inconclusive. Keep the entire collection private. Even small inputs with large totals can reach these limits.
- IDs only express equality. Overlapping populations, subtotal relationships beyond the specified totals, earlier releases and external knowledge require separate review.
