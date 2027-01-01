# Arquitectura Software Analyzer

**Score a local codebase 0–10 against 15 architecture principles.**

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

Pre-1.0 (`0.1.0`). An Agent Skill with a deterministic scorer. Not a production certification and not a layer linter.

The agent inspects a local tree, runs `scripts/project_scanner.py`, scores fifteen principles (SoC, coupling, cohesion, DIP, DDD, …), and writes a scorecard. `scripts/score_report.py` recomputes overall (simple average) and rank. The HTML renderer styles the markdown; it does not score.

Ranks stay English: **Excellent** · **Good** · **Fair** · **Poor**.

Install once. It lands in every coding agent the [Skills CLI](https://github.com/vercel-labs/skills) finds (Grok, Claude Code, Cursor, Codex, Windsurf, Copilot, Gemini CLI, fx, and 70+ more).

## 📦 Install (all your agents, all projects)

```bash
npx skills add pedroknigge/arquitectura-software-analyzer -g -y
```

`-g` = global (home directory, every project). Omit it to install only in the current repo. `-y` skips prompts. The CLI auto-detects installed agents and **symlinks** them to one copy, so updates are a single pull.

This repo is a valid Agent Skill (`SKILL.md` at the root) per [agentskills.io](https://agentskills.io/specification).

## 🔄 Update

```bash
npx skills update arquitectura-software-analyzer -g -y
```

Or update every installed skill:

```bash
npx skills update -g -y
```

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

```bash
git clone https://github.com/pedroknigge/arquitectura-software-analyzer.git ~/.grok/skills/arquitectura-software-analyzer
```

Symlink or copy that folder into the skills directory of each agent you use (`~/.claude/skills/`, `~/.cursor/skills/`, `~/.codex/skills/`, `~/.agents/skills/`, …). Prefer `npx skills add` so updates stay one command.

### fx

[fx](https://fx.sh/docs/capabilities/skills) (Vercel, stable 0.0.21) loads `~/.agents/skills/` and `~/.fx/skills/`. Copy the skill folder into one of those roots. Do not symlink: fx does not follow links in `~/.fx/skills/`.

```bash
git clone https://github.com/pedroknigge/arquitectura-software-analyzer.git ~/.agents/skills/arquitectura-software-analyzer
# or
git clone https://github.com/pedroknigge/arquitectura-software-analyzer.git ~/.fx/skills/arquitectura-software-analyzer
```

Or with the Skills CLI (copies into `~/.agents/skills/`):

```bash
npx skills add pedroknigge/arquitectura-software-analyzer -a fx -g -y
```

Invoke with `$arquitectura-software-analyzer`.

## 🗂 Layout

```
arquitectura-software-analyzer/
├── SKILL.md                      # Agent prompt
├── README.md
├── CHANGELOG.md
├── VERSION
├── LICENSE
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
```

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

## 🔗 Related skills

- Production-readiness / anti-vibe / listo para prod → `vibe-proof-auditor`
- Docs vs code / AGENTS.md hub → `documentation-manager`
- Enforce layers / ArkGate gates → `ark-*`

## 📜 License

MIT
