# Report Template for Arquitectura Software Analyzer

Use this exact structure for the final report (Deep Mode). Keep language matching the user (Spanish or English).

## 1. Executive Summary
- **Project**: [path or name]
- **Overall Score**: X.X / 10
- **Rank**: Excellent / Good / Fair / Poor
- **Verdict**: 1-3 sentences summarizing architectural health and main recommendation.

## 2. Quantitative Snapshot
(From project_scanner.py)
- Languages & estimated LOC: ...
- Frameworks / Stack: ...
- Test ratio: ...
- Top hotspots (files >400 LOC or largest by LOC): ...
- Architecture folders present: ...
- Documentation signals: README / docs / ADRs
- Other notable metrics (imports, infra, monorepo...): ...

## 3. Scorecard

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

## 4. Strengths
- (3-5 bullets with concrete file/path evidence)

## 5. Weaknesses & Risks
- (Prioritized, with impact)

## 6. Prioritized Roadmap
### P0 – Quick Wins (high leverage, low effort)
- ...

### P1
- ...

### P2 – Strategic
- ...
(For each item: what / why / effort S-M-L)

## 7. Domain / Stack Specific Notes
(AI/agent systems, framework-specific patterns, monorepo concerns, etc.)

## 8. Visual Suggestions
- Recommend C4 Context / Container / Component diagrams.
- Offer Mermaid code if useful.

---
After the report offer: deeper dive on any principle, concrete refactor proposal, diagram generation, or migration plan.
