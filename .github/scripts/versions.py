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


def release_notes(changelog, version):
    """Prefer the matching version to the draft. Never reuse an earlier release."""
    sections = re.split(r"^## (.+)$", changelog, flags=re.MULTILINE)
    entries = dict(zip(sections[1::2], sections[2::2]))
    for heading in (version, "Unreleased"):
        text = entries.get(heading, "").strip()
        if text:
            suffix = " (draft)" if heading == "Unreleased" else ""
            return f"## TableSuppress {version}{suffix}\n\n{text}\n"
    return f"No release notes found for {version}. Update docs/changelog.md.\n"


if __name__ == "__main__":
    python_version = tomllib.loads(Path("python/pyproject.toml").read_text())["project"]["version"]
    r_version = next(
        line.split()[1]
        for line in Path("R/DESCRIPTION").read_text().splitlines()
        if line.startswith("Version:")
    )
    print(f"Python {python_version}, R {r_version}")
    if os.environ["GITHUB_EVENT_NAME"] == "release":
        validate(os.environ["TAG"], os.environ["PRERELEASE"] == "true", python_version, r_version)
    if summary := os.environ.get("GITHUB_STEP_SUMMARY"):
        notes = release_notes(Path("docs/changelog.md").read_text(encoding="utf-8"), python_version)
        with open(summary, "a", encoding="utf-8") as handle:
            handle.write(notes)
