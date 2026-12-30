"""Compare matched, synthetic regression cases with the frozen pre-release run."""
import json
import os
from pathlib import Path
from time import perf_counter

from table_suppress import TableSuppression, UnsafeTable
from workforce import check_output


def compare(cases):
    records = []
    start = perf_counter()
    for case in cases:
        rows, policy = case["rows"], case["policy"]
        table = TableSuppression(rows, **policy)
        try:
            result = table.suppress()
        except UnsafeTable:
            result = None
        status = table.report["status"]
        if result is not None:
            check_output(rows, result, policy["known_totals"])
        if status == "verified" and result is None:
            raise AssertionError("Missing verified result")
        records.append((case, status, result))
    elapsed = perf_counter() - start
    previous = sum(c["status"] == "verified" for c, _, _ in records)
    current = sum(s == "verified" for _, s, _ in records)
    regressions = []
    changes = []
    for case, status, result in records:
        if case["status"] == status and case.get("expected") == result:
            continue
        if case["status"] == "verified":
            regressions.append(case["name"])
        gaps = sum(v is None for row in result for v in row) if result else "–"
        changes.append(f"| {case['name']} | {case['status']} | {status} | "
                       f"{case.get('hidden', '–')} | {gaps} |")
    summary = [
        "## Synthetic suppression comparison", "",
        f"Verified {current}/{len(records)} (baseline {previous}). "
        f"Reached a limit in {sum(s == 'limit' for _, s, _ in records)}. "
        f"Runtime {elapsed:.2f} s.", "",
        "These are deliberately difficult cases and controls. They do not estimate publication risk.",
        "",
    ]
    if changes:
        summary.extend(["| Case | Before | Now | Gaps before | Gaps now |",
                        "|---|---|---|---:|---:|", *changes])
    else:
        summary.append("All statuses and visible results match the baseline.")
    print("\n".join(summary))
    if path := os.getenv("GITHUB_STEP_SUMMARY"):
        with open(path, "a", encoding="utf-8") as out:
            print("\n".join(summary), file=out)
    if regressions:
        raise SystemExit("Review changed verified cases: " + ", ".join(regressions))


if __name__ == "__main__":
    data = json.loads((Path(__file__).resolve().parents[1] / "data/baseline.json").read_bytes())
    if len(data) != 40 or len({case["name"] for case in data}) != 40:
        raise ValueError("Incomplete or duplicate benchmark cases")
    compare(data)
