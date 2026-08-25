# Evals

Three planted fixtures plus expected score **floors/ceilings**. The agent still classifies evidence. These files measure whether a competent pass lands in the right band (god module scores low on SoC/cohesion/SRP; hexagonal scores high on those). Scanner architecture-folder detection skips `evals/` and `tests/fixtures/` so planted layers are not reported as product architecture.

## Fixtures

| Dir | Planted | Expected |
|-----|---------|----------|
| `fixtures/god-module` | One module mixing HTTP + SQL + tax/business rules | SoC, cohesion, SRP **ceilings** (must be low) |
| `fixtures/hexagonal-ok` | Ports/adapters, tests, DIP-ish layout | SoC, cohesion, coupling, DIP, SRP **floors** (must be high) |
| `fixtures/anemic-django` | Fat Django-like models, behavior in signals/views | Domain alignment, cohesion **ceilings** |

## Run (after an agent audit)

```bash
python3 scripts/score_report.py arquitectura-audit-report.md --json report.json
python3 scripts/compare-eval.py evals/expected/god-module.json report.json
```

Baseline (fail only on new low principle scores):

```bash
python3 scripts/compare-eval.py --baseline previous.json report.json
```

CI does **not** spawn coding agents. CI tests the scanner, `score_report.py`, the renderer, and the compare-eval contract. Inter-model recall is a later gate, not a 0.1.0 one.
