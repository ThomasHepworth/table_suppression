"""Select CI suites from Git's full change list, including deleted files."""

import json
import os
import subprocess
from pathlib import Path

ALL = {"rust", "python", "r", "parity"}


def suites(paths):
    if paths is None:
        return ALL
    jobs = set()
    for path in paths:
        if path.startswith(("rust/", ".github/workflows/", ".github/actions/", ".github/scripts/")):
            return ALL
        if path in {"README.md", "docs/linked.md", "tests/check_bindings.py"} or path.startswith(
            ("tests/data/", "tests/benchmarks/")
        ):
            jobs.update(("python", "r"))
        elif path.startswith(("python/", "tests/python/")) or path == "examples/suppress_tables.py":
            jobs.add("python")
        elif path.startswith(("R/", "tests/R/")):
            jobs.add("r")
        elif path.startswith("tests/rust/"):
            jobs.add("rust")
        elif path.startswith("docs/") or path.endswith(".md") or path in {".gitignore", "LICENSE"}:
            continue
        else:
            return ALL  # Unrecognised inputs get the full suite.
    if {"python", "r"} <= jobs:
        jobs.add("parity")
    return jobs


def changed_files(name, event):
    if name == "pull_request":
        pr = event["pull_request"]
        span = pr["base"]["sha"] + "..." + pr["head"]["sha"]
    elif name == "push" and not event.get("created"):
        span = event["before"] + ".." + event["after"]
    else:
        return None  # First push, manual run or release.
    try:
        diff = subprocess.check_output(
            ["git", "diff", "--name-only", "--no-renames", "-z", span, "--"]
        )
    except subprocess.CalledProcessError:
        return None  # The previous commit can disappear on a force push.
    return [os.fsdecode(path) for path in diff.split(b"\0") if path]


if __name__ == "__main__":
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_bytes())
    jobs = suites(changed_files(os.environ["GITHUB_EVENT_NAME"], event))
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
        for job in sorted(ALL):
            print(f"{job}={str(job in jobs).lower()}", file=output)
    print("Running", sorted(jobs))
