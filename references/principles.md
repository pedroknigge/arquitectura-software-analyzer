# Core Software Architecture Principles — Detailed Reference

This document is the only home for **principle definitions**, indicators, anti-patterns, detection guidance, and **per-principle** 0–10 anchors.

Overall formula, rank bands (Excellent / Good / Fair / Poor), the shared 0–10 scale language, and “simple average is the contract” live in `references/scoring.md`. Do not invent weights or overall arithmetic here.

For each principle you will find:

- **Definition**: Concise explanation grounded in standards (IEEE 42010, ISO 25010 quality attributes, SOLID extended to architecture, Clean Architecture, DDD, etc.).
- **Why it matters**: Impact on long-term success (maintainability, cost, scalability, risk reduction).
- **Good indicators / What excellence looks like**: Concrete signs in code, structure, docs.
- **Anti-patterns / Red flags**: Common violations and their symptoms.
- **How to detect & score in practice**: Questions to ask + evidence sources (files, patterns, grep targets).
- **Scoring guidance**: Anchors for 0-10 scale.

Use this as the single source of truth during analysis. Cross-reference with project context (size, domain, maturity).

---

## 1. Separation of Concerns (SoC)

**Definition**: Each part of the system should have one distinct responsibility or concern. Concerns (UI, business logic, data access, infrastructure, security, AI orchestration, specialized computation, etc.) are isolated so changes in one do not ripple unnecessarily into others.

**Why it matters**: Reduces cognitive load, enables parallel development, minimizes regression risk, supports independent evolution and testing.

**Good indicators**:
- Clear layered or hexagonal boundaries (presentation / application / domain / infrastructure).
- Dedicated folders/packages for each major concern.
- Business logic lives in domain/services without framework or UI dependencies.
- Infrastructure concerns (DB, HTTP, logging, external service clients, specialized adapters) are adapters/ports.

**Anti-patterns**:
- God classes or files that handle UI + business + persistence + external calls.
- Business rules scattered across controllers, views, and models.
- Direct database queries or framework-specific code in domain layer.

**Detection**:
- Grep for imports mixing layers (e.g., from django.db import models in a service that should be pure).
- Inspect main business use-case files — do they import web frameworks, ORMs, or external SDKs directly?
- Look for "fat models" or "fat services".

**Scoring**:
- 9-10: Strict boundaries, ports & adapters clearly visible, business logic framework-agnostic.
- 7-8: Clear layers with rare leaks; most business logic isolated from UI/infra.
- 5-6: Some mixing but identifiable layers.
- 3-4: Layers exist in name only; frequent cross-concern imports and fat modules.
- 0-2: Everything in one or two massive modules.

---

## 2. High Cohesion within Components

**Definition**: Elements inside a component (class, module, service, bounded context) are strongly related and work together toward a single purpose. Related data and behavior are kept together.

**Why it matters**: Easier to understand, test, and maintain a component. Changes are localized.

**Good indicators**:
- Modules have focused responsibilities (e.g., one service per aggregate in DDD).
- Classes have related methods and data (no unrelated utilities crammed in).
- High LCOM (Lack of Cohesion of Methods) inverse — methods operate on same data.

**Anti-patterns**:
- Utility classes with dozens of unrelated static methods.
- Modules that grew by accretion ("this feature needs X, I'll add it here").
- Anemic domain models (data only, behavior elsewhere).

**Detection**:
- Read representative classes/modules — count distinct responsibilities.
- Check if changing one feature requires touching many unrelated files inside the same "component".

**Scoring**:
- 9-10: Each component feels like a cohesive unit with clear purpose.
- 7-8: Most components cohere around one purpose; occasional unrelated helpers.
- 5-6: Components are "somewhat related" but have drifted.
- 3-4: Many components mix unrelated responsibilities; hard to name a single purpose.
- 0-2: Components are bags of loosely related code.

---

## 3. Low Coupling between Components

**Definition**: Components depend on each other as little as possible, and only through stable, well-defined interfaces (abstractions, events, APIs). Changes in one component have minimal impact on others.

**Why it matters**: Enables independent deployment, scaling, team ownership, and reduces ripple effects of changes or failures.

**Good indicators**:
- Dependency Injection / Service Locator / Events for wiring.
- Interfaces or abstract classes define contracts between layers.
- No direct instantiation of concrete classes from other modules (except factories or DI container).
- Event-driven or message-based communication where appropriate.

**Anti-patterns**:
- Circular dependencies.
- Concrete class imports across layer boundaries.
- Shared mutable global state or singletons used as hidden coupling.
- "Stringly typed" or magic strings for routing between components.

**Detection**:
- Analyze import graphs (grep "from .* import" or "import .* from").
- Look for `new ConcreteClass()` calls in high-level code.
- Check for tight integration with external systems without abstraction layer.

**Scoring**:
- 9-10: Components communicate via abstractions or events; easy to swap implementations.
- 7-8: Mostly abstractions; a few concrete cross-module dependencies remain.
- 5-6: Moderate direct dependencies but manageable.
- 3-4: Widespread concrete coupling and brittle import graphs; changes ripple widely.
- 0-2: Highly interconnected; changing one thing breaks many others.

---

## 4. Single Responsibility at Architectural Level

**Definition**: Each architectural component (service, bounded context, module, microservice) has exactly one reason to change — aligned with a business capability or technical concern.

**Why it matters**: Prevents "god services", simplifies ownership, improves scalability and fault isolation.

**Good indicators**:
- Services or contexts named after business capabilities (e.g., "OrderManagement", "InventoryProcessor", "BillingService" not "EverythingService").
- Clear bounded contexts in DDD sense.
- Microservices or modules have narrow, focused APIs.

**Anti-patterns**:
- Monolithic "core" module that does authentication + billing + reporting + analytics.
- Services that grow to handle multiple unrelated use cases.

**Detection**:
- Review service/module boundaries and their public interfaces.
- Ask: "If the business changes X, which components must change?"

**Scoring**:
- 9-10: Responsibilities cleanly partitioned by business/technical axis.
- 7-8: Most components have one clear reason to change; minor overlaps.
- 5-6: Some overlap or overly broad components.
- 3-4: Several god-ish services/modules with multiple unrelated reasons to change.
- 0-2: One or two components dominate with mixed responsibilities.

---

## 5. Dependency Inversion Principle (DIP) & Inversion of Control

**Definition**: High-level modules should not depend on low-level modules. Both should depend on abstractions. Details (infrastructure, frameworks, concrete implementations) should depend on abstractions defined by the business/domain.

**Why it matters**: Core business logic becomes independent of volatile details (DB choice, UI framework, external service providers, LLM vendor). Enables testing, swapping, and evolution.

**Good indicators**:
- Repository interfaces or ports in domain layer; concrete implementations in infrastructure.
- Dependency Injection container or explicit wiring in composition root.
- No framework annotations or base classes polluting domain entities.
- Use of interfaces/abstract classes for external services (payment gateway, external exporter, AI agent).

**Anti-patterns**:
- Domain code directly importing ORM models, HTTP clients, or SDKs.
- Business logic inheriting from framework classes (e.g., Django Model, Spring @Service mixed with domain).
- Hardcoded concrete classes everywhere.

**Detection**:
- Search domain/business folders for imports from infrastructure, db, http, external SDKs.
- Check if there are interface definitions vs. only concrete classes.
- Look for DI setup (Spring, NestJS, FastAPI Depends, etc.).

**Scoring**:
- 9-10: Domain is pure; all external concerns inverted via abstractions + DI.
- 7-8: Core paths inverted; a few infrastructure leaks remain.
- 5-6: Partial inversion; some leakage.
- 3-4: Domain frequently imports concrete infra/framework details.
- 0-2: Domain directly coupled to details.

---

## 6. Open/Closed Principle (Extensibility)

**Definition**: Software entities (classes, modules, services) should be open for extension but closed for modification. New behavior added without changing existing code.

**Why it matters**: Reduces regression risk when adding features; supports plugin architectures, feature flags, and long-term evolution.

**Good indicators**:
- Strategy, Template Method, Decorator, Factory, or plugin patterns.
- Configuration-driven behavior or feature toggles instead of if/else chains.
- Extension points via interfaces or abstract classes.
- Event hooks or middleware pipelines.

**Anti-patterns**:
- Long switch/if-else chains for different types or providers.
- Modifying core classes to add new payment method, new export format, new AI model, etc.
- Copy-paste of similar logic for variations.

**Detection**:
- Look for large conditional blocks handling "types" or "providers".
- Check how new integrations or features are typically added (read recent commits or TODOs if available).

**Scoring**:
- 9-10: New capabilities added via configuration, plugins, or new implementations of abstractions.
- 7-8: Extension points cover common cases; occasional core edits still needed.
- 5-6: Some extension points exist but many changes still require core edits.
- 3-4: New features routinely force edits to shared conditionals or core classes.
- 0-2: Almost every new feature touches and modifies existing core code.

---

## 7. Encapsulation, Abstraction & Information Hiding

**Definition**: Internal details of a component are hidden behind a stable public interface. Consumers depend only on the "what" (contract), not the "how" (implementation).

**Why it matters**: Protects invariants, reduces cognitive load for consumers, allows internal refactoring without breaking dependents.

**Good indicators**:
- Private/protected members, well-defined public APIs or interfaces.
- Modules expose only necessary surface area (minimal API).
- Internal state and algorithms are not leaked.
- Good use of access modifiers or module systems (ES modules, Python __all__, etc.).

**Anti-patterns**:
- Everything public or default visibility.
- Leaking internal data structures (returning mutable collections, DB models directly to API).
- "Helper" functions or classes that expose implementation details.

**Detection**:
- Review public exports/interfaces vs. internal implementation.
- Check API responses or return types — do they expose internal IDs, raw queries, or framework objects?

**Scoring**:
- 9-10: Strong boundaries; consumers see clean contracts only.
- 7-8: Public surface mostly disciplined; minor internal leaks.
- 5-6: Some leakage or overly broad interfaces.
- 3-4: Broad public APIs and frequent exposure of internals/mutable structures.
- 0-2: Little to no encapsulation; internals are exposed everywhere.

---

## 8. Modularity, Reusability & Composability

**Definition**: The system is built from small, self-contained, reusable modules that can be composed in different ways. Avoid duplication; favor composition over inheritance where appropriate.

**Why it matters**: Faster development, consistent behavior, easier testing, supports product lines or multi-tenant scenarios.

**Good indicators**:
- Shared libraries or internal packages for cross-cutting concerns (validation, logging, crypto, domain utils, specialized helpers).
- Clear package structure with reusable building blocks.
- Composition (has-a) preferred; inheritance used sparingly and correctly.
- DRY applied at architectural level (shared kernels, common libraries).

**Anti-patterns**:
- Duplicated code across services or modules (copy-paste of auth, validation, cost calculation logic).
- Monolithic reuse via inheritance hierarchies that become fragile.
- No internal shared packages; every team reinvents the wheel.

**Detection**:
- Search for duplicated logic (similar functions in multiple places).
- Check for internal "common/", "shared/", "core/" packages and how widely they are used.
- Look for large inheritance trees vs. composition.

**Scoring**:
- 9-10: Strong modularity with reusable, composable pieces and minimal duplication.
- 7-8: Clear modules and shared packages; limited duplication.
- 5-6: Some reuse but noticeable duplication or rigid inheritance.
- 3-4: Duplication and weak package boundaries common across features.
- 0-2: High duplication or everything tangled in one module.

---

## 9. Scalability, Performance & Resource Efficiency

**Definition**: The architecture supports growth in users, data volume, request rate, or computational load (including simulations, AI inference, large data models) with reasonable cost and without major rewrites. Efficient use of CPU, memory, network, storage.

**Why it matters**: Handles real-world load; controls infrastructure costs; supports business growth.

**Good indicators**:
- Stateless services where possible; horizontal scaling supported.
- Caching strategies, async processing, queues (Celery, RabbitMQ, Kafka, etc.).
- Database indexing, pagination, efficient queries, read replicas.
- For AI/compute-heavy: batching, model optimization, GPU offload, caching of expensive computations.
- Load testing or performance budgets mentioned.
- Containerization and orchestration (Docker + K8s) with resource limits.

**Anti-patterns**:
- Synchronous everything; blocking calls in hot paths.
- N+1 query problems, full table scans, no pagination.
- Hardcoded limits or single-instance assumptions.
- Expensive operations (large model loads, complex simulations) on every request without caching or background jobs.

**Detection**:
- Inspect API endpoints, background job setup, DB queries in hot paths.
- Check for async/await, workers, caching layers (Redis, etc.).
- Review Dockerfile / deployment manifests for resource awareness.

**Scoring**:
- 9-10: Designed for horizontal scaling and efficient resource use; performance patterns evident.
- 7-8: Scaling paths and efficiency patterns present for main workloads.
- 5-6: Works for current load but scaling will require significant work.
- 3-4: Clear bottlenecks (sync hot paths, N+1, no caching) under modest growth.
- 0-2: Clearly not designed for growth; bottlenecks obvious even at small scale.

---

## 10. Resilience, Fault Tolerance & Reliability

**Definition**: The system continues to operate correctly (perhaps in degraded mode) when components fail, networks are flaky, external services are down, or unexpected inputs occur. Includes graceful degradation, retries, circuit breakers, bulkheads, timeouts.

**Why it matters**: High availability, good user experience under failure, reduced incident impact. Critical for production systems and integrated complex workflows.

**Good indicators**:
- Retry logic with backoff, circuit breakers (Resilience4j, Polly, opossum, etc.).
- Timeouts on all external calls.
- Bulkheads / isolation of failures.
- Health checks, readiness/liveness probes.
- Idempotency where relevant.
- Graceful degradation (e.g., AI fallback to rules, partial data load).
- Comprehensive error handling and logging of failures.

**Anti-patterns**:
- No error handling or bare `except: pass`.
- Direct calls to external services without protection.
- Single point of failure assumptions.
- Crashes or data corruption on partial failures.

**Detection**:
- Grep for try/except, resilience libraries, health endpoints.
- Review critical paths (payment, order, model processing, critical updates) for failure handling.
- Check deployment configs for probes and restart policies.

**Scoring**:
- 9-10: Systematic resilience patterns across the system; failures are contained.
- 7-8: Retries/timeouts/health checks on critical paths; gaps on secondary paths.
- 5-6: Basic error handling but missing advanced patterns.
- 3-4: Many unprotected external calls; failures often cascade.
- 0-2: Brittle; common failures cause cascading outages or data issues.

---

## 11. Security by Design (Least Privilege, Input Validation, etc.)

**Definition**: Security is built in from the start, not bolted on. Follow principles of least privilege, defense in depth, secure defaults, input validation/sanitization, encryption, authentication/authorization, secret management, audit logging.

**Why it matters**: Protects data, users, and business reputation. Prevents costly breaches. Especially important when handling financial data, contracts, personal info, or integrating with external systems.

**Good indicators**:
- Input validation and sanitization on all boundaries (API, forms, file uploads, specialized imports).
- Principle of least privilege in code, DB users, cloud IAM roles.
- Secrets in vaults (not in code or env files committed to git).
- Authentication (JWT, OAuth, sessions) and authorization (RBAC, ABAC, policy engine).
- Encryption at rest and in transit.
- Regular dependency scanning, SAST/DAST mentions.
- Audit logging of security-relevant events.

**Anti-patterns**:
- SQL injection, XSS, path traversal risks (unsanitized inputs).
- Hardcoded credentials, API keys, or private keys in source.
- Over-privileged service accounts or DB users.
- No rate limiting, CORS misconfiguration, missing auth on sensitive endpoints.
- Logging sensitive data (passwords, PII).

**Detection**:
- Search for raw SQL concatenation, eval, or unsanitized user input usage.
- Check .env.example, config files, git history for leaked secrets.
- Review auth middleware and authorization checks in critical paths.
- Look for security-related dependencies and their usage.

**Scoring**:
- 9-10: Security is a first-class concern with patterns applied consistently.
- 7-8: AuthZ, validation, and secret handling solid on critical paths; minor gaps elsewhere.
- 5-6: Basic protections exist but gaps or inconsistencies.
- 3-4: Material gaps (weak validation, over-privilege, missing auth on sensitive paths).
- 0-2: Obvious vulnerabilities or complete absence of security thinking.

---

## 12. Maintainability, Evolvability & Technical Debt Management

**Definition**: The codebase is easy to understand, modify, and extend over time. Technical debt is consciously managed rather than allowed to accumulate unchecked. Includes code quality, documentation, refactoring discipline, and architecture decision records (ADRs).

**Why it matters**: Long-term velocity. High debt slows every change and increases risk of defects.

**Good indicators**:
- Consistent coding standards and linting enforced in CI.
- Clear, up-to-date documentation and ADRs for key decisions.
- Reasonable cyclomatic complexity; functions/classes not excessively long.
- Active refactoring; dead code removal.
- Good test coverage on critical paths.
- Versioning of APIs/contracts.

**Anti-patterns**:
- Large files (>300-500 LOC) with multiple responsibilities.
- Commented-out code, TODOs/FIXMEs that never get addressed.
- Inconsistent naming or structure.
- No tests or only happy-path tests.
- Architecture that makes every change touch 10+ files.

**Detection**:
- Use file size and complexity metrics (largest files, average LOC per file).
- Check for presence of docs/, adr/, architecture.md.
- Review test coverage if reports available.
- Look for patterns of "quick fixes" that became permanent.

**Scoring**:
- 9-10: Clean, well-documented, low debt; easy to onboard and change.
- 7-8: Generally maintainable with managed debt and usable docs.
- 5-6: Understandable but debt is accumulating in places.
- 3-4: High friction to change; large files, stale docs, sparse tests on critical paths.
- 0-2: Difficult to work with; high risk of breakage on changes.

---

## 13. Testability & Observability

**Definition**: The system is designed so that components can be tested in isolation (unit, integration, contract, end-to-end) and its internal state and behavior can be observed in production (logs, metrics, traces, dashboards).

**Why it matters**: Confidence in changes, fast feedback loops, quick incident diagnosis, data-driven optimization.

**Good indicators**:
- High unit test coverage on business logic; tests are fast and isolated (mocks/stubs for externals).
- Integration/contract tests for boundaries.
- Structured logging with correlation IDs.
- Metrics (Prometheus, OpenTelemetry) and distributed tracing.
- Health, readiness, and custom metrics endpoints.
- Feature flags or toggles for testing in production safely.

**Anti-patterns**:
- Business logic not testable without spinning up full stack or external services.
- No tests or only manual/UI tests.
- Opaque "black box" behavior in production; debugging requires attaching debugger or guessing.
- Logs are unstructured or missing critical context.

**Detection**:
- Look for test/ or __tests__ folders and quality of tests (do they test behavior or implementation?).
- Check for logging framework usage and log levels.
- Search for observability libraries (OpenTelemetry, Prometheus client, etc.).
- Review CI pipeline for test stages.

**Scoring**:
- 9-10: Excellent test pyramid + production observability; issues are quickly diagnosable.
- 7-8: Solid unit/integration coverage on core paths plus useful logs/metrics.
- 5-6: Some tests and basic logging but gaps in coverage or observability.
- 3-4: Thin tests and opaque production behavior; diagnosis is slow.
- 0-2: Hard or impossible to test reliably; production is a black box.

---

## 14. Domain Alignment & Business Logic Separation (DDD-oriented)

**Definition**: The architecture reflects the business domain. Core business concepts (entities, aggregates, value objects, bounded contexts, ubiquitous language) are modeled explicitly in code. Technical concerns are separated from domain logic. Especially relevant for complex domains involving project management, cost control, optimization, AI-driven decisions.

**Why it matters**: Software that speaks the language of the business is easier to validate with domain experts, evolves correctly with business needs, and reduces translation errors.

**Good indicators**:
- Explicit domain model (entities with behavior, not just data bags).
- Bounded contexts with clear boundaries and anti-corruption layers if integrating legacy/external systems.
- Ubiquitous language used in code, tests, and docs.
- Application services orchestrate use cases without containing business rules.
- For multi-domain systems: clear separation of specialized models, domain objects, financial aggregates, AI agent orchestration.

**Anti-patterns**:
- Anemic domain model (entities are just DTOs; all logic in services or controllers).
- Business rules duplicated or hidden in UI/validation layers.
- Technical terms leaking into domain (e.g., "HttpResponse", "DbRecord" as core concepts).
- No clear mapping between business processes and code structure.

**Detection**:
- Inspect core entity and aggregate files — do they contain business invariants and behavior?
- Check if use cases are expressed in domain terms.
- Look for anti-corruption layers or translation when integrating external models, specialized tools, or external APIs.

**Scoring**:
- 9-10: Rich, explicit domain model aligned with business; technical details isolated.
- 7-8: Core domain concepts modeled with behavior; limited technical leakage.
- 5-6: Some domain concepts modeled but diluted by technical concerns.
- 3-4: Domain mostly anemic or scattered; business rules live in UI/infra.
- 0-2: Domain logic is implicit, scattered, or buried in technical layers.

---

## 15. Adherence to Stack-Specific Best Practices & Standards

**Definition**: The project follows established conventions, idioms, and recommended patterns for its primary technology stack(s) and frameworks. This includes community standards, official guides, and proven patterns for the ecosystem (e.g., Clean Architecture in Python/FastAPI, Hexagonal in Java/Spring, feature-sliced design in frontend, etc.).

**Why it matters**: Leverages collective wisdom, improves maintainability by following familiar patterns, reduces "reinventing the wheel" bugs, eases onboarding for developers familiar with the stack.

**Good indicators**:
- Project structure follows framework or community conventions (e.g., Django apps, NestJS modules, Laravel structure).
- Use of official or widely recommended libraries for common tasks (auth, validation, ORM, DI, testing).
- Linting, formatting, and type checking configured and enforced.
- Proper use of async patterns, dependency management, packaging.
- For polyglot or custom stacks: clear internal conventions documented.

**Anti-patterns**:
- Fighting the framework (e.g., using Django ORM in ways that bypass its strengths, or ignoring React hooks rules).
- Outdated patterns or deprecated APIs still in heavy use.
- Inconsistent structure across similar parts of the codebase.
- Ignoring official security or performance recommendations.

**Detection**:
- Compare project layout and patterns against official docs or well-known templates for the stack.
- Check linter config, CI quality gates, dependency versions.
- Look for "smells" that are specific to misusing the framework.

**Scoring**:
- 9-10: Follows stack idioms and best practices consistently; feels "idiomatic".
- 7-8: Mostly idiomatic with only local deviations from community norms.
- 5-6: Mostly follows but with deviations or outdated practices in places.
- 3-4: Frequent framework fights or outdated patterns in core areas.
- 0-2: Frequently fights the framework or uses anti-patterns common to the ecosystem.

---

## How to Use This Reference During Analysis

1. For each principle, read the relevant section.
2. Gather objective evidence from the codebase using tools.
3. Score an **integer 0–10** from the anchors here. Overall and rank come from `references/scoring.md` via `scripts/score_report.py` — do not reweight.
4. Provide specific file references in your report. Do not invent files.
5. Consider project context and maturity in the **prose** — a 6-month MVP will read differently from a 5-year platform; the formula does not change.
6. When principles conflict (e.g., extreme low coupling can hurt performance), note the trade-off and how the project handled it.

This reference ensures consistent, high-quality, repeatable architecture evaluations across any project.

---

## Additional Guidance for Modern & AI-Native Systems (2025-2026)

### Observability (Principle 13 enhancements)
Modern systems should include:
- OpenTelemetry (or equivalent) for traces, metrics, and logs.
- Structured logging with correlation / request / trace IDs.
- Prometheus-compatible metrics and health/readiness endpoints.
- For agent systems: visibility into tool calls, token usage, latency per step, and failure modes.

Detection: presence of otel, opentelemetry, prometheus_client, structlog, or equivalent in dependencies and usage; health endpoints; correlation ID middleware.

### Domain Alignment for Agentic & Multi-Domain Systems (Principle 14 enhancements)
When the scanner or inspection detects AI/agent frameworks (LangChain, LangGraph, custom agent loops, tool registries, LLM SDKs) or multi-domain systems:

Good indicators:
- Clear bounded contexts or modules for: Agent Orchestration, Tool / Function Calling, Memory / State / Checkpointing, Evaluation / Guardrails, Prompt Management / Templates.
- Domain / business logic (entities, invariants, use cases) remains free of LLM-specific details.
- Anti-corruption layers when calling external models, specialized tools, or engines.
- Explicit separation between "what the business decides" and "how the agent reasons or calls tools".

Anti-patterns:
- Business rules buried inside prompt strings or agent tool implementations.
- Single god-agent that mixes orchestration, domain rules, and infrastructure.
- No clear ownership of memory or evaluation.

Use scanner `frameworks_and_stack` AI signals + `architecture_folders` + import hints as starting evidence.

### Scalability & Resilience notes for AI (Principles 9 & 10)
- Token / cost awareness, rate-limit handling, model fallbacks, and caching of expensive LLM or simulation calls.
- Graceful degradation when models are unavailable or return low-confidence results.
- Batching, async, and queueing for high-volume inference or heavy computation.

### Using the Enhanced Scanner
Always run `python3 <this-skill>/scripts/project_scanner.py <path> --json` first. Its quantitative outputs (languages_by_loc, test_ratio, files_over_400_loc or equivalent, architecture_folders, frameworks_and_stack, python_import_hints, documentation signals) provide objective evidence especially for principles 1–4, 8, 12, 13 and 15. Prefer these metrics over pure subjective judgment when available.
