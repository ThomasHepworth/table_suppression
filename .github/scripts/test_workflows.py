"""Check action references and the PyPI trust boundary on every push and PR."""

import json
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

import yaml

GITHUB = Path(__file__).resolve().parents[1]
VERSION = r"^\d+\.\d+\.\d+$"


def read_yaml(path):
    # Keep keys such as "on" and all version strings as written.
    return yaml.load(path.read_text(encoding="utf-8"), Loader=yaml.BaseLoader)


def pinned(ref):
    if ref.startswith("./"):
        return "@" not in ref
    if ref.startswith("docker://"):
        return bool(re.fullmatch(r"docker://[^@]+@sha256:[0-9a-f]{64}", ref))
    return bool(re.fullmatch(r"[^@\s]+/[^@\s]+@[0-9a-f]{40}", ref))


def steps():
    for path in (GITHUB / "workflows").iterdir():
        if path.suffix in {".yml", ".yaml"}:
            for job in read_yaml(path)["jobs"].values():
                yield path, job  # Reusable workflows have a job-level uses key.
                for step in job.get("steps", []):
                    yield path, step
    for path in (GITHUB / "actions").rglob("action.*"):
        if path.suffix in {".yml", ".yaml"}:
            for step in read_yaml(path)["runs"].get("steps", []):
                yield path, step


class WorkflowTests(unittest.TestCase):
    def test_action_refs(self):
        for ref in (
            "org/action@main",
            "org/action@v4",
            "org/action@0123456",
            "docker://img:1",
        ):
            self.assertFalse(pinned(ref), ref)
        self.assertTrue(pinned("./.github/workflows/ci.yml"))
        self.assertTrue(pinned("org/repo/action@" + "ab" * 20))
        self.assertTrue(pinned("docker://img@sha256:" + "ab" * 32))

    def test_actions_and_tool_versions(self):
        uv_versions, r_versions = set(), set()
        for path, step in steps():
            ref = step.get("uses")
            if not ref:
                continue
            with self.subTest(path=path, ref=ref):
                self.assertTrue(pinned(ref), "Pin external actions to full commit SHAs")
                inputs = step.get("with", {})
                if ref.startswith("astral-sh/setup-uv@"):
                    uv_versions.add(inputs.get("version", ""))
                    if path.name != "release.yml":
                        self.assertRegex(inputs.get("python-version", ""), VERSION)
                if ref.startswith("r-lib/actions/setup-r@"):
                    r_versions.add(inputs.get("r-version", ""))
        for versions in (uv_versions, r_versions):
            self.assertEqual(len(versions), 1, "Use the same version in builds and CI")
            self.assertRegex(next(iter(versions)), VERSION)

    def test_runner_labels(self):
        for path, job in steps():
            label = job.get("runs-on")
            if label:
                labels = (
                    job["strategy"]["matrix"]["os"]
                    if label == "${{ matrix.os }}"
                    else [label]
                )
                for runner in labels:
                    with self.subTest(path=path, runner=runner):
                        self.assertRegex(
                            runner,
                            r"^(ubuntu|macos|windows)-\d+(?:\.\d+)?(?:-arm|-intel)?$",
                        )

    def test_trusted_publisher(self):
        workflow = read_yaml(GITHUB / "workflows" / "release.yml")
        self.assertEqual(workflow["on"]["release"]["types"], ["published"])
        self.assertEqual(workflow["permissions"], {"contents": "read"})
        jobs = workflow["jobs"]
        publish = jobs["pypi"]
        self.assertEqual(publish["environment"], "pypi")
        self.assertEqual(
            publish["permissions"], {"id-token": "write", "actions": "read"}
        )
        self.assertEqual(publish["needs"], "attach")
        self.assertEqual(
            publish["if"],
            "github.event_name == 'release' && !github.event.release.prerelease "
            "&& vars.PYPI_PUBLISH == 'true'",
        )
        for name, job in jobs.items():
            if name != "pypi":
                self.assertNotIn("id-token", job.get("permissions", {}))
        self.assertNotIn("secrets.", str(publish))
        self.assertNotIn("actions/checkout", str(publish))
        commands = [step["run"] for step in publish["steps"] if "run" in step]
        self.assertEqual(len(commands), 2)
        self.assertEqual(
            commands[1],
            "uv publish --trusted-publishing always --check-url https://pypi.org/simple/ "
            "dist/table_suppress-*.whl",
        )

    def test_approval_gate(self):
        # Exercise the actual first step with offline responses from the GitHub API.
        job = read_yaml(GITHUB / "workflows" / "release.yml")["jobs"]["pypi"]
        command = job["steps"][0]["run"]
        mock = 'curl() { printf "%s" "$REVIEWS" > "$RUNNER_TEMP/reviews.json"; }\n'
        approval = {
            "state": "approved",
            "user": {"type": "User"},
            "environments": [{"name": "pypi"}],
        }
        for reviews, allowed in [
            ([], False),
            ([dict(approval, state="rejected")], False),
            ([dict(approval, user={"type": "Bot"})], False),
            ([dict(approval, environments=[{"name": "github-pages"}])], False),
            ([approval], True),
        ]:
            with self.subTest(reviews=reviews), tempfile.TemporaryDirectory() as tmp:
                result = subprocess.run(
                    ["bash", "-e", "-c", mock + command],
                    env=dict(os.environ, RUNNER_TEMP=tmp, REVIEWS=json.dumps(reviews)),
                    capture_output=True,
                )
                self.assertEqual(result.returncode == 0, allowed, result.stderr)
