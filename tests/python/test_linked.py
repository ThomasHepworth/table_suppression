"""Independent observer groups for small linked releases."""
from collections import defaultdict
from itertools import product

import pytest
from table_suppress import SearchLimitReached, SuppressionPolicy, TableSuppression, UnsafeTable
from table_suppress.experimental import LinkedTables

ROWS = SuppressionPolicy(known_totals="row")
LINKS = [[[1, 2, 3]], [[1, 2, 4]]]


def test_subtracting_two_individually_verified_totals_fixes_a_count():
    tables = [[[2, 1, 2]], [[1, 2]]]
    policy = SuppressionPolicy(known_totals="row", add_totals="row")
    assert [TableSuppression(x, policy=policy).suppress() for x in tables] == [
        [[None, None, None, 5]], [[None, None, 3]]
    ]
    with pytest.raises(UnsafeTable) as error:
        LinkedTables(tables, links=[[[1, 2, 3]], [[2, 3]]], policy=policy).suppress()
    assert type(error.value) is UnsafeTable


def test_costs_count_every_displayed_gap_then_each_occurrence_in_the_sum():
    def suppress(x):
        return LinkedTables([[[1, 6, 4]], [[1, 6, x]]], links=LINKS, policy=ROWS).suppress()
    # Hiding the common 6 twice costs 12. Hiding 4 and 7 costs only 11.
    assert suppress(7) == [[[None, 6, None]], [[None, 6, None]]]
    # At a tie, the earlier position wins.
    assert suppress(8) == [[[None, None, 4]], [[None, None, 8]]]
    # The 6 is cheaper but would require gaps in the other table.
    pair = LinkedTables([[[1, 6, 7]], [[6, 7, 4]]],
                        links=[[[1, 2, 3]], [[2, 4, 5]]], policy=ROWS)
    assert pair.suppress() == [[[None, 6, None]], [[6, 7, 4]]]


def test_column_order_total_rendering_and_snapshot():
    tables = [[[1], [5]], [[1], [7]]]
    links = [[[100], [9]], [[100], [2]]]
    p = SuppressionPolicy(known_totals="none", add_totals="column", placeholder="[c]")
    group = LinkedTables(tables, links=links, policy=p)
    tables[0][0][0] = 4
    links[1][0][0] = 9
    assert group.suppress() == [[["[c]"], ["[c]"], ["6"]], [["[c]"], ["[c]"], ["8"]]]


def test_fail_closed():
    with pytest.raises(SearchLimitReached):
        LinkedTables([[[1, 10**6]], [[1, 10**6]]],
                     links=[[[1, 2]], [[1, 3]]], policy=ROWS).suppress()
    for links in ([[[1, 1]], [[1, 3]]], [[[1, 2]], [[1, 2]]], [[[1, 2]], [[3, 4]]],
                  [[[1, 2]], [[1]]], [[[0, 2]], [[0, 3]]]):
        with pytest.raises(ValueError):
            LinkedTables([[[1, 5]], [[1, 7]]], links=links, policy=ROWS)
    with pytest.raises(ValueError):
        LinkedTables([[[1, 5]], [[1, 7]]], links=[[[1, 2]], [[1, 3]]],
                     policy=SuppressionPolicy(known_totals="none")).suppress()


def reference(total_a, total_b, policy):
    # Enumerate released tuples, keeping every occurrence. An observer
    # partitions inputs by what was actually printed, then removes all
    # inputs assigned to earlier verified releases.
    groups = defaultdict(list)
    unassigned = set()
    best = {}
    for a in range(min(total_a, total_b) + 1):
        for b in range(min(total_a, total_b) + 1 - a):
            raw = (a, b, total_a - a - b, b, total_b - a - b, a)
            unassigned.add(raw)
            for show in product((False, True), repeat=4):
                public = tuple(v if show[j] else None for j, v in zip((0, 1, 2, 1, 3, 0), raw))
                if any(v is not None and v <= policy.threshold and (v or policy.suppress_zero)
                       for v in public):
                    continue
                groups[public].append(raw)

    def rank(public):
        hidden = tuple(j for j, v in enumerate(public) if v is None)
        return len(hidden), total_a + total_b - sum(v or 0 for v in public), hidden

    for public in sorted(groups, key=rank):
        possible = unassigned.intersection(groups[public])
        if all(len({row[j] for row in possible}) >= policy.min_values
               for j, v in enumerate(public) if v is None):
            for raw in possible:
                best[raw] = public
            unassigned.difference_update(possible)
    best.update(dict.fromkeys(unassigned))
    return best


@pytest.mark.expensive
def test_exhaustive_linked_observer():
    for zero, minimum in product((False, True), (2, 3)):
        p = SuppressionPolicy(known_totals="row", suppress_zero=zero, min_values=minimum)
        for first, second in product(range(8), repeat=2):
            for raw, wanted in reference(first, second, p).items():
                group = LinkedTables([[raw[:3]], [raw[3:]]],
                                     links=[[[7, 3, 2]], [[3, 19, 7]]], policy=p)
                try:
                    a, b = group.suppress()
                    result = tuple(a[0] + b[0])
                except SearchLimitReached:
                    raise
                except UnsafeTable:
                    result = None
                assert result == wanted, (raw, p)
