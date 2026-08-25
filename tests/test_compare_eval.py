#!/usr/bin/env python3
"""compare-eval.py contract tests. Stdlib only."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMPARE = ROOT / "scripts" / "compare-eval.py"
GOD = ROOT / "evals" / "expected" / "god-module.json"
HEX = ROOT / "evals" / "expected" / "hexagonal-ok.json"


def run(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(COMPARE), *args],
        capture_output=True,
        text=True,
        check=False,
    )


class CompareEvalTests(unittest.TestCase):
    def test_help_exits_2(self) -> None:
        proc = run(["-h"])
        self.assertEqual(proc.returncode, 2)

    def test_god_module_ceiling_hit(self) -> None:
        report = {
            "scores": {
                "separation of concerns": 2,
                "high cohesion": 2,
                "single responsibility (arch)": 1,
                "low coupling": 3,
                "maintainability, evolvability & tech debt": 3,
                "domain alignment & business logic separation": 2,
            }
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "report.json"
            path.write_text(json.dumps(report), encoding="utf-8")
            proc = run([str(GOD), str(path)])
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_god_module_too_high_fails(self) -> None:
        report = {
            "scores": {
                "separation of concerns": 9,
                "high cohesion": 2,
                "single responsibility (arch)": 1,
                "low coupling": 3,
                "maintainability, evolvability & tech debt": 3,
                "domain alignment & business logic separation": 2,
            }
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "report.json"
            path.write_text(json.dumps(report), encoding="utf-8")
            proc = run([str(GOD), str(path)])
        self.assertEqual(proc.returncode, 1)
        self.assertIn("ceiling", proc.stderr)

    def test_hexagonal_floor_miss(self) -> None:
        report = {
            "scores": {
                "separation of concerns": 2,
                "high cohesion": 8,
                "low coupling": 8,
                "dependency inversion & ioc": 8,
                "single responsibility (arch)": 8,
                "testability & observability": 8,
            }
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "report.json"
            path.write_text(json.dumps(report), encoding="utf-8")
            proc = run([str(HEX), str(path)])
        self.assertEqual(proc.returncode, 1)
        self.assertIn("floor", proc.stderr)

    def test_baseline_new_low_score(self) -> None:
        old = {"scores": {"separation of concerns": 8}}
        new = {"scores": {"separation of concerns": 3}}
        with tempfile.TemporaryDirectory() as tmp:
            a = Path(tmp) / "old.json"
            b = Path(tmp) / "new.json"
            a.write_text(json.dumps(old), encoding="utf-8")
            b.write_text(json.dumps(new), encoding="utf-8")
            proc = run(["--baseline", str(a), str(b)])
        self.assertEqual(proc.returncode, 1)
        self.assertIn("new low score", proc.stderr)

    def test_baseline_clean(self) -> None:
        payload = {"scores": {"separation of concerns": 8, "high cohesion": 7}}
        with tempfile.TemporaryDirectory() as tmp:
            a = Path(tmp) / "old.json"
            a.write_text(json.dumps(payload), encoding="utf-8")
            proc = run(["--baseline", str(a), str(a)])
        self.assertEqual(proc.returncode, 0, proc.stderr)


if __name__ == "__main__":
    unittest.main()
