# Arquitectura Software Analyzer

**Score a local codebase 0–10 against 15 architecture principles.**

Website: [https://pedroknigge.github.io/arquitectura-software-analyzer/](https://pedroknigge.github.io/arquitectura-software-analyzer/)

```bash
npx skills add pedroknigge/arquitectura-software-analyzer -g -y
```

[![skills.sh](https://skills.sh/b/pedroknigge/arquitectura-software-analyzer)](https://skills.sh/pedroknigge/arquitectura-software-analyzer)

```
    ┌─────────────────────────────────┐
    │  ▓▓▓▓   presentation            │
    │  ▒▒▒▒   application             │
    │  ░░░░   domain                  │
    │  ████   infrastructure          │
    └─────────────────────────────────┘
           a r q u i t e c t u r a
              ── analyzer ──
         rank the layers, not the vibes
```

Pre-1.0 (`0.2.0`). An Agent Skill with a deterministic scorer. Not a production certification and not a layer linter.

The agent inspects a local tree, runs `scripts/project_scanner.py`, scores fifteen principles (SoC, coupling, cohesion, DIP, DDD, …), and writes a scorecard. `scripts/score_report.py` recomputes overall (simple average) and rank. The HTML renderer styles the markdown; it does not score.

Ranks stay English: **Excellent** · **Good** · **Fair** · **Poor**.

Install once. One real copy lives in `~/.agents/skills/arquitectura-software-analyzer`. Agents that read that tree (Grok, Cursor, Codex, Windsurf, Copilot, Gemini CLI, fx, and others) load it from there. Claude Code gets a symlink adapter.

## 📦 Install (all your agents, all projects)

Paste this into your coding agent:

```
Install arquitectura-software-analyzer for this machine. Prefer `npx skills add pedroknigge/arquitectura-software-analyzer -g -y` without `--copy`. Keep one real copy at `~/.agents/skills/arquitectura-software-analyzer`. Do not clone or copy it into any other agent folder. Claude Code uses a symlink adapter under `~/.claude/skills/` that points at the canonical copy. After install, run `bash doctor.sh` from the skill directory. If doctor reports duplicates, run `bash doctor.sh --fix`. Invoke as `/arquitectura-software-analyzer`, or `$arquitectura-software-analyzer` in fx.
```

Then run the matching platform command:

```bash
npx skills add pedroknigge/arquitectura-software-analyzer -g -y
```

`-g` = global (home directory, every project). Omit it to install only in the current repo. `-y` skips prompts. Do **not** pass `--copy`: copies in agent folders become duplicates. After the CLI finishes, check placement:

```bash
bash ~/.agents/skills/arquitectura-software-analyzer/doctor.sh
```

This repo is a valid Agent Skill (`SKILL.md` at the root) per [agentskills.io](https://agentskills.io/specification).

## 🔄 Update

```bash
npx skills update arquitectura-software-analyzer -g -y
bash ~/.agents/skills/arquitectura-software-analyzer/doctor.sh
```

Or update every installed skill:

```bash
npx skills update -g -y
```

If doctor reports duplicates, run `bash ~/.agents/skills/arquitectura-software-analyzer/doctor.sh --fix`.

## 🧭 Use

In any supported agent:

- `/arquitectura-software-analyzer`
- `$arquitectura-software-analyzer` (fx)
- “analiza este repo”
- “rankea la arquitectura”
- “architecture analyzer”
- “deep architecture review”
- “score de SoC coupling cohesion maintainability”

Point it at a project path. Deep mode is the default. Say “quick” (or an equivalent such as “rápido”) for a short pass (file count does not switch modes). If the host can spawn parallel agents, Deep fans out independent principle groups; overall and rank are computed **once** by `score_report.py`.

The skill body is English. The report **narrative** matches the user’s language; section titles, principle names, and rank tokens stay English so the scorer can parse the file.

Every pass writes markdown + JSON at the audited project root (HTML opens only on an interactive TTY):

- `arquitectura-audit-report.md` — 📋 evidence report
- `arquitectura-audit-report.json` — 🧮 computed overall / rank / scores
- `arquitectura-audit-report.html` — 🖥 styled twin

`scripts/score_report.py` recomputes the math. `scripts/compare-eval.py --baseline` diffs new low scores.

Planted fixtures: `evals/`. Worked HTML: `docs/example-report.html`.

## ⚡ One-off without installing

```bash
npx skills use pedroknigge/arquitectura-software-analyzer
```

## 📁 Manual copy (no Node)

Clone into the canonical skills directory only:

```bash
git clone https://github.com/pedroknigge/arquitectura-software-analyzer.git ~/.agents/skills/arquitectura-software-analyzer
bash ~/.agents/skills/arquitectura-software-analyzer/doctor.sh
```

`doctor.sh` is a dry run. If it reports duplicates or a missing Claude adapter, clean them:

```bash
bash ~/.agents/skills/arquitectura-software-analyzer/doctor.sh --fix
```

Project scope (current repo):

```bash
git clone https://github.com/pedroknigge/arquitectura-software-analyzer.git .agents/skills/arquitectura-software-analyzer
bash .agents/skills/arquitectura-software-analyzer/doctor.sh --project
```

[fx](https://fx.sh/docs/capabilities/skills) reads `~/.agents/skills/` (and project `.agents/skills/`). Invoke with `$arquitectura-software-analyzer`. Two folders with the same name make `$name` load neither, so keep a single canonical copy.

## 🩺 Doctor

```bash
bash doctor.sh                  # dry run; lists duplicates; writes nothing
bash doctor.sh --json           # same report as JSON
bash doctor.sh --fix            # move owned duplicates into trash; create the Claude adapter if needed
bash doctor.sh --project        # scan the current project instead of $HOME
```

Exit codes: `0` clean, `1` findings, `2` usage error.

`--fix` **moves** (never deletes) owned copies and leftover links into:

- global: `~/.agents/.skill-trash/<YYYYmmdd-HHMMSS>/…`
- project: `<project>/.agents/.skill-trash/<YYYYmmdd-HHMMSS>/…`

Restore a moved path by moving it back out of that trash folder. Foreign folders (different frontmatter `name:`, or no `SKILL.md`) and unrelated skills are never touched. A second `--fix` is a no-op.

## 🗂 Layout

```
arquitectura-software-analyzer/
├── SKILL.md                      # Agent prompt
├── README.md
├── CHANGELOG.md
├── VERSION
├── LICENSE
├── doctor.sh                     # Placement doctor (skill install contract v1)
├── action.yml                    # Composite: score_report.py
├── scripts/
│   ├── project_scanner.py        # Languages, LOC, stack, hotspots
│   ├── score_report.py           # Overall + rank from 15 integers; --json
│   ├── compare-eval.py           # expected.json vs report JSON; --baseline
│   ├── report_parse.py           # Shared markdown parse (not HTML)
│   ├── report_theme.py           # HTML CSS theme
│   └── render-report.py          # Markdown → HTML (no scores)
├── evals/                        # Planted fixtures + expected manifests
├── tests/
├── site/                         # GitHub Pages landing page (not skill runtime)
├── references/
│   ├── principles.md             # Definitions (only home)
│   ├── scoring.md                # Formula, scale, rank bands
│   ├── report_template.md        # Report skeleton
│   ├── skill-discovery.md        # Install path / upgrade
│   └── example-report.md         # Worked report
└── docs/adr/
    └── 0001-html-render-does-not-score.md
```

Python **3.9+**. Scripts are stdlib only.

```bash
python3 -m py_compile scripts/project_scanner.py scripts/score_report.py scripts/compare-eval.py scripts/render-report.py scripts/report_parse.py scripts/report_theme.py
python3 -m unittest discover -s tests -v
bash tests/test_doctor.sh
```

Site checks (stdlib only):

```bash
python3 -m unittest tests.test_site -v
```

GitHub Pages publishes `site/` from `.github/workflows/pages.yml` after Pages is enabled with Source: GitHub Actions. If this repository is later connected to Vercel, Vercel can optionally run the same site-check command as its `buildCommand`, with `site` as the output directory. That option does not replace GitHub Actions or change hosting by itself.

## 📐 Contract (do not restate numbers here)

| Fact | Home |
|------|------|
| Principle definitions, indicators, anti-patterns, per-principle anchors | `references/principles.md` |
| 0–10 scale, simple-average overall, rank bands | `references/scoring.md` |
| Report skeleton | `references/report_template.md` |
| Report format | `SKILL.md` |
| Overall / rank recompute | `scripts/score_report.py` |
| HTML render | `scripts/render-report.py` |
| HTML render does not score | `docs/adr/0001-html-render-does-not-score.md` |
| One worked report | `references/example-report.md` (`docs/example-report.html`) |
| Planted evals | `evals/` |
| Floors / ceilings / baseline | `scripts/compare-eval.py` |
| Install path / upgrade | `references/skill-discovery.md` |
| Placement doctor / duplicate cleanup | `doctor.sh` |

## 🔗 Related skills

- Production-readiness / anti-vibe / listo para prod → `vibe-proof-auditor`
- Docs vs code / AGENTS.md hub → `documentation-manager`
- Enforce layers / ArkGate gates → `ark-*`

## 📜 License

MIT
