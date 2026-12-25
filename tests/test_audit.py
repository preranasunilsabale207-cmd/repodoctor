import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from io import StringIO

from repodoctor.audit import audit, exit_code, render
from repodoctor.cli import main


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def put(self, name, body="example"):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")
        return path

    def statuses(self, skipped=()):
        return {f.id: f.status for f in audit(self.root, skipped)}

    def test_empty_repository(self):
        self.assertTrue(all(s == "missing" for s in self.statuses().values()))

    def test_recognized_files(self):
        for name in ("README.md", "LICENSE", "CONTRIBUTING.md", "SECURITY.md", "CHANGELOG.md", ".github/workflows/check.yml", "tests/test_audit.py", ".gitignore", "pyproject.toml", "CODE_OF_CONDUCT.md"):
            self.put(name)
        self.assertTrue(all(s == "pass" for s in self.statuses().values()))

    def test_blank_files_are_missing(self):
        self.put("README.md", " \n\t")
        self.assertEqual(self.statuses()["readme"], "missing")

    def test_alternative_paths(self):
        self.put("README.rst")
        self.put(".github/SECURITY.md")
        self.put(".gitlab-ci.yml")
        self.put("test_example.py")
        statuses = self.statuses()
        for check in ("readme", "security", "ci", "tests"):
            self.assertEqual(statuses[check], "pass")

    def test_non_test_file_not_counted(self):
        self.put("tests/README.md")
        self.assertEqual(self.statuses()["tests"], "missing")

    def test_skips(self):
        self.assertEqual(self.statuses(["license"])["license"], "skipped")
        with self.assertRaises(ValueError):
            audit(self.root, ["nonexistent"])

    def test_symlink_not_followed(self):
        with TemporaryDirectory() as other:
            target = Path(other) / "external"
            target.write_text("do not read", encoding="utf-8")
            (self.root / "README.md").symlink_to(target)
            self.assertEqual(self.statuses()["readme"], "missing")

    def test_symlink_directory_not_followed(self):
        with TemporaryDirectory() as other:
            (Path(other) / "test_sample.py").write_text("test", encoding="utf-8")
            (self.root / "tests").symlink_to(other, target_is_directory=True)
            self.assertEqual(self.statuses()["tests"], "missing")

    def test_json_contract(self):
        report = json.loads(render(audit(self.root), "json"))
        self.assertEqual(report["schema_version"], 1)
        self.assertEqual(report["summary"]["missing"], 10)
        self.assertEqual(len(report["findings"]), 10)

    def test_markdown(self):
        result = render(audit(self.root), "markdown")
        self.assertIn("| Check | Status | Severity | Evidence |", result)
        self.assertIn("## Recommendations", result)

    def test_exit_thresholds(self):
        self.assertEqual(exit_code(audit(self.root), "error"), 1)
        self.assertEqual(exit_code(audit(self.root), "never"), 0)
        self.put("README.md")
        self.put("LICENSE")
        self.assertEqual(exit_code(audit(self.root), "error"), 0)
        self.assertEqual(exit_code(audit(self.root), "warning"), 1)

    def test_cli_invalid_path(self):
        with patch("sys.stderr", new_callable=StringIO):
            self.assertEqual(main([str(self.root / "absent")]), 2)

    def test_cli_json(self):
        with patch("sys.stdout", new_callable=StringIO) as output:
            self.assertEqual(main([str(self.root), "--format", "json", "--fail-on", "never"]), 0)
            self.assertEqual(json.loads(output.getvalue())["schema_version"], 1)


if __name__ == "__main__":
    unittest.main()
