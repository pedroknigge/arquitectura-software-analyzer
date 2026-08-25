# Report Template for Arquitectura Software Analyzer

Use this exact structure. Section titles, header keys, principle names, and rank tokens stay **English** (the scorer parses them). Write the narrative (verdict, evidence, recommendations, roadmap) in the language of the request. Rank tokens: `Excellent` / `Good` / `Fair` / `Poor` — `references/scoring.md`. Numbers live only in `references/` — never invent them.

```markdown
# Arquitectura Software Analyzer Report

**Project:** [path]
**Date:** [today]
**Audit mode:** [Deep / Quick]
**Overall Score:** X.X / 10
**Rank:** [Excellent | Good | Fair | Poor]
**Evidence coverage:** NN%

## Executive Summary
- 3 strengths
- 3 critical weaknesses
- 1–2 sentence verdict (copy the Rank header computed by `score_report.py`; do not invent a second rank)

## Quantitative Snapshot
(From project_scanner.py — real output only)
- Languages & estimated LOC: ...
- Frameworks / Stack: ...
- Test ratio: ...
- Top hotspots (files >400 LOC or largest by LOC): ...
- Architecture folders present: ...
- Documentation signals: README / docs / ADRs

## Score census
| Band | Count |
|------|-------|
| 9–10 | |
| 7–8 | |
| 5–6 | |
| 3–4 | |
| 0–2 | |

Counts must sum to 15.

## Scorecard

| # | Principle | Score (0-10) | Key Evidence | Recommendation |
|---|-----------|--------------|--------------|----------------|
| 1 | Separation of Concerns | | | |
| 2 | High Cohesion | | | |
| 3 | Low Coupling | | | |
| 4 | Single Responsibility (Arch) | | | |
| 5 | Dependency Inversion & IoC | | | |
| 6 | Open/Closed | | | |
| 7 | Encapsulation & Abstraction | | | |
| 8 | Modularity, Reusability & Composability | | | |
| 9 | Scalability, Performance & Efficiency | | | |
| 10 | Resilience, Fault Tolerance & Reliability | | | |
| 11 | Security by Design | | | |
| 12 | Maintainability, Evolvability & Tech Debt | | | |
| 13 | Testability & Observability | | | |
| 14 | Domain Alignment & Business Logic Separation | | | |
| 15 | Stack-Specific Best Practices | | | |

Scores are integers 0–10. Empty evidence → score conservatively; do not invent files. `scripts/score_report.py` recomputes overall and rank from this table.

## Strengths
- (3–5 bullets with concrete file/path evidence)

## Weaknesses & Risks
- (Prioritized, with impact)

## Prioritized Roadmap
### P0 – Quick Wins (high leverage, low effort)
- ...

### P1
- ...

### P2 – Strategic
- ...
(For each item: what / why / effort S-M-L)

## Domain / Stack Specific Notes
(AI/agent systems, framework-specific patterns, monorepo concerns, etc.)

## Visual Suggestions
- Recommend C4 Context / Container / Component diagrams.
- Offer Mermaid code if useful.
```

After the report offer: deeper dive on any principle, concrete refactor proposal, diagram generation, or migration plan.
