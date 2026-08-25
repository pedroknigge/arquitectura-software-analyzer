#!/usr/bin/env python3
"""project_scanner.py contract tests. Stdlib only."""

from __future__ import annotations

import builtins
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "project_scanner.py"
FIXTURE = ROOT / "tests" / "fixtures" / "tiny-project"


def run(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True,
        text=True,
        check=False,
    )


class ScannerTests(unittest.TestCase):
    def test_json_mode_keys(self) -> None:
        proc = run([str(FIXTURE), "--json"])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        summary = data["summary"]
        self.assertIn("languages_by_loc", summary)
        self.assertIn("test_ratio", summary)
        self.assertGreater(summary["languages_by_loc"].get("Python", 0), 0)
        self.assertGreater(summary["test_ratio"], 0)
        self.assertIn("skipped", data)
        self.assertIsInstance(data["skipped"], list)

    def test_ignore_dirs_skip(self) -> None:
        proc = run([str(FIXTURE), "--json"])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        paths = [row["path"] for row in data.get("largest_files_by_loc") or []]
        paths += [row["path"] for row in data.get("largest_files_by_size_kb") or []]
        blob = " ".join(paths)
        self.assertNotIn("node_modules", blob)
        self.assertNotIn("ignored.js", blob)

    def test_human_mode_mentions_loc(self) -> None:
        proc = run([str(FIXTURE)])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("LOC", proc.stdout)
        self.assertIn("Python", proc.stdout)

    def test_tiny_project_src_is_architecture_folder(self) -> None:
        proc = run([str(FIXTURE), "--json"])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        arch = data.get("frameworks_and_stack", {}).get("Architecture Folders") or []
        self.assertIn("src", arch)

    def test_planted_fixtures_are_not_product_architecture(self) -> None:
        proc = run([str(ROOT), "--json", "--max-depth", "5"])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        arch = data.get("frameworks_and_stack", {}).get("Architecture Folders") or []
        planted_names = {"adapters", "application", "domain", "src"}
        self.assertFalse(planted_names & set(arch), arch)
        folders = data.get("architecture_folders") or {}
        blob = " ".join(p for paths in folders.values() for p in paths)
        self.assertNotIn("evals/", blob)
        self.assertNotIn("evals\\", blob)
        self.assertNotIn("hexagonal-ok", blob)
        self.assertNotIn("tests/fixtures", blob)
        self.assertNotIn("tests\\fixtures", blob)
        tests_paths = folders.get("tests") or []
        self.assertIn("tests", tests_paths)
        docs_paths = folders.get("docs") or []
        self.assertTrue(any(p == "docs" or p.startswith("docs/") for p in docs_paths), docs_paths)


class ScannerUnitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        sys.path.insert(0, str(ROOT / "scripts"))
        import project_scanner as ps  # noqa: E402

        cls.ps = ps

    def test_estimate_loc_records_oserror(self) -> None:
        skipped: list = []
        loc = self.ps.estimate_loc(Path("/no/such/arquitectura-missing.py"), "Python", skipped=skipped)
        self.assertEqual(loc, 0)
        self.assertEqual(len(skipped), 1)
        self.assertEqual(skipped[0]["reason"], "FileNotFoundError")

    def test_is_planted_rel(self) -> None:
        self.assertTrue(self.ps.is_planted_rel(Path("evals/fixtures/hexagonal-ok/src/domain")))
        self.assertTrue(self.ps.is_planted_rel(Path("tests/fixtures/tiny-project/src")))
        self.assertFalse(self.ps.is_planted_rel(Path("tests")))
        self.assertFalse(self.ps.is_planted_rel(Path("docs/adr")))
        self.assertFalse(self.ps.is_planted_rel(Path("scripts")))

    def test_dangling_symlink_records_skip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "broken").symlink_to(root / "missing-target")
            result = self.ps.scan_project(str(root), as_json=True)
        self.assertNotIn("error", result)
        skipped = result.get("skipped") or []
        self.assertTrue(skipped, result)
        reason = skipped[0]["reason"]
        cls = getattr(builtins, reason, None)
        self.assertTrue(isinstance(cls, type) and issubclass(cls, OSError), skipped)

    def test_planted_layers_skipped_at_depth_five(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "src").mkdir()
            planted = root / "evals" / "fixtures" / "hexagonal-ok" / "src"
            for name in ("adapters", "application", "domain"):
                (planted / name).mkdir(parents=True)
            folders, named = self.ps.walk_architecture_dirs(root, max_depth=5)
        self.assertIn("src", named)
        self.assertNotIn("adapters", named)
        self.assertNotIn("application", named)
        self.assertNotIn("domain", named)
        blob = " ".join(p for paths in folders.values() for p in paths)
        self.assertNotIn("evals", blob)

    def test_repo_walk_at_depth_five_omits_planted_names(self) -> None:
        _folders, named = self.ps.walk_architecture_dirs(ROOT, max_depth=5)
        planted_names = {"adapters", "application", "domain", "src"}
        self.assertFalse(planted_names & set(named), named)


if __name__ == "__main__":
    unittest.main()
