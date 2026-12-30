"""Reproducible synthetic workload based on the December 2025 HMPPS bulletin."""
import argparse
from collections import Counter
from hashlib import sha256
from pathlib import Path
from random import Random
from statistics import median
from time import perf_counter
from xml.etree import ElementTree
from zipfile import ZipFile

SOURCE_SHA256 = "ecf81eef5f7d9d1620f775cf3ebb1852b9a04988ed4d06f0116cfa3f8f4d6b4f"


def sheets(path):
    if sha256(path.read_bytes()).hexdigest() != SOURCE_SHA256:
        raise ValueError("Expected the December 2025 bulletin tables, original ODS")
    with ZipFile(path) as archive:
        root = ElementTree.fromstring(archive.read("content.xml"))
    for sheet in root.findall(".//{*}table"):
        name = next(v for k, v in sheet.attrib.items() if k.endswith("}name"))
        rows = []
        for row in sheet.findall(".//{*}table-row"):
            values = []
            for cell in row:
                repeats = next((int(v) for k, v in cell.attrib.items()
                                if k.endswith("}number-columns-repeated")), 1)
                values.extend(["".join(cell.itertext()).strip()] * min(repeats, 50))
            if any(values):
                rows.append(values)
        yield name.split("_")[0], rows


# Zero-based positions in nonempty rows. Only leaf counts in each block.
def blocks():
    for k, indices, offset, tag in [
        ("6", [4, 5, 7, *range(9, 26), *range(27, 40)], 42, "b"),
        ("7", [4, 5, 7, *range(9, 18), 19], 21, "b"),
        ("8", [*range(4, 10), *range(11, 23), *range(24, 31)], 38, "c"),
        ("9", list(range(4, 9)), 38, "b"),
    ]:
        yield k + "a", k, indices
        yield k + tag, k, [i + offset for i in indices]
    for k, groups, length in [
        ("13", ["officers", "support", "probation", "all"], 11),
        ("14a", ["hq", "youth", "prisons", "probation"], 14),
        ("14b", ["officers", "support", "probation"], 14),
    ]:
        for i, label in enumerate(groups):
            start = 4 + i * (length + 1)
            yield k + "-" + label, k, range(start, start + length)
    yield "14c", "14c", [3, 4, 6, *range(8, 25), *range(26, 39)]


def workload(data, seed):
    rng = Random(seed)

    def count(s):
        if s == "~":
            # Some published gaps are complementary. Never infer a value
            # from a published total or try to fit the source margins.
            return rng.choice([0, 0, 0, 1, 1, 2, 2, 3, 4])
        n = int(s.replace(",", ""))
        if n <= 2:
            return rng.randrange(3)
        return max(3, n + rng.choice([-1, 1]) * max(1, n // 10))

    for name, sheet, indices in blocks():
        width = 14 if sheet == "14c" else 10
        grid = [[count(v) for v in data[sheet][i][2:2 + width]] for i in indices]
        if any(len(row) != width for row in grid):
            raise ValueError(f"Unexpected width in {name}")
        yield name, grid, "both" if name == "14c" else "column"


def check_output(grid, output, axes):
    """Independent sanity checks. The Rust tests check actual alternatives."""
    if len(grid) != len(output) or any(len(r) != len(grid[0]) for r in output):
        raise AssertionError("Shape changed")
    for row, result in zip(grid, output):
        for value, shown in zip(row, result):
            if shown is not None and (value <= 2 or shown != value):
                raise AssertionError("A primary survived or a visible value changed")

    def check_lines(lines, published):
        for row, result in zip(lines, published):
            gaps = [v for v, shown in zip(row, result) if shown is None]
            if gaps and (len(gaps) == 1 or sum(gaps) == 0):
                raise AssertionError("A margin alone discloses a gap")

    check_lines(zip(*grid), zip(*output))
    if axes == "both":
        check_lines(grid, output)


def cases(data, seed, squares):
    tables = list(workload(data, seed))
    if not squares:
        return tables
    name, grid, axes = tables[-1]
    return [(f"{name}-{n}", [row[:n] for row in grid[:n]], axes) for n in (6, 7, 8)]


def main():
    from table_suppress import TableSuppression, UnsafeTable

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ods", type=Path)
    parser.add_argument("--seed", type=int, default=2025)
    parser.add_argument("--batches", type=int, default=1)
    parser.add_argument("--squares", action="store_true",
                        help="Use 6, 7 and 8 row square sections of 14c only")
    args = parser.parse_args()
    if args.batches < 1:
        parser.error("--batches must be positive")
    data = dict(sheets(args.ods))
    outcomes = Counter()
    durations = []
    complete = count = affected = verified_affected = 0
    print("seed grid size totals primary hidden status ms")
    for seed in range(args.seed, args.seed + args.batches):
        elapsed = 0
        success = True
        for name, grid, axes in cases(data, seed, args.squares):
            start = perf_counter()
            table = TableSuppression(grid, known_totals=axes)
            try:
                output = table.suppress()
            except UnsafeTable:
                output = None
            seconds = perf_counter() - start
            elapsed += seconds

            status = table.report["status"]
            hidden = "-"
            primary = sum(v <= 2 for row in grid for v in row)
            if output is not None:
                check_output(grid, output, axes)
                hidden = sum(v is None for row in output for v in row)
                if status != "verified" or table.report["hidden_cells"] != hidden:
                    raise AssertionError("Unexpected release status or gap count")
                verified_affected += int(primary > 0)
            else:
                if status not in ("limit", "refused"):
                    raise AssertionError("Unexpected refusal status")
                success = False

            outcomes[status] += 1
            affected += int(primary > 0)
            count += len(grid) * len(grid[0])
            if seed == args.seed or output is None or args.squares:
                print(seed, name, f"{len(grid)}x{len(grid[0])}", axes,
                      primary, hidden, status, f"{seconds * 1000:.3f}")
        complete += int(success)
        durations.append(elapsed * 1000)
    print(f"{count} body cells | {dict(outcomes)}")
    print(f"Verified with primaries {verified_affected}/{affected}")
    print(f"Complete batches {complete}/{args.batches}")
    print(f"Batch ms | median {median(durations):.3f} | max {max(durations):.3f}")


if __name__ == "__main__":
    main()
