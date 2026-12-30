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
        if path.startswith(("engine/", ".github/")):
            return ALL
        if path in {"README.md", "docs/linked.md", "benchmarks/baseline.json"}:
            jobs.update(("python", "r"))
            continue
        if path.startswith(("examples/", "docs/")) or path.endswith(".md"):
            continue
        if path in {".gitignore", "LICENSE", "LICENCE"}:
            continue
        if (
            path == "tools/check_bindings.py"
            or path.startswith("tests/")
            and path.endswith(".json")
        ):
            jobs.update(("python", "r"))
        elif path.endswith(".rs"):
            jobs.add("rust")
        elif (
            path.endswith(".py")
            or path in {"pyproject.toml", "uv.lock", "MANIFEST.in"}
            or path.startswith("src/tablesuppress/")
        ):
            jobs.add("python")
        elif (
            path.startswith(("R/", "man/", "src/"))
            or path.lower().endswith((".r", ".rd"))
            or path
            in {".lintr", "DESCRIPTION", "NAMESPACE", ".Rbuildignore", "configure", "configure.win"}
        ):
            jobs.add("r")
        else:
            return ALL  # New build tooling or an unrecognised input.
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
