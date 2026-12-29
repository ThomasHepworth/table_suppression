"""Check the tag against both manifests before building a release."""

import os
import re
from pathlib import Path

import tomllib


def validate(tag, prerelease, python_version, r_version):
    if tag != f"v{python_version}":
        raise ValueError("The tag must be v followed by the pyproject.toml version")
    if prerelease:
        if not re.fullmatch(r"\d+\.\d+\.\d+(?:a|b|rc)\d+", python_version):
            raise ValueError("Use a Python alpha, beta or rc version for a prerelease")
    elif not re.fullmatch(r"\d+\.\d+\.\d+", python_version) or python_version != r_version:
        raise ValueError("Stable versions must be X.Y.Z and match in both manifests")


if __name__ == "__main__":
    python_version = tomllib.loads(Path("pyproject.toml").read_text())["project"]["version"]
    r_version = next(
        line.split()[1]
        for line in Path("DESCRIPTION").read_text().splitlines()
        if line.startswith("Version:")
    )
    print(f"Python {python_version}, R {r_version}")
    if os.environ["GITHUB_EVENT_NAME"] == "release":
        validate(os.environ["TAG"], os.environ["PRERELEASE"] == "true", python_version, r_version)
