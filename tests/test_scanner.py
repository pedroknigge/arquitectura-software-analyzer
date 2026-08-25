#!/usr/bin/env python3
"""project_scanner.py contract tests. Stdlib only."""

from __future__ import annotations

import json
import subprocess
import sys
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


if __name__ == "__main__":
    unittest.main()
