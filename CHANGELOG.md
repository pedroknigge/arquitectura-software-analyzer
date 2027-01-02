# Changelog

Public numbering is **0.2.0**.

## Unreleased

Skill install contract v1: one real copy in `.agents/skills`, Claude adapter symlink only, `doctor.sh` lists duplicates and `--fix` moves owned leftovers to `.agents/.skill-trash/`.

- Install docs: copy-paste agent prompt, then `npx skills add pedroknigge/arquitectura-software-analyzer -g -y` without `--copy`. Manual clone goes to `~/.agents/skills/arquitectura-software-analyzer` only.
- Removed instructions that cloned into `~/.grok/skills/` or `~/.fx/skills/` or copied the skill into each agent folder.
- Vendored `doctor.sh` (`skill-place.sh`) with `install`, `cleanup_legacy`, `doctor`, and `uninstall`.
- E2E: `tests/test_doctor.sh`.

## 0.2.0

Sharper agent contract: less token waste, clearer when-not, stronger evidence pointer, parse-safe language.

- Progressive principles load: always `scoring.md` before numbers; load `principles.md` by section/group; full-file only if partial-read impossible.
- Parallelism gate: fan-out only when Deep **and** `host_supports_agents`; group slices; Quick never fans out; `score_report.py` once after merge.
- Deep/Quick evidence wording points at `references/scoring.md` gates — no numeric anchors in `SKILL.md`.
- Expanded When NOT (security, perf-only, PR review, greenfield, implement-refactor, diagram-only, SBOM, yes/no Clean without 15-score). Description negative triggers.
- Language: Principle column = CANONICAL verbatim from `scoring.md`; anti-translate example for section titles.
- Report skeleton removed from `SKILL.md` → pointer to `references/report_template.md` only.

## 0.1.0

Portable GitHub product (Fase 0), deterministic scoring contract (Fase 1), and evals/HTML/action packaging (Fase 2).

- Scanner path is portable: `python3 <this-skill>/scripts/project_scanner.py <path> --json`. Agents never hardcode `~/.claude/skills/…`. Host dirs include `~/.agents/skills/`, `~/.claude/skills/`, `~/.grok/skills/`, or the clone.
- `SKILL.md` frontmatter: MIT, Python 3.9+, version `0.1.0`, English use-when plus bilingual triggers.
- When NOT to use: production-readiness → `vibe-proof-auditor`; docs vs code → `documentation-manager`; layer/ArkGate enforcement → `ark-*`. This skill ranks architecture principles.
- Deep is default. Quick only when the user explicitly asks for a short pass (`quick`, or an equivalent such as `rápido`). File count does not switch modes.
- Skill body is English. Report narrative matches the request language; section titles, principle names, and rank tokens stay English. No auto-commit.
- Skill discovery announces installed version/path and suggests `npx skills update` when local < published 0.1.0. No silent auto-patch.
- One home per fact: overall formula, rank bands, 0–10 scale, and “simple average is the contract” live only in `references/scoring.md`. Principle definitions stay in `references/principles.md`. Report skeleton in `references/report_template.md`.
- `scripts/score_report.py` recomputes overall (mean of the 15 integers, one decimal, half up) and rank. Does not invent principle scores. Exit 0/1/2. `--json` writes structured JSON.
- Reports land at the audited project root: `arquitectura-audit-report.md`, `.json`, `.html`. HTML via `scripts/render-report.py` (styles only; does not score). Open HTML only on an interactive TTY with `CI` unset.
- Tests (`unittest`, stdlib) for the scanner, scorer, renderer, and compare-eval. CI: SHA-pinned checkout/setup-python, Python 3.12, `py_compile`, `unittest discover`, gitleaks.
- `evals/`: planted `god-module`, `hexagonal-ok`, `anemic-django` fixtures plus floor/ceiling manifests. `scripts/compare-eval.py` checks those bounds and `--baseline` diffs new low scores. CI does not spawn agents.
- Composite action `arquitectura-score` (`action.yml`) runs `score_report.py`.
- Worked example: `references/example-report.md` and `docs/example-report.html`.
- ADR `docs/adr/0001-html-render-does-not-score.md`.
- Dropped `legacy-grok-2026-06-27/` from the public tree (original Grok snapshot).
- Install: `npx skills add pedroknigge/arquitectura-software-analyzer -g -y`.
