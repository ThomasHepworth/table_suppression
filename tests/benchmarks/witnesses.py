"""Construct alternative synthetic releases by unit transfers along cycles."""

import json
from collections import deque
from pathlib import Path

from table_suppress import TableSuppression, UnsafeTable


def totals(rows):
    return [*map(sum, rows), *map(sum, zip(*rows))]


def alternatives(case):
    rows = case["rows"]
    policy = case["policy"]
    assert policy["known_totals"] == "both"
    public = TableSuppression(rows, **policy).suppress()
    gaps = {(i, j) for i, row in enumerate(public) for j, v in enumerate(row) if v is None}
    pending = gaps.copy()
    n = len(rows)
    graph = [[] for _ in range(n + len(rows[0]))]
    for i, j in sorted(gaps):
        if rows[i][j] < policy["threshold"]:
            graph[i].append((n + j, i, j, 1))
        if rows[i][j] > 0:
            graph[n + j].append((i, i, j, -1))
    witnesses = 0
    for i, j in sorted(gaps):
        if (i, j) not in pending:
            continue
        for direction in (-1, 1):
            if not 0 <= rows[i][j] + direction <= policy["threshold"]:
                continue
            start, end = (i, n + j) if direction == -1 else (n + j, i)
            queue = deque([start])
            paths = {start: [(i, j, direction)]}
            while queue and end not in paths:
                current = queue.popleft()
                for node, a, b, step in graph[current]:
                    if node not in paths and (a, b) != (i, j):
                        paths[node] = paths[current] + [(a, b, step)]
                        queue.append(node)
            if end not in paths:
                continue
            other = [r.copy() for r in rows]
            for a, b, step in paths[end]:
                other[a][b] += step
            assert totals(other) == totals(rows)
            try:
                same = TableSuppression(other, **policy).suppress() == public
            except UnsafeTable:
                same = False
            if same:
                witnesses += 1
                pending.difference_update((a, b) for a, b, _ in paths[end])
                break
    if pending:
        raise AssertionError(f"No independent witness for {len(pending)} gaps")
    return len(gaps), witnesses


if __name__ == "__main__":
    cases = json.loads((Path(__file__).resolve().parents[1] / "data/baseline.json").read_bytes())
    case = next(c for c in cases if c["block"] == "14c" and c["seed"] == 2110)
    count, examples = alternatives(case)
    print(f"{count} gaps checked across {examples} alternative inputs with identical releases")
