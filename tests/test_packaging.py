#!/usr/bin/env python3
"""Packaging contract: portable paths, version, one home per fact."""

from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class PackagingTests(unittest.TestCase):
    def test_version_file(self) -> None:
        version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
        self.assertEqual(version, "0.2.0")
        skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn('version: "0.2.0"', skill)

    def test_skill_scanner_path_is_portable(self) -> None:
        skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        self.assertNotIn("~/.claude/skills/arquitectura-software-analyzer", skill)
        self.assertIn("<this-skill>/scripts/project_scanner.py", skill)
        self.assertIn("~/.agents/skills/", skill)
        self.assertIn("~/.fx/skills/", skill)
        self.assertIn("$arquitectura-software-analyzer", skill)

    def test_fx_supported_agent_docs(self) -> None:
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        discovery = (ROOT / "references" / "skill-discovery.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("fx", readme)
        self.assertIn("~/.agents/skills/", readme)
        self.assertIn("~/.fx/skills/", readme)
        self.assertIn(
            "npx skills add pedroknigge/arquitectura-software-analyzer -a fx",
            readme,
        )
        self.assertIn("$arquitectura-software-analyzer", readme)
        self.assertIn("Copy the skill folder", readme)
        self.assertIn("Do not symlink", readme)
        self.assertIn("~/.fx/skills/", discovery)
        self.assertIn("fx doctor skills", discovery)
        self.assertIn("/skills", discovery)

    def test_rank_bands_live_in_scoring_only(self) -> None:
        skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        scoring = (ROOT / "references" / "scoring.md").read_text(encoding="utf-8")
        self.assertNotIn("8.5", skill)
        self.assertNotIn("5.4", skill)
        self.assertIn("8.5", scoring)
        self.assertIn("simple average", scoring.lower())

    def test_no_legacy_tree(self) -> None:
        self.assertFalse((ROOT / "legacy-grok-2026-06-27").exists())

    def test_language_policy(self) -> None:
        skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("## Language", skill)
        self.assertIn("This skill body is English", skill)
        self.assertIn("section titles", skill.lower())
        self.assertNotIn("profundiza en principio", skill)


if __name__ == "__main__":
    unittest.main()
