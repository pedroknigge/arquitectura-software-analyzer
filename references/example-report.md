# Arquitectura Software Analyzer Report

**Project:** `/Users/demo/invoiceforge`
**Date:** 2026-08-25
**Audit mode:** Deep
**Overall Score:** 6.4 / 10
**Rank:** Fair
**Evidence coverage:** 100%

Worked example for the formula in `references/scoring.md` (InvoiceForge, fictional FastAPI + SQLAlchemy invoicing API). Integers sum to 96 → 96 / 15 = 6.4 → Fair.

## Executive Summary

- Strengths: idiomatic FastAPI layout; parameterized queries; tests cover the happy path of issue/void.
- Weaknesses: `src/api/invoices.py` mixes HTTP, SQL, and tax rules; no ports for persistence; domain objects are dataclasses without invariants.
- Verdict: functional modular monolith with identifiable layers, but SoC and SRP are leaking through one god module. Targeted extraction beats a rewrite.

## Quantitative Snapshot

- Languages: Python ~4.8k LOC, YAML, Markdown
- Stack: FastAPI, SQLAlchemy, Pydantic, Alembic, pytest (from scanner `frameworks_and_stack`)
- Test ratio: 0.18 (11 test files / 61 source files)
- Hotspots: `src/api/invoices.py` 612 LOC; `src/models.py` 440 LOC
- Folders: `src/api/`, `src/services/`, `src/models.py`, `alembic/`, `tests/`
- Docs: README yes; `docs/` no; ADRs no

## Score census

| Band | Count |
|------|-------|
| 9–10 | 0 |
| 7–8 | 6 |
| 5–6 | 9 |
| 3–4 | 0 |
| 0–2 | 0 |

## Scorecard

| # | Principle | Score (0-10) | Key Evidence | Recommendation |
|---|-----------|--------------|--------------|----------------|
| 1 | Separation of Concerns | 6 | `src/api/invoices.py` handles routes, tax, and `session.execute` | Extract tax + persistence from the router |
| 2 | High Cohesion | 6 | `src/services/billing.py` also sends email and PDF | Split billing vs notify vs render |
| 3 | Low Coupling | 6 | Routers import `src.models.Invoice` ORM class directly | Depend on a repository port |
| 4 | Single Responsibility (Arch) | 5 | `invoices.py` 612 LOC is the issue/void/pay/credit path | One use-case module per action |
| 5 | Dependency Inversion & IoC | 6 | FastAPI `Depends` for DB session only; no domain ports | Port + adapter for InvoiceRepository |
| 6 | Open/Closed | 6 | Tax rates are `if country ==` in `invoices.py` | Strategy map keyed by country |
| 7 | Encapsulation & Abstraction | 7 | Pydantic schemas hide ORM on the wire; models still leak in services | Return domain types from the repo |
| 8 | Modularity, Reusability & Composability | 7 | `src/services/pdf.py` reused by invoice and credit-note | Keep; stop copying tax helpers |
| 9 | Scalability, Performance & Efficiency | 7 | List endpoint paginates; no N+1 on line items (joinedload) | Add a queue for PDF generation |
| 10 | Resilience, Fault Tolerance & Reliability | 6 | Timeouts on Stripe; no retry/backoff on PDF worker | Retry with jitter; outbox for email |
| 11 | Security by Design | 7 | JWT on routes; parameterized SQL; secrets in env | Add object-level check on `GET /invoices/{id}` |
| 12 | Maintainability, Evolvability & Tech Debt | 6 | Consistent ruff/mypy; 612-line hotspot; no ADRs | Split hotspot; one ADR for tax |
| 13 | Testability & Observability | 7 | pytest on issue/void; structlog request ids; no traces | Contract tests for the repo port |
| 14 | Domain Alignment & Business Logic Separation | 6 | `Invoice` is a dataclass; void/pay rules live in the router | Move invariants onto the aggregate |
| 15 | Stack-Specific Best Practices | 8 | FastAPI routers, Pydantic v2, Alembic, `Depends` | Keep; drop starlette raw `Request` in one handler |

## Strengths

- `src/main.py` composition is a normal FastAPI app; lint and type-check run in CI.
- `GET /invoices` uses `joinedload(Invoice.lines)` and limit/offset (`src/api/invoices.py`).
- Secrets are not in the tree; `.env.example` lists `DATABASE_URL` and `STRIPE_SECRET`.

## Weaknesses & Risks

- Tax, HTTP, and SQL share `src/api/invoices.py` — every new country or payment path edits the same file.
- `GET /invoices/{id}` loads by primary key with no `org_id` predicate.
- Domain language (`void`, `credit note`, `tax exclusive`) exists in comments more than in types.

## Prioritized Roadmap

### P0 – Quick Wins (high leverage, low effort)

- Extract `TaxPolicy` from `invoices.py` (S). Why: stops the file from growing on every country.
- Filter invoice fetch by `org_id` from the JWT (S). Why: tenancy leak.

### P1

- Introduce `InvoiceRepository` port + SQLAlchemy adapter (M). Why: DIP and tests without a DB.
- Move void/pay invariants onto `Invoice` (M). Why: domain alignment.

### P2 – Strategic

- Outbox + worker for PDF/email (L). Why: resilience under Stripe/PDF failure.
- ADR for tax strategy and tenancy (S). Why: maintainability.

## Domain / Stack Specific Notes

FastAPI + SQLAlchemy modular monolith. No agent/LLM stack. Tenancy is a column (`org_id`) that routers mostly ignore. Prefer extracting use cases over introducing microservices.

## Visual Suggestions

- C4 Container: API, Postgres, Stripe, PDF worker.
- C4 Component: routers → application services → domain → SQL adapter.
