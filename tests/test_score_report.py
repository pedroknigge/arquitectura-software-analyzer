#!/usr/bin/env python3
"""score_report.py contract tests. Stdlib only."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "score_report.py"
EXAMPLE = ROOT / "references" / "example-report.md"
sys.path.insert(0, str(ROOT / "scripts"))
import score_report  # noqa: E402

PRINCIPLES = score_report.CANONICAL


def run(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True,
        text=True,
        check=False,
    )


def make_report(
    scores: list[int],
    overall: str,
    rank: str,
    *,
    skip: int | None = None,
    evidence: bool = True,
    audit_mode: str = "Deep",
    extra_principle: str | None = None,
    duplicate_principle: str | None = None,
    census: list[int] | None = None,
) -> str:
    rows = []
    for i, (name, score) in enumerate(zip(PRINCIPLES, scores), 1):
        if skip is not None and i == skip:
            continue
        ev = f"file{i}.py" if evidence else ""
        rows.append(f"| {i} | {name} | {score} | {ev} | fix {i} |")
    if extra_principle:
        rows.append(f"| 99 | {extra_principle} | 5 | extra.py | ignore |")
    if duplicate_principle:
        rows.append(f"| 99 | {duplicate_principle} | 3 | dup.py | ignore |")
    table = "\n".join(rows)
    coverage = "**Evidence coverage:** 100%\n" if evidence and skip is None else ""
    census_block = ""
    if census is not None:
        bands = ("9–10", "7–8", "5–6", "3–4", "0–2")
        census_rows = "\n".join(f"| {b} | {n} |" for b, n in zip(bands, census))
        census_block = (
            "## Score census\n\n"
            "| Band | Count |\n"
            "|------|-------|\n"
            f"{census_rows}\n\n"
        )
    return (
        "# Arquitectura Software Analyzer Report\n\n"
        "**Project:** /tmp/demo\n"
        "**Date:** 2026-08-25\n"
        f"**Audit mode:** {audit_mode}\n"
        f"**Overall Score:** {overall} / 10\n"
        f"**Rank:** {rank}\n"
        f"{coverage}\n"
        f"{census_block}"
        "## Scorecard\n\n"
        "| # | Principle | Score (0-10) | Key Evidence | Recommendation |\n"
        "|---|-----------|--------------|--------------|----------------|\n"
        f"{table}\n"
    )


class ScoreReportTests(unittest.TestCase):
    def test_help_exits_2(self) -> None:
        proc = run(["-h"])
        self.assertEqual(proc.returncode, 2)
        self.assertIn("usage:", proc.stderr)

    def test_missing_file_exits_1(self) -> None:
        proc = run(["/no/such/arquitectura-report.md"])
        self.assertEqual(proc.returncode, 1)
        self.assertIn("not found", proc.stderr)
        self.assertNotIn("Traceback", proc.stderr)

    def test_example_report_passes(self) -> None:
        proc = run([str(EXAMPLE)])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("example-report.md", proc.stdout)

    def test_example_json_overall_and_rank(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "report.json"
            proc = run([str(EXAMPLE), "--json", str(out)])
            self.assertEqual(proc.returncode, 0, proc.stderr)
            payload = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(payload["schema"], "arquitectura-report/0.1")
            self.assertEqual(payload["overall"], 6.4)
            self.assertEqual(payload["rank"], "Fair")
            self.assertEqual(len(payload["scores"]), 15)
            self.assertEqual(payload["missing"], [])

    def test_known_fifteen_scores(self) -> None:
        scores = [6, 6, 6, 5, 6, 6, 7, 7, 7, 6, 7, 6, 7, 6, 8]
        md = make_report(scores, "6.4", "Fair")
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "in.md"
            src.write_text(md, encoding="utf-8")
            proc = run([str(src)])
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_missing_principle_nonzero(self) -> None:
        scores = [7] * 15
        md = make_report(scores, "7.0", "Good", skip=4)
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "in.md"
            src.write_text(md, encoding="utf-8")
            proc = run([str(src)])
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("missing", proc.stderr.lower())

    def test_wrong_overall_fails(self) -> None:
        md = make_report([7] * 15, "9.9", "Good")
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "in.md"
            src.write_text(md, encoding="utf-8")
            proc = run([str(src)])
        self.assertEqual(proc.returncode, 1)
        self.assertIn("Overall Score", proc.stderr)

    def test_rank_edge_excellent_8_5(self) -> None:
        scores = [9] * 7 + [8] * 8
        md = make_report(scores, "8.5", "Excellent")
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "in.md"
            src.write_text(md, encoding="utf-8")
            proc = run([str(src)])
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_rank_edge_good_7_0(self) -> None:
        md = make_report([7] * 15, "7.0", "Good")
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "in.md"
            src.write_text(md, encoding="utf-8")
            proc = run([str(src)])
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_rank_edge_fair_5_5(self) -> None:
        scores = [6] * 7 + [5] * 8
        md = make_report(scores, "5.5", "Fair")
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "in.md"
            src.write_text(md, encoding="utf-8")
            proc = run([str(src)])
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_rank_edge_poor_5_4(self) -> None:
        scores = [6] * 6 + [5] * 9
        md = make_report(scores, "5.4", "Poor")
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "in.md"
            src.write_text(md, encoding="utf-8")
            proc = run([str(src)])
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_json_only_roundtrip(self) -> None:
        payload = {
            "scores": {name.lower(): 7 for name in PRINCIPLES},
            "overall": 7.0,
            "rank": "Good",
        }
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "in.json"
            src.write_text(json.dumps(payload), encoding="utf-8")
            proc = run([str(src)])
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_template_rank_placeholder_fails(self) -> None:
        md = make_report([9] * 15, "9.0", "Excellent / Good / Fair / Poor")
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "in.md"
            src.write_text(md, encoding="utf-8")
            proc = run([str(src)])
        self.assertEqual(proc.returncode, 1)
        self.assertIn("not a rank token", proc.stderr)

    def test_json_without_flag_does_not_rewrite(self) -> None:
        payload = {
            "scores": {name.lower(): 7 for name in PRINCIPLES},
            "overall": 7.0,
            "rank": "Good",
            "extra": "keep-me",
        }
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "in.json"
            src.write_text(json.dumps(payload), encoding="utf-8")
            proc = run([str(src)])
            self.assertEqual(proc.returncode, 0, proc.stderr)
            kept = json.loads(src.read_text(encoding="utf-8"))
        self.assertEqual(kept["extra"], "keep-me")

    def test_json_flag_without_input_exits_2(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            proc = run(["--json", str(Path(tmp) / "out.json")])
        self.assertEqual(proc.returncode, 2)

    def test_missing_principle_null_overall(self) -> None:
        md = make_report([10] * 15, "10.0", "Excellent", skip=4)
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "in.md"
            out = Path(tmp) / "out.json"
            src.write_text(md, encoding="utf-8")
            proc = run([str(src), "--json", str(out)])
            self.assertEqual(proc.returncode, 1)
            payload = json.loads(out.read_text(encoding="utf-8"))
        self.assertIsNone(payload["overall"])
        self.assertIsNone(payload["rank"])
        self.assertTrue(payload["missing"])

    def test_float_score_cell_fails(self) -> None:
        md = make_report([7] * 15, "7.0", "Good").replace(
            "| 1 | Separation of Concerns | 7 |",
            "| 1 | Separation of Concerns | 6.5 |",
        )
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "in.md"
            src.write_text(md, encoding="utf-8")
            proc = run([str(src)])
        self.assertEqual(proc.returncode, 1)
        self.assertIn("not an integer", proc.stderr)

    def test_json_float_score_rejected(self) -> None:
        scores = {name.lower(): 7 for name in PRINCIPLES}
        scores["separation of concerns"] = 7.9  # type: ignore[assignment]
        payload = {"scores": scores, "overall": 7.0, "rank": "Good"}
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "in.json"
            src.write_text(json.dumps(payload), encoding="utf-8")
            proc = run([str(src)])
        self.assertEqual(proc.returncode, 1)
        self.assertIn("not an integer", proc.stderr)

    def test_deep_empty_evidence_fails(self) -> None:
        md = make_report([7] * 15, "7.0", "Good", evidence=False, audit_mode="Deep")
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "in.md"
            src.write_text(md, encoding="utf-8")
            proc = run([str(src)])
        self.assertEqual(proc.returncode, 1)
        self.assertIn("empty evidence", proc.stderr)

    def test_quick_empty_evidence_passes_without_flag(self) -> None:
        md = make_report([7] * 15, "7.0", "Good", evidence=False, audit_mode="Quick")
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "in.md"
            src.write_text(md, encoding="utf-8")
            proc = run([str(src)])
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_require_evidence_flag_fails_quick_empty(self) -> None:
        md = make_report([7] * 15, "7.0", "Good", evidence=False, audit_mode="Quick")
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "in.md"
            src.write_text(md, encoding="utf-8")
            proc = run([str(src), "--require-evidence"])
        self.assertEqual(proc.returncode, 1)
        self.assertIn("empty evidence", proc.stderr)

    def test_unknown_principle_errors(self) -> None:
        md = make_report(
            [7] * 15,
            "7.0",
            "Good",
            audit_mode="Quick",
            extra_principle="Not A Real Principle",
        )
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "in.md"
            src.write_text(md, encoding="utf-8")
            proc = run([str(src)])
        self.assertEqual(proc.returncode, 1)
        self.assertIn("unknown principle", proc.stderr)

    def test_duplicate_principle_errors(self) -> None:
        md = make_report(
            [7] * 15,
            "7.0",
            "Good",
            audit_mode="Quick",
            duplicate_principle="High Cohesion",
        )
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "in.md"
            src.write_text(md, encoding="utf-8")
            proc = run([str(src)])
        self.assertEqual(proc.returncode, 1)
        self.assertIn("duplicate principle", proc.stderr)

    def test_census_sum_not_15_fails(self) -> None:
        md = make_report(
            [7] * 15,
            "7.0",
            "Good",
            audit_mode="Quick",
            census=[0, 15, 0, 0, 1],
        )
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "in.md"
            src.write_text(md, encoding="utf-8")
            proc = run([str(src)])
        self.assertEqual(proc.returncode, 1)
        self.assertIn("census counts sum to 16", proc.stderr)

    def test_census_sum_15_passes(self) -> None:
        md = make_report(
            [7] * 15,
            "7.0",
            "Good",
            audit_mode="Quick",
            census=[0, 15, 0, 0, 0],
        )
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "in.md"
            src.write_text(md, encoding="utf-8")
            proc = run([str(src)])
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_json_require_evidence_missing_map_fails(self) -> None:
        payload = {
            "scores": {name.lower(): 7 for name in PRINCIPLES},
            "overall": 7.0,
            "rank": "Good",
            "audit_mode": "Quick",
        }
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "in.json"
            src.write_text(json.dumps(payload), encoding="utf-8")
            proc = run([str(src), "--require-evidence"])
        self.assertEqual(proc.returncode, 1)
        self.assertIn("evidence required", proc.stderr)

    def test_json_evidence_map_under_flag(self) -> None:
        payload = {
            "scores": {name.lower(): 7 for name in PRINCIPLES},
            "overall": 7.0,
            "rank": "Good",
            "audit_mode": "Quick",
            "evidence": {name.lower(): f"path/{i}.py" for i, name in enumerate(PRINCIPLES, 1)},
        }
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "in.json"
            out = Path(tmp) / "out.json"
            src.write_text(json.dumps(payload), encoding="utf-8")
            proc = run([str(src), "--require-evidence", "--json", str(out)])
            self.assertEqual(proc.returncode, 0, proc.stderr)
            loaded = json.loads(out.read_text(encoding="utf-8"))
        self.assertEqual(len(loaded["evidence"]), 15)

    def test_json_deep_empty_evidence_fails(self) -> None:
        payload = {
            "scores": {name.lower(): 7 for name in PRINCIPLES},
            "overall": 7.0,
            "rank": "Good",
            "audit_mode": "Deep",
            "evidence": {name.lower(): "" for name in PRINCIPLES},
        }
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "in.json"
            src.write_text(json.dumps(payload), encoding="utf-8")
            proc = run([str(src)])
        self.assertEqual(proc.returncode, 1)
        self.assertIn("empty evidence", proc.stderr)

    def test_json_unknown_and_duplicate_principle(self) -> None:
        scores = {name.lower(): 7 for name in PRINCIPLES}
        scores["Totally Fake Principle"] = 4
        payload = {
            "scores": scores,
            "overall": 7.0,
            "rank": "Good",
            "audit_mode": "Quick",
        }
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "in.json"
            src.write_text(json.dumps(payload), encoding="utf-8")
            proc = run([str(src)])
        self.assertEqual(proc.returncode, 1)
        self.assertIn("unknown principle", proc.stderr)

    def test_json_census_sum_not_15(self) -> None:
        payload = {
            "scores": {name.lower(): 7 for name in PRINCIPLES},
            "overall": 7.0,
            "rank": "Good",
            "audit_mode": "Quick",
            "census": {"9–10": 0, "7–8": 10, "5–6": 0, "3–4": 0, "0–2": 0},
        }
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "in.json"
            src.write_text(json.dumps(payload), encoding="utf-8")
            proc = run([str(src)])
        self.assertEqual(proc.returncode, 1)
        self.assertIn("census counts sum to 10", proc.stderr)


class ScoreReportUnitTests(unittest.TestCase):
    def test_norm_empty_and_one_letter(self) -> None:
        self.assertIsNone(score_report.norm_principle(""))
        self.assertIsNone(score_report.norm_principle("   "))
        self.assertIsNone(score_report.norm_principle("S"))
        self.assertIsNone(score_report.norm_principle("High"))
        self.assertEqual(score_report.norm_principle("High Cohesion"), "high cohesion")

    def test_parse_int_rejects_float_and_slash(self) -> None:
        self.assertIsNone(score_report.parse_int_score("6.5"))
        self.assertIsNone(score_report.parse_int_score("8/10"))
        self.assertEqual(score_report.parse_int_score("8"), 8)
        self.assertEqual(score_report.parse_int_score("10"), 10)

    def test_parse_rank_exact_token(self) -> None:
        self.assertEqual(score_report.parse_rank("Excellent"), "Excellent")
        self.assertEqual(score_report.parse_rank("Excellent (world-class)"), "Excellent")
        self.assertEqual(score_report.parse_rank("Excellent / Good / Fair / Poor"), "")
        self.assertEqual(score_report.parse_rank("Fair"), "Fair")

    def test_overall_none_when_short(self) -> None:
        scores = {k: 10 for k in score_report.PRINCIPLE_KEYS[:-1]}
        self.assertIsNone(score_report.overall_from_scores(scores))

    def test_scorer_does_not_load_renderer(self) -> None:
        src = Path(score_report.__file__).read_text(encoding="utf-8")
        self.assertNotIn("render-report", src)
        self.assertNotIn("load_renderer", src)
        self.assertNotIn("importlib", src)

    def test_evidence_required_deep_or_flag(self) -> None:
        self.assertTrue(score_report.evidence_required(False, "Deep"))
        self.assertTrue(score_report.evidence_required(True, "Quick"))
        self.assertFalse(score_report.evidence_required(False, "Quick"))


if __name__ == "__main__":
    unittest.main()
