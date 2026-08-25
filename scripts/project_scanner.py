#!/usr/bin/env python3
"""
Enhanced Project Scanner for Arquitectura Software Analyzer skill.
Provides objective architecture-relevant metrics: languages/LOC, frameworks,
test ratio, structure, infra, docs, largest modules by LOC, and basic coupling hints.
Usage: python scripts/project_scanner.py /path/to/project [--max-depth 5] [--top-n 15] [--json] [--max-files 8000]
"""

from __future__ import annotations

import os
import sys
import argparse
import json
import re
from collections import defaultdict, Counter
from pathlib import Path
from typing import Any

IGNORE_DIRS = {
    '.git', 'node_modules', '__pycache__', 'venv', '.venv', 'env', '.env',
    'target', 'build', 'dist', '.next', 'out', 'coverage', '.idea', '.vscode',
    '.tox', '.mypy_cache', '.pytest_cache', 'htmlcov', 'vendor', 'bower_components',
    '.gradle', '.mvn', 'bin', 'obj', '.sass-cache', 'tmp', 'temp', 'logs', 'log',
    '.turbo', '.cache', 'cache', 'storybook-static', 'public/build', 'Pods', 'Carthage'
}

# Planted eval/test worlds are not the product's architecture.
PLANTED_DIR_PREFIXES = (
    ('evals',),
    ('tests', 'fixtures'),
)

SOURCE_EXTS = {
    '.py': 'Python', '.js': 'JavaScript', '.jsx': 'JavaScript', '.ts': 'TypeScript',
    '.tsx': 'TypeScript', '.java': 'Java', '.go': 'Go', '.rs': 'Rust',
    '.rb': 'Ruby', '.php': 'PHP', '.cs': 'C#', '.cpp': 'C++', '.cc': 'C++',
    '.c': 'C', '.h': 'C/C++ Header', '.hpp': 'C++ Header', '.kt': 'Kotlin',
    '.swift': 'Swift', '.scala': 'Scala', '.vue': 'Vue', '.svelte': 'Svelte',
    '.dart': 'Dart', '.lua': 'Lua', '.r': 'R', '.R': 'R', '.jl': 'Julia',
    '.ex': 'Elixir', '.exs': 'Elixir', '.clj': 'Clojure', '.hs': 'Haskell',
    '.sql': 'SQL', '.sh': 'Shell', '.bash': 'Shell', '.zsh': 'Shell',
    '.yml': 'YAML', '.yaml': 'YAML', '.json': 'JSON', '.toml': 'TOML',
    '.md': 'Markdown', '.rst': 'reST', '.html': 'HTML', '.css': 'CSS',
    '.scss': 'SCSS', '.less': 'LESS', '.tf': 'Terraform', '.hcl': 'HCL'
}

COMMENT_PATTERNS = {
    'Python': (r'^\s*#', r'^\s*"""', r"^\s*'''"),
    'JavaScript': (r'^\s*//', r'^\s*/\*', r'^\s*\*'),
    'TypeScript': (r'^\s*//', r'^\s*/\*', r'^\s*\*'),
    'Java': (r'^\s*//', r'^\s*/\*', r'^\s*\*'),
    'Go': (r'^\s*//', r'^\s*/\*'),
    'Rust': (r'^\s*//', r'^\s*/\*'),
    'C#': (r'^\s*//', r'^\s*/\*'),
    'C++': (r'^\s*//', r'^\s*/\*'),
    'C': (r'^\s*//', r'^\s*/\*'),
    'Ruby': (r'^\s*#'),
    'PHP': (r'^\s*//', r'^\s*#', r'^\s*/\*'),
    'Shell': (r'^\s*#'),
}

ARCH_FOLDER_NAMES = {
    'src', 'app', 'domain', 'infrastructure', 'infra', 'core', 'modules',
    'services', 'api', 'controllers', 'models', 'repositories', 'use_cases',
    'application', 'presentation', 'adapters', 'ports', 'entities', 'aggregates',
    'bounded_contexts', 'handlers', 'commands', 'queries'
}

ARCH_KEYWORDS = {
    'domain': ['domain', 'entities', 'aggregates', 'models', 'core'],
    'application': ['application', 'app', 'use_cases', 'usecases', 'services', 'handlers', 'commands', 'queries'],
    'infrastructure': ['infrastructure', 'infra', 'adapters', 'repositories', 'persistence', 'db', 'external'],
    'presentation': ['presentation', 'api', 'controllers', 'routes', 'ui', 'views', 'pages', 'components', 'interfaces'],
    'shared': ['shared', 'common', 'lib', 'utils', 'helpers', 'kernel', 'platform'],
    'tests': ['test', 'tests', 'spec', 'specs', '__tests__'],
    'docs': ['docs', 'doc', 'documentation', 'adr', 'architecture'],
    'config': ['config', 'configs', 'settings'],
}


def is_planted_rel(rel: Path) -> bool:
    parts = rel.parts
    for prefix in PLANTED_DIR_PREFIXES:
        if parts[:len(prefix)] == prefix:
            return True
    return False


def record_skip(
    skipped: list[dict[str, str]] | None,
    path: Path,
    root: Path | None,
    exc: BaseException,
) -> None:
    if skipped is None:
        return
    rel = str(path)
    if root is not None:
        try:
            rel = str(path.relative_to(root))
        except ValueError:
            rel = str(path)
    skipped.append({'path': rel, 'reason': type(exc).__name__})


def is_comment_or_blank(line: str, lang: str) -> bool:
    stripped = line.strip()
    if not stripped:
        return True
    patterns = COMMENT_PATTERNS.get(lang, (r'^\s*#', r'^\s*//'))
    for pat in patterns:
        if re.match(pat, stripped):
            return True
    return False


def estimate_loc(
    filepath: Path,
    lang: str,
    max_lines: int = 25000,
    skipped: list[dict[str, str]] | None = None,
    rel_path: str | None = None,
) -> int:
    """Approximate non-blank, non-comment LOC. Cap for performance."""
    try:
        loc = 0
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            for i, line in enumerate(f):
                if i >= max_lines:
                    break
                if not is_comment_or_blank(line, lang):
                    loc += 1
        return loc
    except (OSError, UnicodeDecodeError) as exc:
        if skipped is not None:
            skipped.append({'path': rel_path or str(filepath), 'reason': type(exc).__name__})
        return 0


def walk_architecture_dirs(
    root: Path, max_depth: int = 3
) -> tuple[dict[str, list[str]], list[str]]:
    categorized: dict[str, list[str]] = defaultdict(list)
    named: list[str] = []
    for dirpath, dirnames, _ in os.walk(root):
        rel = Path(dirpath).relative_to(root)
        dirnames[:] = [d for d in dirnames if d not in IGNORE_DIRS and not d.startswith('.')]
        dirnames[:] = [d for d in dirnames if not is_planted_rel(rel / d)]
        depth = len(rel.parts)
        if depth > max_depth:
            dirnames[:] = []
            continue
        if not rel.parts:
            continue
        if is_planted_rel(rel):
            dirnames[:] = []
            continue
        name_lower = rel.name.lower()
        full_lower = str(rel).lower()
        if name_lower in ARCH_FOLDER_NAMES:
            named.append(name_lower)
        for category, keywords in ARCH_KEYWORDS.items():
            if any(kw in name_lower or kw in full_lower for kw in keywords):
                categorized[category].append(str(rel))
    return (
        {k: sorted(set(v))[:8] for k, v in categorized.items() if v},
        sorted(set(named))[:15],
    )


def detect_architecture_folders(root: Path, max_depth: int = 3) -> dict[str, list[str]]:
    folders, _ = walk_architecture_dirs(root, max_depth=max_depth)
    return folders


def detect_frameworks(
    root: Path,
    architecture_folder_names: list[str] | None = None,
    skipped: list[dict[str, str]] | None = None,
) -> dict[str, list[str]]:
    detected: dict[str, list[str]] = defaultdict(list)

    # Python
    py_confs = ['pyproject.toml', 'requirements.txt', 'requirements-dev.txt', 'Pipfile', 'setup.py']
    py_content = ''
    for conf in py_confs:
        p = root / conf
        if p.exists():
            try:
                py_content += p.read_text(encoding='utf-8', errors='ignore').lower() + '\n'
            except (OSError, UnicodeDecodeError) as exc:
                record_skip(skipped, p, root, exc)
    if py_content or (root / 'pyproject.toml').exists() or (root / 'requirements.txt').exists():
        detected['Package Manager'].append('pip / poetry / pipenv (Python)')
        if 'fastapi' in py_content:
            detected['Backend'].append('FastAPI')
        if 'django' in py_content:
            detected['Backend'].append('Django')
        if 'flask' in py_content:
            detected['Backend'].append('Flask')
        if 'sqlalchemy' in py_content:
            detected['Data'].append('SQLAlchemy')
        if 'celery' in py_content:
            detected['Async'].append('Celery')
        if 'pydantic' in py_content:
            detected['Data'].append('Pydantic')
        if any(x in py_content for x in ['langchain', 'langgraph', 'llama-index', 'llamaindex']):
            detected['AI'].append('LangChain / LangGraph / LlamaIndex')
        if any(x in py_content for x in ['openai', 'anthropic', 'groq', 'together']):
            detected['AI'].append('LLM SDKs')
        if 'crewai' in py_content or 'autogen' in py_content:
            detected['AI'].append('Multi-agent framework')

    # Node / JS / TS
    pkg = root / 'package.json'
    if pkg.exists():
        detected['Package Manager'].append('npm / yarn / pnpm')
        try:
            data = json.loads(pkg.read_text(encoding='utf-8', errors='ignore'))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            record_skip(skipped, pkg, root, exc)
            data = None
        if isinstance(data, dict):
            raw_deps = data.get('dependencies') or {}
            raw_dev = data.get('devDependencies') or {}
            deps = {}
            if isinstance(raw_deps, dict):
                deps.update(raw_deps)
            if isinstance(raw_dev, dict):
                deps.update(raw_dev)
            dep_str = ' '.join(str(k) for k in deps.keys()).lower()
            if 'react' in deps or 'react-dom' in deps:
                detected['Frontend'].append('React')
            if 'next' in deps:
                detected['Frontend'].append('Next.js')
            if 'vue' in deps:
                detected['Frontend'].append('Vue')
            if 'nuxt' in deps:
                detected['Frontend'].append('Nuxt')
            if 'svelte' in deps:
                detected['Frontend'].append('Svelte')
            if 'angular' in dep_str:
                detected['Frontend'].append('Angular')
            if '@nestjs/core' in deps or 'nestjs' in dep_str:
                detected['Backend'].append('NestJS')
            if 'express' in deps:
                detected['Backend'].append('Express')
            if 'fastify' in deps:
                detected['Backend'].append('Fastify')
            if 'typescript' in deps or (root / 'tsconfig.json').exists():
                detected['Language'].append('TypeScript')
            if 'vite' in deps:
                detected['Tooling'].append('Vite')

    # Go
    if (root / 'go.mod').exists():
        detected['Package Manager'].append('Go modules')
        detected['Language'].append('Go')

    # Rust
    if (root / 'Cargo.toml').exists():
        detected['Package Manager'].append('Cargo (Rust)')
        detected['Language'].append('Rust')

    # JVM
    if (root / 'pom.xml').exists() or list(root.glob('build.gradle*')) or list(root.glob('**/build.gradle*')):
        detected['Package Manager'].append('Maven / Gradle (JVM)')
        content = ''
        for f in list(root.glob('pom.xml')) + list(root.glob('**/build.gradle*'))[:5]:
            try:
                content += f.read_text(encoding='utf-8', errors='ignore').lower()
            except (OSError, UnicodeDecodeError) as exc:
                record_skip(skipped, f, root, exc)
        if 'spring' in content:
            detected['Backend'].append('Spring / Spring Boot')

    # PHP
    if (root / 'composer.json').exists():
        detected['Package Manager'].append('Composer (PHP)')

    # Infra & CI
    if (root / 'Dockerfile').exists() or list(root.glob('**/Dockerfile*')):
        detected['Infra'].append('Docker')
    if (root / 'docker-compose.yml').exists() or (root / 'docker-compose.yaml').exists() or list(root.glob('**/docker-compose*.yml')):
        detected['Infra'].append('Docker Compose')
    if list(root.glob('**/*.tf')) or (root / 'terraform').is_dir():
        detected['Infra'].append('Terraform')
    if list(root.glob('**/k8s/**')) or list(root.glob('**/kubernetes/**')) or list(root.glob('**/*deployment*.y*ml')):
        detected['Infra'].append('Kubernetes manifests')
    if (root / '.github' / 'workflows').exists():
        detected['CI/CD'].append('GitHub Actions')
    if (root / '.gitlab-ci.yml').exists():
        detected['CI/CD'].append('GitLab CI')
    if (root / 'Jenkinsfile').exists():
        detected['CI/CD'].append('Jenkins')

    # Docs
    if (root / 'docs').is_dir() or (root / 'doc').is_dir() or (root / 'documentation').is_dir():
        detected['Docs'].append('docs/ folder')
    if list(root.glob('**/adr/**')) or list(root.glob('**/ADRs/**')) or list(root.glob('**/*ADR*.md')):
        detected['Docs'].append('ADRs present')
    if (root / 'README.md').exists() or (root / 'README.rst').exists() or (root / 'README').exists():
        detected['Docs'].append('README')

    # Structure / Monorepo
    if (root / 'pnpm-workspace.yaml').exists() or (root / 'lerna.json').exists() or (root / 'nx.json').exists() or (root / 'turbo.json').exists():
        detected['Structure'].append('Monorepo / Workspace (pnpm/lerna/nx/turbo)')
    if (root / 'packages').is_dir() or (root / 'apps').is_dir() or (root / 'services').is_dir():
        detected['Structure'].append('Multi-package (packages/ / apps/ / services/)')

    if architecture_folder_names is None:
        _, architecture_folder_names = walk_architecture_dirs(root)
    if architecture_folder_names:
        detected['Architecture Folders'].extend(architecture_folder_names)

    return dict(detected)


def analyze_python_imports(
    root: Path,
    max_files: int = 250,
    skipped: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    """Basic import frequency for coupling signals."""
    import_counts: Counter[str] = Counter()
    files_scanned = 0
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in IGNORE_DIRS and not d.startswith('.')]
        for fn in filenames:
            if not fn.endswith('.py') or fn.startswith('.'):
                continue
            filepath = Path(dirpath) / fn
            try:
                with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read(80000)
                for match in re.finditer(r'^(?:from\s+([a-zA-Z0-9_\.]+)|import\s+([a-zA-Z0-9_\.]+))', content, re.MULTILINE):
                    mod = match.group(1) or match.group(2)
                    if mod:
                        top = mod.split('.')[0]
                        if top not in {'typing', 'collections', 'os', 'sys', 're', 'json', 'pathlib',
                                       'datetime', 'logging', 'unittest', 'pytest', 'abc', 'enum',
                                       'functools', 'itertools', 'contextlib', 'dataclasses'}:
                            import_counts[top] += 1
                files_scanned += 1
                if files_scanned >= max_files:
                    break
            except (OSError, UnicodeDecodeError) as exc:
                record_skip(skipped, filepath, root, exc)
                continue
        if files_scanned >= max_files:
            break
    return {
        'files_scanned': files_scanned,
        'top_imports': import_counts.most_common(15)
    }


def scan_project(root_path: str, max_depth: int = 5, top_n: int = 15,
                 max_files: int = 8000, as_json: bool = False) -> dict[str, Any]:
    root = Path(root_path).resolve()
    if not root.exists() or not root.is_dir():
        return {"error": f"Path {root} does not exist or is not a directory."}

    lang_loc: dict[str, int] = defaultdict(int)
    lang_files: dict[str, int] = defaultdict(int)
    ext_counts: dict[str, int] = defaultdict(int)
    largest_by_loc: list[tuple[int, str, str]] = []
    largest_by_size: list[tuple[int, str]] = []
    files_over_400: list[tuple[int, str]] = []
    total_files = 0
    total_source_files = 0
    test_files = 0
    file_count = 0
    skipped: list[dict[str, str]] = []

    arch_folders, arch_names = walk_architecture_dirs(root, max_depth=max_depth)
    frameworks = detect_frameworks(root, architecture_folder_names=arch_names, skipped=skipped)

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in IGNORE_DIRS and not d.startswith('.')]
        rel_path_obj = Path(dirpath).relative_to(root)
        rel_depth = len(rel_path_obj.parts)
        if rel_depth > max_depth:
            continue

        for filename in filenames:
            if filename.startswith('.'):
                continue
            filepath = Path(dirpath) / filename
            rel_path = str(filepath.relative_to(root))
            try:
                size = filepath.stat().st_size
            except OSError as exc:
                record_skip(skipped, filepath, root, exc)
                size = 0

            ext = filepath.suffix.lower() or 'no_ext'
            ext_counts[ext] += 1
            total_files += 1
            file_count += 1
            if file_count > max_files:
                break

            is_test = bool(re.search(r'(^|/)(test|tests|spec|specs|__tests__)(/|$)', rel_path, re.I) or
                           re.search(r'(test|spec)', filename, re.I))
            if is_test:
                test_files += 1

            lang = SOURCE_EXTS.get(ext)
            if lang and size < 8_000_000:  # skip giant generated/binary-ish
                loc = estimate_loc(filepath, lang, skipped=skipped, rel_path=rel_path)
                if loc > 0:
                    lang_loc[lang] += loc
                    lang_files[lang] += 1
                    total_source_files += 1
                    largest_by_loc.append((loc, rel_path, lang))
                    if loc >= 400:
                        files_over_400.append((loc, rel_path))

            largest_by_size.append((size, rel_path))

        if file_count > max_files:
            break

    largest_by_loc.sort(reverse=True)
    largest_by_size.sort(reverse=True)
    files_over_400.sort(reverse=True)

    python_imports = None
    if lang_loc.get('Python', 0) > 300 or lang_files.get('Python', 0) > 8:
        python_imports = analyze_python_imports(root, skipped=skipped)

    has_readme = any((root / name).exists() for name in ['README.md', 'README.rst', 'README', 'readme.md'])
    has_docs = bool(arch_folders.get('docs')) or (root / 'docs').is_dir() or (root / 'doc').is_dir()
    has_adr = bool(list(root.glob('**/adr/**')) or list(root.glob('**/ADRs/**')) or
                   list(root.glob('**/*ADR*.md')) or list(root.glob('**/architecture-decision*')))

    test_ratio = round(test_files / max(total_source_files, 1), 3)

    notes = [
        "LOC is approximate (non-blank / non-comment lines, per-file cap applied).",
        "Large files or high concentration of LOC in few modules → signals for Single Responsibility, Cohesion, Maintainability.",
        "Low test_ratio or missing test folders → impacts Testability & Observability scores.",
        "Framework detection + architecture folders help score SoC, Domain Alignment, Modularity, and stack adherence (principle 15).",
        "Python import hints give rough coupling signals (high concentration on few internal modules can indicate tight coupling)."
    ]
    if skipped:
        notes.append(
            f"Skipped {len(skipped)} path(s) due to OSError/UnicodeDecodeError/JSON errors (see skipped)."
        )

    result = {
        "project_root": str(root),
        "summary": {
            "total_files_scanned": total_files,
            "total_source_files": total_source_files,
            "test_files": test_files,
            "test_ratio": test_ratio,
            "languages_by_loc": dict(sorted(lang_loc.items(), key=lambda x: -x[1])),
            "languages_by_files": dict(sorted(lang_files.items(), key=lambda x: -x[1])),
            "top_extensions": dict(sorted(ext_counts.items(), key=lambda x: -x[1])[:15]),
            "max_depth_used": max_depth,
            "files_processed_limit": max_files
        },
        "frameworks_and_stack": frameworks,
        "architecture_folders": arch_folders,
        "largest_files_by_loc": [
            {"loc": loc, "path": path, "lang": lang} for loc, path, lang in largest_by_loc[:top_n]
        ],
        "largest_files_by_size_kb": [
            {"size_kb": round(s / 1024, 1), "path": p} for s, p in largest_by_size[:top_n]
        ],
        "files_over_400_loc": [
            {"loc": loc, "path": path} for loc, path in files_over_400[:12]
        ],
        "documentation": {
            "has_readme": has_readme,
            "has_docs_folder": has_docs,
            "has_adr_or_architecture_docs": has_adr
        },
        "python_import_hints": python_imports,
        "skipped": skipped,
        "notes": notes
    }

    if as_json:
        return result

    # Human-readable output
    lines = []
    lines.append(f"\n=== Enhanced Project Scan: {root} ===\n")
    lines.append("## Summary")
    lines.append(f"  Total files scanned : {total_files}")
    lines.append(f"  Source files (LOC)  : {total_source_files}")
    lines.append(f"  Test-related files  : {test_files}  (ratio ≈ {test_ratio:.1%})")
    lines.append("")
    lines.append("## Languages by estimated LOC")
    for lang, loc in result["summary"]["languages_by_loc"].items():
        nfiles = lang_files[lang]
        lines.append(f"  {lang:15} : {loc:7d} LOC  ({nfiles} files)")
    lines.append("")
    lines.append("## Detected Frameworks / Stack / Structure")
    if frameworks:
        for cat, items in frameworks.items():
            lines.append(f"  {cat}: {', '.join(items)}")
    else:
        lines.append("  (no strong signals detected)")
    lines.append("")
    lines.append("## Architecture-relevant folders")
    if arch_folders:
        for cat, paths in arch_folders.items():
            lines.append(f"  {cat}: {', '.join(paths[:6])}")
    else:
        lines.append("  (no conventional architecture folders strongly detected)")
    lines.append("")
    lines.append(f"## Top {top_n} files by LOC")
    for item in result["largest_files_by_loc"]:
        lines.append(f"  {item['loc']:5d} LOC  [{item['lang']}]  {item['path']}")
    if files_over_400:
        lines.append("")
        lines.append("## Files ≥ 400 LOC (potential SRP / cohesion / maintainability risks)")
        for loc, path in files_over_400[:10]:
            lines.append(f"  {loc:5d} LOC  {path}")
    lines.append("")
    lines.append("## Documentation signals")
    lines.append(f"  README: {'yes' if has_readme else 'no'} | docs folder: {'yes' if has_docs else 'no'} | ADRs / arch docs: {'yes' if has_adr else 'no'}")
    if python_imports:
        lines.append("")
        lines.append("## Python import hints (coupling signals)")
        lines.append(f"  Files scanned: {python_imports['files_scanned']}")
        top = ", ".join(f"{m}({c})" for m, c in python_imports['top_imports'][:12])
        lines.append(f"  Top modules : {top}")
    lines.append("\n=== Scan complete ===")
    lines.append("Feed these metrics into scoring: Maintainability, Cohesion, SoC, Testability, Domain Alignment, Stack practices.")
    lines.append("")
    return {"text": "\n".join(lines), "data": result}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Enhanced Project Scanner for Arquitectura Software Analyzer.")
    parser.add_argument("path", help="Path to project root")
    parser.add_argument("--max-depth", type=int, default=5, help="Maximum directory depth to scan")
    parser.add_argument("--top-n", type=int, default=15, help="Number of largest files to report")
    parser.add_argument("--max-files", type=int, default=8000, help="Safety limit on number of files processed")
    parser.add_argument("--json", action="store_true", help="Output full structured JSON instead of human text")
    args = parser.parse_args()

    out = scan_project(args.path, args.max_depth, args.top_n, args.max_files, as_json=args.json)
    if "error" in out:
        print(out["error"])
        sys.exit(1)
    if args.json:
        print(json.dumps(out, indent=2, ensure_ascii=False, default=str))
    else:
        if isinstance(out, dict) and "text" in out:
            print(out["text"])
        else:
            print(json.dumps(out, indent=2, default=str))
