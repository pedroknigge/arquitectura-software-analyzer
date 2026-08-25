---
name: arquitectura-software-analyzer
description: Use for analyzing a local software repository directory or codebase to evaluate and rank its compliance with core software architecture principles — provide the absolute or relative path to the project root. Triggers include analiza este repo, rankea la arquitectura de este software, evalúa principios de arquitectura en [proyecto], score de SoC coupling cohesion maintainability para este código, arquitectura analyzer, improve architecture of this code, analyze software architecture, deep architecture review.
---

# Arquitectura Software Analyzer

## Overview

This skill performs a rigorous, evidence-based, principle-driven architecture analysis of any local software project. It combines quantitative metrics from an automated scanner with qualitative inspection of structure, boundaries, and code patterns, then scores the project 0-10 against 15 foundational architecture principles. The output is a clear scorecard, strengths/weaknesses, and a prioritized actionable roadmap.

It works for any stack or size: web apps, microservices, monorepos, AI agents / multi-agent systems, libraries, CLI tools, polyglot systems, backend services, full-stack applications, etc.

Always prefer Deep Mode unless the user requests Quick Mode or the project is very small.

## Core Principles

The analysis evaluates these 15 principles (full definitions, indicators, anti-patterns, detection guidance and scoring anchors are in `references/principles.md`):

1. Separation of Concerns (SoC)
2. High Cohesion within Components
3. Low Coupling between Components
4. Single Responsibility at Architectural Level
5. Dependency Inversion (DIP) & Inversion of Control
6. Open/Closed Principle (Extensibility)
7. Encapsulation, Abstraction & Information Hiding
8. Modularity, Reusability & Composability
9. Scalability, Performance & Resource Efficiency
10. Resilience, Fault Tolerance & Reliability
11. Security by Design
12. Maintainability, Evolvability & Technical Debt Management
13. Testability & Observability
14. Domain Alignment & Business Logic Separation (DDD-oriented + agentic systems)
15. Adherence to Stack-Specific Best Practices & Standards

## Modes

- **Deep Mode** (default): Full 15-principle analysis with multiple pieces of evidence per principle, targeted file reads, detailed roadmap. Use for medium/large projects or when quality matters.
- **Quick Mode**: Triggered by "rápido", "quick analysis", "overview", or when scanner reports very small project (< ~30-50 source files). Scanner + structure + scores with abbreviated evidence + condensed report. Still covers all principles but lighter.

## Instructions

Follow this workflow strictly. Be thorough, evidence-based, and first-principles oriented. Never hallucinate file contents or structure — always inspect with tools. Cite specific paths.

### Step 1: Path Confirmation + Mandatory Scanner Run
1. Confirm or ask for the absolute/relative path to the project root.
2. If the user gives a GitHub URL, tell them to clone it locally first (environment usually has no git network access for arbitrary repos) and provide the local path.
3. **Immediately run the enhanced scanner**:
   ```bash
   python ~/.claude/skills/arquitectura-software-analyzer/scripts/project_scanner.py <path> [--json] [--max-depth 4] [--top-n 15]
   ```
4. Capture the full output. This becomes the Quantitative Snapshot.
5. From the scanner results extract and note:
   - Dominant languages + estimated LOC (`languages_by_loc`)
   - Detected frameworks / package managers (`frameworks_and_stack`)
   - Test ratio (`test_ratio`)
   - Largest files / potential god modules (`largest_files_by_loc`, `files_over_400_loc`)
   - Architecture-relevant directories (`architecture_folders`)
   - Documentation signals (`documentation`)
   - Any import/coupling hints (`python_import_hints`)
6. Decide mode (Deep vs Quick) based on size + user request. For large projects, use scanner hotspots to prioritize which modules to inspect deeply.

### Step 2: Structure, Components & Boundary Mapping
- Use scanner + `ls`, `find`, `tree` (if available) to map high-level structure.
- Identify entry points, config, main packages/modules, suspected style (layered, hexagonal/clean, modular monolith, microservices, event-driven, agent orchestration, etc.).
- For Deep Mode: read 5-12 key files (largest by LOC, entry points, domain-looking modules, infrastructure adapters, DI/config, main use-case handlers).
- Note data flows, external integrations (DBs, APIs, LLM providers, third-party services, domain-specific engines), and potential bottlenecks or leakage points.
- Detect monorepo / polyglot indicators and handle accordingly (analyze core packages first or per major workspace).

### Step 3: Principle-by-Principle Scoring
For each of the 15 principles (in order):
- Re-read the relevant section in `references/principles.md` (including the modern/AI-native guidance).
- Gather evidence:
  - Quantitative from scanner (LOC distribution, test ratio, framework detection, hotspots) — especially useful for principles 2, 4, 8, 12, 13, 15.
  - Qualitative via grep and targeted reads (imports, class structure, error handling, DI patterns, validation, etc.).
- Assign integer 0-10 using the anchors in principles.md.
  - 9-10 Exemplary
  - 7-8 Strong
  - 5-6 Adequate with gaps
  - 3-4 Significant issues
  - 0-2 Major violations / absent
- For each principle provide:
  - Score
  - 1-3 specific pieces of evidence (file paths + brief description or short quote)
  - Brief justification
  - One concrete recommendation
- Context weighting: Adjust expectations by project size, purpose, and maturity (a short prototype vs a multi-year production system). For AI/agent or multi-domain systems, pay special attention to tool/agent boundaries, state/memory isolation, prompt & config management, orchestration vs pure domain logic, and anti-corruption layers (especially principles 5, 8, 13, 14).
- If evidence is insufficient for a principle, note it and score conservatively.

### Step 4: Overall Scoring and Ranking
- Overall score = average of the 15 (or lightly weighted if clear domain priorities, e.g. higher weight on Maintainability + Domain Alignment + Resilience for complex multi-domain systems). Document any weighting.
- Qualitative rank:
  - 8.5+ : Excellent / World-class
  - 7.0–8.4 : Good / Solid and maintainable
  - 5.5–6.9 : Fair / Functional but needs targeted work
  - <5.5 : Poor / High technical debt — prioritize improvements
- Top 3 strengths and top 3 critical weaknesses.
- Note any strong emergent patterns or anti-patterns (Big Ball of Mud, over-engineering, anemic domain, god agents, etc.).

### Step 5: Final Report
Produce a clean Markdown report following the structure in `references/report_template.md` (or exactly these sections):

1. **Executive Summary**
   - Project path / name
   - Overall score X.X/10 — Rank: [Excellent/Good/Fair/Poor]
   - 1-3 sentence verdict

2. **Quantitative Snapshot**
   - From scanner: languages + LOC, frameworks, test ratio, top hotspots, infra/docs presence. Keep concise.

3. **Scorecard**
   | # | Principle | Score | Key Evidence | Recommendation |
   |---|-----------|-------|--------------|----------------|
   | 1 | Separation of Concerns | 7 | ... | ... |
   ... (all 15)

4. **Strengths**
   - Bullet list (3-5) with concrete examples

5. **Weaknesses & Risks**
   - Prioritized bullet list with impact

6. **Prioritized Roadmap**
   - P0 (quick wins, high leverage, low effort)
   - P1
   - P2 (strategic / larger refactors)
   - For each: what, why, rough effort (S/M/L)

7. **Domain / Stack Specific Notes**
   - Tailored observations (AI/agent systems, framework-specific patterns, monorepo concerns, etc.)

8. **Visual Suggestions**
   - Recommend C4 (Context / Container / Component) or other diagrams. Offer to generate Mermaid if useful.

After the report, offer follow-ups: "profundiza en principio X", "propón refactor concreto para Y", "genera diagrama C4", migration plan, etc.

## Additional Guidance
- Always use `references/principles.md` as the authoritative scoring criteria (including the modern AI-native additions).
- The enhanced scanner in `scripts/project_scanner.py` is mandatory in Step 1 and provides critical quantitative grounding.
- For very large or monorepo projects: focus analysis on the core product packages first; note secondary packages briefly.
- Polyglot projects: score primarily on the dominant language/stack while noting consistency across languages.
- Output language: Match the user's language (Spanish if the query is in Spanish; otherwise English). Keep the report professional, structured, and constructive.
- Be honest and evidence-based. Prefer concrete file references over vague statements. Focus recommendations on high-leverage changes that improve cohesion, reduce unnecessary complexity, and enhance long-term evolvability.
- See `references/report_template.md` for the preferred report skeleton.

## Usage Notes
- Best on readable source code.
- Analysis stays local.
- The skill is iterative: after the initial report the user can request deeper dives on any principle, module, or a concrete refactor plan.
