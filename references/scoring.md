# Scoring

Single home for the **0–10 scale**, **overall formula**, and **rank bands**. Principle definitions and per-principle evidence anchors live in `references/principles.md`. Report shape lives in `references/report_template.md`. Verdict-style production gates are out of scope (use `vibe-proof-auditor`).

Do not copy these numbers into `SKILL.md`. Agents must not invent weights, ranks, or overall arithmetic.

## Fifteen scored principles

Integer **0–10** per principle. The agent classifies evidence; `scripts/score_report.py` does not invent principle scores.

| # | Canonical name |
|---|----------------|
| 1 | Separation of Concerns |
| 2 | High Cohesion |
| 3 | Low Coupling |
| 4 | Single Responsibility (Arch) |
| 5 | Dependency Inversion & IoC |
| 6 | Open/Closed |
| 7 | Encapsulation & Abstraction |
| 8 | Modularity, Reusability & Composability |
| 9 | Scalability, Performance & Efficiency |
| 10 | Resilience, Fault Tolerance & Reliability |
| 11 | Security by Design |
| 12 | Maintainability, Evolvability & Tech Debt |
| 13 | Testability & Observability |
| 14 | Domain Alignment & Business Logic Separation |
| 15 | Stack-Specific Best Practices |

All 15 are required. Missing principles are a census error (`score_report.py` exits 1). Do not drop a principle as N/A to raise the average. Thin or missing evidence: follow **Evidence gates** below — do not invent files.

## Scale (principle 0–10)

| Score | Meaning |
|-------|---------|
| 9–10 | Exemplary |
| 7–8 | Strong |
| 5–6 | Adequate with gaps |
| 3–4 | Significant issues |
| 0–2 | Major violations / absent |

Per-principle “what 9 vs 2 looks like” stays in `references/principles.md`. This table is the shared language for the integer.

## Overall (simple average — the contract)

`overall = (sum of the 15 integer scores) / 15` to **one decimal**, **half up**.

There are **no weights**. Optional or “light” weighting is **not used**. Agents must not reweight Maintainability, Domain Alignment, or any other principle. Context (prototype vs mature platform) may change the **prose** and how strictly anchors are applied; it must not change the formula.

`scripts/score_report.py` recomputes overall from the 15 integers. The renderer does not.

## Rank bands

Rank tokens are English even when the narrative is in another language. Do not invent aliases. Section titles, header keys, and scorecard principle names also stay English so `scripts/score_report.py` can parse the file.

| Overall | Rank |
|---------|------|
| ≥ 8.5 | Excellent |
| 7.0–8.4 | Good |
| 5.5–6.9 | Fair |
| ≤ 5.4 | Poor |

Edges (inclusive): **8.5** Excellent, **7.0** Good, **5.5** Fair, **5.4** Poor.

## Evidence gates (Deep vs Quick)

Numbers for evidence honesty live **here** (and in tooling that reads this contract). Do not invent alternate floors, caps, or path rules in `SKILL.md`.

### Path-like token

A Key Evidence cell has a **path-like token** if it contains at least one of:

- a `/` inside a path segment (e.g. `src/api/invoices.py`, `app/domain/Order.php`), or
- a backtick-wrapped path-like string (e.g. `` `src/api/invoices.py` ``).

Prose without a path (“looks layered”, “good DI”) does **not** satisfy the token rule. Do not invent files to mint a token.

### Covered principle

If the scorecard’s Key Evidence cell for a principle is non-empty, that principle is **covered**.

`coverage = covered / 15`, published as an integer percent, half up.

Coverage is **not** a rank input and does **not** change overall. If the header omits Evidence coverage, `score_report.py` does not fail for that omission alone.

### Deep (default)

- Every principle’s Key Evidence must be **non-empty** and contain **≥1 path-like token**. Prefer **1–3** real paths under the audited root.
- Target: **15/15** covered (**100%**). Machine gate under `Audit mode: Deep` or `score_report.py --require-evidence`: any empty Key Evidence cell → fail (exit 1). Sister tooling may also reject cells that lack a path-like token.
- If evidence is thin (path exists but does not support a high score): score **≤4**, state **thin evidence** in the cell or recommendation, and still keep the path-like token. Do not leave the cell empty to dodge the gate.

### Quick (explicit short pass only)

- Still score all **15** principles with integer 0–10.
- Abbreviated evidence: **≥1 path-like token** per principle + a short recommendation is enough. Do not omit the Key Evidence column.
- Empty Key Evidence is still dishonest; score **≤4** and say **thin evidence** if you cannot cite a path. Soft tooling may not hard-fail Quick the way Deep/`--require-evidence` does — agents must still follow this section.

## Score census (optional)

Count how many of the 15 fall in 9–10 / 7–8 / 5–6 / 3–4 / 0–2. Report-only; not an input to overall.

## Worked example

`references/example-report.md` (InvoiceForge). Fifteen integers sum to **96** → `overall = 96 / 15 = 6.4` → **Fair**.
