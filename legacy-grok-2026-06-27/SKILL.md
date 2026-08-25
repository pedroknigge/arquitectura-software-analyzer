---
name: arquitectura-software-analyzer
description: Use for analyzing a local software repository directory or codebase to evaluate and rank its compliance with core software architecture principles — provide the absolute or relative path to the project root. Triggers include analiza este repo, rankea la arquitectura de este software, evalúa principios de arquitectura en [proyecto], score de SoC coupling cohesion maintainability para este código, arquitectura analyzer para Amarilla OS o similar.
---

# Arquitectura Software Analyzer

## Overview

This skill performs a structured, principle-based analysis of any software project. It explores the directory structure, identifies architectural style and components, then scores compliance (0-10) across a comprehensive set of architecture principles with specific evidence from the code, overall ranking, strengths/weaknesses, and prioritized recommendations. It supports projects of any size or stack (web apps, AI agents, BIM/construction tools, monoliths, microservices, etc.).

## Core Principles

The analysis covers these key principles (detailed definitions, good/bad indicators, and detection guidance are in `references/principles.md`):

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
11. Security by Design (Least Privilege, Input Validation, etc.)
12. Maintainability, Evolvability & Technical Debt Management
13. Testability & Observability
14. Domain Alignment & Business Logic Separation (DDD-oriented where applicable)
15. Adherence to Stack-Specific Best Practices & Standards

## Instructions

Follow this workflow strictly when the skill is triggered. Be thorough, evidence-based, and first-principles oriented. Use tools (bash, read_file, tree if available, Python helpers) for objective data. Never hallucinate file contents — always inspect.

### Step 1: Setup and Exploration
- Ask for or confirm the absolute path to the project root directory (e.g. `/home/user/my-project` or `./Amarilla-OS`).
- If user provides a GitHub URL, instruct them to clone it locally first (or provide extracted folder) because execution environment has no internet for git clone in most cases.
- Run initial exploration with bash:
  - `ls -la <path>` and `find <path> -maxdepth 2 -type f | head -50` to see top-level structure.
  - Use `tree <path> -L 3 -I 'node_modules|__pycache__|venv|target|build|dist|.git'` if tree is installed; otherwise approximate with find.
  - Identify primary languages and package managers: look for package.json, requirements.txt, pyproject.toml, go.mod, Cargo.toml, pom.xml, build.gradle, composer.json, etc.
  - Detect architecture hints: presence of folders like `src/`, `app/`, `domain/`, `infrastructure/`, `controllers/`, `services/`, `models/`, `repositories/`, `api/`, `core/`, `modules/`, `microservices/`, Dockerfiles, kubernetes/, terraform/, etc.
  - Check for README.md, docs/, architecture decision records (ADRs), or diagrams.
- Summarize in your thinking: project type, size estimate (small/medium/large), main stack, suspected architectural style (layered, hexagonal/clean, microservices, monolithic modular, event-driven, etc.).

### Step 2: Component and Boundary Mapping
- Identify the main architectural components and their responsibilities.
- Look for entry points (main.py, index.js, App.tsx, etc.), configuration, dependency injection setup (if any), API contracts, data models.
- Note data flows, external integrations (DBs, APIs, blockchain, BIM tools, AI/LLM calls), and potential bottlenecks.
- If the project is large, focus on core modules first; drill down into 5-10 key files using read_file for representative examples of structure, imports, and logic organization.
- Detect signs of good boundaries (clear interfaces, ports/adapters) vs. spaghetti (circular imports, god classes/files >500 LOC with mixed concerns).

### Step 3: Principle-by-Principle Scoring
For each of the 15 principles in order:
- Recall or re-read the definition from `references/principles.md`.
- Search evidence using bash (grep -r for patterns like "class ", "interface ", "import from", specific anti-pattern keywords) and targeted read_file on suspicious or exemplary files.
- Positive indicators: clear module boundaries, dependency injection, abstract base classes/interfaces, event buses, config-driven behavior, tests covering components, logging/metrics, input sanitization, etc.
- Negative indicators: tight coupling (direct instantiation of concrete classes across layers), mixed concerns in one file/class, duplicated logic, hardcoded values/secrets, lack of error handling/resilience patterns, no tests or observability, god objects, anemic models, etc.
- Assign integer score **0-10**:
  - 9-10: Exemplary, follows principle rigorously with modern practices.
  - 7-8: Strong, minor improvements possible.
  - 5-6: Adequate but noticeable gaps.
  - 3-4: Significant issues impacting quality.
  - 0-2: Major violations or absent.
- For each: Provide 1-3 specific pieces of evidence (file paths + short description or quote), justification tied to principle, and a concrete recommendation.
- Weight context: e.g., for a small script, scalability scores lower priority; for Amarilla OS-like (physics + BIM + blockchain + AI), emphasize modularity, domain alignment, resilience, and integration boundaries.

### Step 4: Overall Scoring and Ranking
- Calculate overall score: simple average of the 15 principle scores (or weighted if domain-specific priorities emerge, e.g. higher weight on Maintainability + Domain Alignment for complex systems).
- Map to qualitative rank:
  - 8.5+: Excellent / World-class architecture
  - 7.0-8.4: Good / Solid and maintainable
  - 5.5-6.9: Fair / Functional but needs targeted refactoring
  - <5.5: Poor / High technical debt risk — prioritize improvements
- Identify top 3 strengths and top 3 critical weaknesses.
- Note any emergent patterns or anti-patterns not covered (e.g., "Big Ball of Mud", over-engineering, analysis paralysis).

### Step 5: Recommendations and Report
- Produce a clear, structured final report in markdown:
  1. **Executive Summary**: Project name/path, overall score X/10 (Rank: Excellent/Good/Fair/Poor), 1-2 sentence verdict.
  2. **Scorecard Table**: | Principle | Score (0-10) | Key Evidence | Recommendation |
  3. **Strengths**: Bullet list with examples.
  4. **Weaknesses & Risks**: Bullet list, prioritized by impact.
  5. **Actionable Roadmap**: 3-5 prioritized next steps (quick wins vs. strategic refactors). Include estimated effort if possible.
  6. **Domain-Specific Notes**: Tailor to detected domain (e.g., for construction/AI/physics projects: check entropy-minimizing modularity, BIM LOD handling, blockchain immutability integration, agent orchestration boundaries).
  7. **Visual Suggestions**: Recommend diagrams (C4 model, component diagram) or offer to generate one if tools allow.
- If user wants deeper dive on specific principle, file, or migration plan (e.g., to Clean Architecture or microservices), offer follow-up iteration.
- Be brutally honest but constructive — focus on leverage points for improvement (first-principles: reduce entropy, increase cohesion, invert dependencies where they create fragility).

### Additional Guidance
- Use `references/principles.md` as the authoritative source for each principle's criteria.
- For quantitative metrics, optionally run helper scripts from `scripts/` (e.g., file count by extension, complexity hotspots if Python radon or similar is available via pip).
- If project uses specific frameworks (React, Django, FastAPI, Spring, etc.), cross-reference with known best practices for that stack.
- Handle edge cases: very large repos (sample key areas), monorepos, polyglot projects, legacy code without modern patterns, infrastructure-as-code heavy projects.
- Always cite specific files/paths in evidence. If a principle cannot be fully assessed due to missing access, note it and score conservatively with explanation.
- Output in Spanish if the user query is in Spanish; otherwise English. Maintain professional, detailed, and organized tone matching the requested response style (thorough, multi-angle, clear structure, nuances, implications).

## Usage Notes
- Best results on projects with readable source (not minified/obfuscated).
- For proprietary or sensitive code, analysis stays local to the provided path.
- Iterate: After initial report, user can say "profundiza en el principio X" or "propón refactor para Y" and the skill continues with focused analysis.
