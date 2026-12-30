"""Compare installed Python and R bindings on the same numeric grids."""
import argparse
import itertools
import json
import os
import subprocess
import sys
import warnings
from pathlib import Path
from tempfile import TemporaryDirectory

from table_suppress import PrimaryOnlyWarning, TableSuppression, UnsafeTable

ROOT = Path(__file__).resolve().parents[1]


def grids():
    axes = ("none", "row", "column", "both")
    for cells in itertools.product(range(5), repeat=4):
        rows = [cells[:2], cells[2:]]
        for known in axes:
            yield rows, dict(known_totals=known)
    # Non-square fixtures expose transposition and row-major tie errors.
    for rows in [
        [[1, 7, 7], [5, 6, 3]],
        [[1, 5], [7, 6], [7, 3]],
        [[0, 1, 2, 3]],
        [[5, 1, 25], [2, 9, 4], [1, 5, 3]],
        [[1, 2, 2, 3]],
        [[0, 0, 3], [1, 1, 0], [1, 1, 0]],
        [[1, 1, 2147483647, 2147483647]],
    ]:
        for known, add in itertools.product(axes, repeat=2):
            for policy in [
                dict(suppress_zero=False, threshold=1, placeholder=-1),
                dict(min_values=3, placeholder="[c]"),
                dict(suppression="primary", threshold=5),
            ]:
                yield rows, dict(known_totals=known, add_totals=add, **policy)
    yield [[1] * 9 for _ in range(8)], dict(min_values=4)
    yield [[20] * 8 + [1] for _ in range(8)], dict(known_totals="row")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workforce", type=Path, help="December 2025 HMPPS ODS")
    parser.add_argument("--batches", type=int, default=1)
    args = parser.parse_args()
    cases = []
    warnings.simplefilter("ignore", PrimaryOnlyWarning)

    def compare(name, rows, policy):
        table = TableSuppression(rows)
        case = dict(name=name, rows=rows, policy=policy)
        try:
            case["expected"] = table.suppress(**policy)
            case["hidden"] = table.report["hidden_cells"]
        except UnsafeTable as e:
            case["error"] = type(e).__name__
        case["status"] = table.report["status"]
        cases.append(case)

    for i, (rows, policy) in enumerate(grids()):
        compare(f"grid {i}", rows, policy)
    if args.workforce:
        sys.path.insert(0, str(ROOT / "tests/benchmarks"))
        from workforce import sheets, workload
        data = dict(sheets(args.workforce))
        for seed in range(2025, 2025 + args.batches):
            for name, rows, axes in workload(data, seed):
                compare(f"{name} seed {seed}", rows, dict(known_totals=axes))

    with TemporaryDirectory() as tmp:
        path = Path(tmp).resolve() / "cases.json"
        path.write_text(json.dumps(cases, allow_nan=False), encoding="utf-8")
        subprocess.run(["Rscript", "--vanilla", str(ROOT / "tests/R/shared.R")],
                       env=dict(os.environ, TABLESUPPRESS_CASES=str(path)), check=True)


if __name__ == "__main__":
    main()
