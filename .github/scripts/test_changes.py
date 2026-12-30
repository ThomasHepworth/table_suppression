import unittest
from unittest.mock import patch

from changes import ALL, changed_files, suites


class Routing(unittest.TestCase):
    def test_paths(self):
        for paths, expected in [
            (["tests/large.rs"], {"rust"}),
            (["engine/lib.rs"], ALL),
            (["tests/test_table.py", "uv.lock"], {"python"}),
            (["src/tablesuppress/_table.py"], {"python"}),
            (["R/suppress.R", "src/init.c", "src/Makevars.win"], {"r"}),
            (["DESCRIPTION", "NAMESPACE", "tests/r-api.R"], {"r"}),
            (["R/suppress.R", "setup.py"], {"python", "r", "parity"}),
            (["tests/suppression_cases.json"], {"python", "r", "parity"}),
            (["docs/releases.md", "examples/suppression.gif"], set()),
            (["docs/linked.md"], {"python", "r", "parity"}),
            (["README.md"], {"python", "r", "parity"}),
            (["benchmarks/baseline.json"], {"python", "r", "parity"}),
            ([".github/workflows/release.yml"], ALL),
            (["new-tool"], ALL),
            (None, ALL),
        ]:
            with self.subTest(paths=paths):
                self.assertEqual(suites(paths), expected)

    def test_full_runs(self):
        for event in ("release", "workflow_dispatch", "push"):
            self.assertEqual(suites(changed_files(event, {"created": True})), ALL)

    @patch("changes.subprocess.check_output", return_value=b"a.py\0R/b.R\0")
    def test_push_and_pr_ranges(self, git):
        self.assertEqual(changed_files("push", {"before": "a", "after": "b"}), ["a.py", "R/b.R"])
        self.assertIn("a..b", git.call_args.args[0])
        changed_files(
            "pull_request", {"pull_request": {"base": {"sha": "a"}, "head": {"sha": "b"}}}
        )
        self.assertIn("a...b", git.call_args.args[0])


class Releases(unittest.TestCase):
    def test_versions(self):
        from versions import validate

        validate("v0.1.0", False, "0.1.0", "0.1.0")
        validate("v0.1.0a1", True, "0.1.0a1", "0.1.0.9000")
        for args in [
            ("v0.2.0", False, "0.1.0", "0.1.0"),
            ("v0.1.0", False, "0.1.0", "0.1.0.9000"),
            ("v0.1.0", True, "0.1.0", "0.1.0"),
            ("v0.1.0a1", False, "0.1.0a1", "0.1.0.9000"),
        ]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                validate(*args)

    def test_release_notes(self):
        from versions import release_notes

        text = "## Unreleased\nNext\n## 1.2.3\n### Fixes\nCurrent\n## 1.0.0\nEarlier"
        self.assertEqual(release_notes(text, "1.2.3"), "## TableSuppress 1.2.3\n\n### Fixes\nCurrent\n")
        self.assertEqual(release_notes(text, "1.2.4"), "## TableSuppress 1.2.4 (draft)\n\nNext\n")
        self.assertIn("No release notes", release_notes("## 1.2.34\nOther", "1.2.3"))
