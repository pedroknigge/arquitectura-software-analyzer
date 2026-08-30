#!/usr/bin/env python3
"""Recompute overall and rank from 15 principle integers.

Stdlib only. The agent classifies evidence and assigns 0–10 per principle.
This script does not invent principle scores. Formula and rank bands live in
``references/scoring.md``.

Exit 0 if arithmetic + rank match; exit 1 on mismatch; exit 2 on usage.
"""

from __future__ import annotations

import json
import re
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
from report_parse import header_index, parse_meta, parse_rank, parse_tables  # noqa: E402

SCHEMA = "arquitectura-report/0.1"

CANONICAL = [
    "Separation of Concerns",
    "High Cohesion",
    "Low Coupling",
    "Single Responsibility (Arch)",
    "Dependency Inversion & IoC",
    "Open/Closed",
    "Encapsulation & Abstraction",
    "Modularity, Reusability & Composability",
    "Scalability, Performance & Efficiency",
    "Resilience, Fault Tolerance & Reliability",
    "Security by Design",
    "Maintainability, Evolvability & Tech Debt",
    "Testability & Observability",
    "Domain Alignment & Business Logic Separation",
    "Stack-Specific Best Practices",
]

PRINCIPLE_KEYS = [name.lower() for name in CANONICAL]

ALIASES = {
    "soc": "separation of concerns",
    "separation of concerns": "separation of concerns",
    "separation of concerns (soc)": "separation of concerns",
    "high cohesion": "high cohesion",
    "high cohesion within components": "high cohesion",
    "low coupling": "low coupling",
    "low coupling between components": "low coupling",
    "single responsibility (arch)": "single responsibility (arch)",
    "single responsibility at architectural level": "single responsibility (arch)",
    "single responsibility": "single responsibility (arch)",
    "srp": "single responsibility (arch)",
    "dependency inversion & ioc": "dependency inversion & ioc",
    "dependency inversion (dip) & inversion of control": "dependency inversion & ioc",
    "dependency inversion principle (dip) & inversion of control": "dependency inversion & ioc",
    "dependency inversion": "dependency inversion & ioc",
    "dip": "dependency inversion & ioc",
    "open/closed": "open/closed",
    "open/closed principle": "open/closed",
    "open/closed principle (extensibility)": "open/closed",
    "ocp": "open/closed",
    "encapsulation & abstraction": "encapsulation & abstraction",
    "encapsulation, abstraction & information hiding": "encapsulation & abstraction",
    "encapsulation": "encapsulation & abstraction",
    "modularity, reusability & composability": "modularity, reusability & composability",
    "modularity": "modularity, reusability & composability",
    "scalability, performance & efficiency": "scalability, performance & efficiency",
    "scalability, performance & resource efficiency": "scalability, performance & efficiency",
    "scalability": "scalability, performance & efficiency",
    "resilience, fault tolerance & reliability": "resilience, fault tolerance & reliability",
    "resilience": "resilience, fault tolerance & reliability",
    "security by design": "security by design",
    "security": "security by design",
    "maintainability, evolvability & tech debt": "maintainability, evolvability & tech debt",
    "maintainability, evolvability & technical debt management": "maintainability, evolvability & tech debt",
    "maintainability": "maintainability, evolvability & tech debt",
    "testability & observability": "testability & observability",
    "domain alignment & business logic separation": "domain alignment & business logic separation",
    "domain alignment & business logic separation (ddd-oriented)": "domain alignment & business logic separation",
    "domain alignment": "domain alignment & business logic separation",
    "stack-specific best practices": "stack-specific best practices",
    "adherence to stack-specific best practices & standards": "stack-specific best practices",
    "stack-specific best practices & standards": "stack-specific best practices",
}

RANKS = ("Excellent", "Good", "Fair", "Poor")

USAGE = (
    "usage: score_report.py INPUT.md|INPUT.json "
    "[--json OUT.json] [--require-evidence]"
)
SCORE_INT_RE = re.compile(r"0*(?:10|[0-9])$")
CENSUS_BANDS = ("9–10", "7–8", "5–6", "3–4", "0–2")
CENSUS_BAND_ALIASES = {
    "9-10": "9–10",
    "9–10": "9–10",
    "7-8": "7–8",
    "7–8": "7–8",
    "5-6": "5–6",
    "5–6": "5–6",
    "3-4": "3–4",
    "3–4": "3–4",
    "0-2": "0–2",
    "0–2": "0–2",
}


def package_version() -> str:
    path = ROOT / "VERSION"
    try:
        return path.read_text(encoding="utf-8").strip() or "0.1.0"
    except OSError:
        return "0.1.0"


VERSION = package_version()


def round_half_up(value: Decimal, ndigits: int = 1) -> float:
    if ndigits == 0:
        quant = Decimal("1")
    else:
        quant = Decimal("0." + "0" * (ndigits - 1) + "1")
    return float(value.quantize(quant, rounding=ROUND_HALF_UP))


def fold(name: str) -> str:
    text = (name or "").strip().lower()
    text = re.sub(r"^\d+[\.\):]\s*", "", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def is_deep_mode(audit_mode: str) -> bool:
    return fold(audit_mode).startswith("deep")


def evidence_required(require_flag: bool, audit_mode: str) -> bool:
    return bool(require_flag) or is_deep_mode(audit_mode)


def norm_principle(name: str) -> str | None:
    text = fold(name)
    if not text:
        return None
    if text in ALIASES:
        return ALIASES[text]
    if text in PRINCIPLE_KEYS:
        return text
    stripped = re.sub(r"\s*\(.*\)$", "", text).strip()
    if stripped and stripped in ALIASES:
        return ALIASES[stripped]
    if stripped and stripped in PRINCIPLE_KEYS:
        return stripped
    return None


def overall_from_scores(scores: dict[str, int]) -> float | None:
    if any(k not in scores for k in PRINCIPLE_KEYS):
        return None
    total = sum(Decimal(scores[k]) for k in PRINCIPLE_KEYS)
    return round_half_up(total / Decimal(15), 1)


def rank_for(overall: float) -> str:
    if overall >= 8.5:
        return "Excellent"
    if overall >= 7.0:
        return "Good"
    if overall >= 5.5:
        return "Fair"
    return "Poor"


def parse_overall(raw: str) -> float | None:
    text = (raw or "").strip()
    if not text:
        return None
    try:
        return float(text.split("/")[0].strip())
    except ValueError:
        return None


def parse_coverage(raw: str) -> int | None:
    text = (raw or "").strip().rstrip("%")
    if not text:
        return None
    try:
        return int(float(text))
    except ValueError:
        return None


def parse_int_score(raw: str) -> int | None:
    text = (raw or "").strip()
    if not text or text in {"—", "-", "n/a", "N/A"}:
        return None
    if not SCORE_INT_RE.fullmatch(text):
        return None
    n = int(text)
    if 0 <= n <= 10:
        return n
    return None


def scorecard_table(tables: dict[str, list[list[str]]]) -> list[list[str]] | None:
    for key, rows in tables.items():
        if "scorecard" in key:
            return rows
    for rows in tables.values():
        if rows and header_index(rows[0], "principle") is not None:
            return rows
    return None


def census_table(tables: dict[str, list[list[str]]]) -> list[list[str]] | None:
    for key, rows in tables.items():
        if "score census" in key or key == "census":
            return rows
    return None


def scores_from_table(table: list[list[str]] | None) -> tuple[dict[str, int], dict[str, str], list[str]]:
    scores: dict[str, int] = {}
    evidence: dict[str, str] = {}
    errors: list[str] = []
    if not table or len(table) < 2:
        return scores, evidence, errors
    header = table[0]
    i_prin = header_index(header, "principle")
    i_score = header_index(header, "score (0-10)", "score")
    i_ev = header_index(header, "key evidence", "evidence")
    if i_prin is None or i_score is None:
        errors.append("Scorecard table needs Principle and Score columns")
        return scores, evidence, errors
    for row in table[1:]:
        if i_prin >= len(row):
            continue
        raw_name = row[i_prin].strip()
        if not raw_name:
            continue
        key = norm_principle(raw_name)
        if key is None:
            errors.append(f"unknown principle: {raw_name!r}")
            continue
        if key in scores:
            errors.append(f"duplicate principle: {key}")
        raw = row[i_score] if i_score < len(row) else ""
        score = parse_int_score(raw)
        if score is None:
            errors.append(f"{key}: score is not an integer 0–10 ({raw!r})")
            continue
        scores[key] = score
        if i_ev is not None and i_ev < len(row):
            evidence[key] = row[i_ev].strip()
        elif key not in evidence:
            evidence[key] = ""
    return scores, evidence, errors


def evidence_from_json(payload: dict) -> tuple[dict[str, str] | None, list[str]]:
    if "evidence" not in payload:
        return None, []
    raw = payload.get("evidence")
    errors: list[str] = []
    if not isinstance(raw, dict):
        return None, ["evidence must be an object"]
    evidence: dict[str, str] = {}
    for name, value in raw.items():
        key = norm_principle(str(name))
        if key is None:
            errors.append(f"unknown evidence principle: {name!r}")
            continue
        if key in evidence:
            errors.append(f"duplicate evidence principle: {key}")
        if value is None:
            evidence[key] = ""
        elif not isinstance(value, str):
            errors.append(f"{key}: evidence is not a string ({value!r})")
            continue
        else:
            evidence[key] = value.strip()
    return evidence, errors


def scores_from_json(payload: dict) -> tuple[dict[str, int], list[str]]:
    raw = payload.get("scores") or {}
    scores: dict[str, int] = {}
    errors: list[str] = []
    if not isinstance(raw, dict):
        return scores, ["scores must be an object"]
    for name, value in raw.items():
        key = norm_principle(str(name))
        if key is None:
            errors.append(f"unknown principle: {name!r}")
            continue
        if key in scores:
            errors.append(f"duplicate principle: {key}")
        if isinstance(value, bool) or not isinstance(value, int):
            errors.append(f"{key}: score is not an integer ({value!r})")
            continue
        n = value
        if n < 0 or n > 10:
            errors.append(f"{key}: score {n} out of 0–10")
            continue
        scores[key] = n
    return scores, errors


def coverage_pct(evidence: dict[str, str], scores: dict[str, int]) -> int | None:
    if not scores:
        return None
    covered = sum(1 for k in PRINCIPLE_KEYS if (evidence.get(k) or "").strip())
    return int(round_half_up(Decimal(covered) * Decimal(100) / Decimal(15), 0))


def missing_principles(scores: dict[str, int]) -> list[str]:
    return [name for name, key in zip(CANONICAL, PRINCIPLE_KEYS) if key not in scores]


def empty_evidence_errors(evidence: dict[str, str] | None, scores: dict[str, int]) -> list[str]:
    if evidence is None:
        return ["evidence required but missing"]
    errors: list[str] = []
    for name, key in zip(CANONICAL, PRINCIPLE_KEYS):
        if key not in scores:
            continue
        if not (evidence.get(key) or "").strip():
            errors.append(f"{name}: empty evidence")
    return errors


def parse_census_counts(table: list[list[str]] | None) -> tuple[dict[str, int] | None, list[str]]:
    """Return band→count when a census table is present; None if absent."""
    if not table or len(table) < 2:
        return None, []
    header = table[0]
    i_band = header_index(header, "band")
    i_count = header_index(header, "count")
    errors: list[str] = []
    if i_band is None or i_count is None:
        errors.append("Score census table needs Band and Count columns")
        return {}, errors
    counts: dict[str, int] = {}
    for row in table[1:]:
        if i_band >= len(row):
            continue
        band_raw = row[i_band].strip()
        if not band_raw:
            continue
        band = CENSUS_BAND_ALIASES.get(band_raw) or CENSUS_BAND_ALIASES.get(band_raw.replace("–", "-"))
        if band is None:
            errors.append(f"unknown census band: {band_raw!r}")
            continue
        raw_count = row[i_count] if i_count < len(row) else ""
        text = (raw_count or "").strip()
        if not text:
            errors.append(f"census band {band}: count missing")
            continue
        try:
            n = int(text)
        except ValueError:
            errors.append(f"census band {band}: count is not an integer ({raw_count!r})")
            continue
        if n < 0:
            errors.append(f"census band {band}: count {n} is negative")
            continue
        if band in counts:
            errors.append(f"duplicate census band: {band}")
        counts[band] = n
    return counts, errors


def census_from_json(payload: dict) -> tuple[dict[str, int] | None, list[str]]:
    if "census" not in payload:
        return None, []
    raw = payload.get("census")
    errors: list[str] = []
    if isinstance(raw, list):
        if len(raw) != 5:
            return {}, ["census list must have 5 band counts"]
        counts: dict[str, int] = {}
        for band, value in zip(CENSUS_BANDS, raw):
            if isinstance(value, bool) or not isinstance(value, int):
                errors.append(f"census band {band}: count is not an integer ({value!r})")
                continue
            if value < 0:
                errors.append(f"census band {band}: count {value} is negative")
                continue
            counts[band] = value
        return counts, errors
    if not isinstance(raw, dict):
        return None, ["census must be an object or list of 5 ints"]
    counts = {}
    for name, value in raw.items():
        band = CENSUS_BAND_ALIASES.get(str(name).strip()) or CENSUS_BAND_ALIASES.get(
            str(name).strip().replace("–", "-")
        )
        if band is None:
            errors.append(f"unknown census band: {name!r}")
            continue
        if isinstance(value, bool) or not isinstance(value, int):
            errors.append(f"census band {band}: count is not an integer ({value!r})")
            continue
        if value < 0:
            errors.append(f"census band {band}: count {value} is negative")
            continue
        if band in counts:
            errors.append(f"duplicate census band: {band}")
        counts[band] = value
    return counts, errors


def validate_census(counts: dict[str, int] | None) -> list[str]:
    if counts is None:
        return []
    errors: list[str] = []
    missing = [b for b in CENSUS_BANDS if b not in counts]
    if missing:
        errors.append("census missing bands: " + ", ".join(missing))
    total = sum(counts.values())
    if total != 15:
        errors.append(f"census counts sum to {total}, expected 15")
    return errors


def validate_scores(
    scores: dict[str, int],
    *,
    reported_overall: float | None,
    reported_rank: str,
    reported_coverage: int | None,
    evidence: dict[str, str] | None = None,
    require_evidence: bool = False,
    census: dict[str, int] | None = None,
) -> tuple[list[str], dict]:
    errors: list[str] = []
    missing = missing_principles(scores)
    if missing:
        errors.append("missing principles: " + ", ".join(missing))
        overall = None
        rank = None
    else:
        overall = overall_from_scores(scores)
        rank = rank_for(overall) if overall is not None else None
        if overall is None:
            errors.append("overall: no principle scores")
        elif reported_overall is not None and abs(reported_overall - overall) > 0.001:
            errors.append(f"Overall Score {reported_overall} != computed {overall}")
        elif reported_overall is None:
            errors.append("Overall Score header missing")
        got_rank = parse_rank(reported_rank)
        if overall is not None:
            if not (reported_rank or "").strip():
                errors.append("Rank header missing")
            elif not got_rank:
                errors.append(f"Rank {reported_rank!r} is not a rank token")
            elif got_rank != rank:
                errors.append(f"Rank {got_rank!r} != computed {rank!r}")
    if require_evidence:
        errors.extend(empty_evidence_errors(evidence, scores))
    expect_cov = coverage_pct(evidence, scores) if evidence is not None else None
    if (
        evidence is not None
        and reported_coverage is not None
        and expect_cov is not None
        and reported_coverage != expect_cov
    ):
        errors.append(f"Evidence coverage {reported_coverage}% != computed {expect_cov}%")
    errors.extend(validate_census(census))
    payload = {
        "schema": SCHEMA,
        "version": VERSION,
        "overall": overall,
        "rank": rank,
        "evidence_coverage": reported_coverage if reported_coverage is not None else expect_cov,
        "scores": {k: scores[k] for k in PRINCIPLE_KEYS if k in scores},
        "missing": missing,
        "errors": errors,
    }
    if evidence is not None:
        payload["evidence"] = {k: evidence.get(k, "") for k in PRINCIPLE_KEYS if k in scores}
    if census is not None:
        payload["census"] = {b: census[b] for b in CENSUS_BANDS if b in census}
    return errors, payload


def validate_markdown(md: str, *, require_evidence: bool = False) -> tuple[list[str], dict]:
    meta = parse_meta(md)
    tables = parse_tables(md)
    table = scorecard_table(tables)
    scores, evidence, parse_errors = scores_from_table(table)
    if table is None:
        parse_errors.append("Scorecard table missing")
    census_rows = census_table(tables)
    census, census_errors = parse_census_counts(census_rows)
    parse_errors.extend(census_errors)
    audit_mode = meta.get("Audit mode", "")
    need_evidence = evidence_required(require_evidence, audit_mode)
    errors, payload = validate_scores(
        scores,
        reported_overall=parse_overall(meta.get("Overall Score", "")),
        reported_rank=meta.get("Rank", ""),
        reported_coverage=parse_coverage(meta.get("Evidence coverage", "")),
        evidence=evidence,
        require_evidence=need_evidence,
        census=census,
    )
    payload["project"] = meta.get("Project", "")
    payload["date"] = meta.get("Date", "")
    payload["audit_mode"] = audit_mode
    payload["errors"] = parse_errors + errors
    return payload["errors"], payload


def validate_json_payload(data: dict, *, require_evidence: bool = False) -> tuple[list[str], dict]:
    scores, parse_errors = scores_from_json(data)
    evidence, evidence_errors = evidence_from_json(data)
    parse_errors.extend(evidence_errors)
    census, census_errors = census_from_json(data)
    parse_errors.extend(census_errors)
    overall_raw = data.get("overall")
    reported_overall: float | None
    if overall_raw is None or overall_raw == "":
        reported_overall = None
    else:
        try:
            reported_overall = float(overall_raw)
        except (TypeError, ValueError):
            reported_overall = None
            parse_errors.append(f"overall is not a number: {overall_raw!r}")
    audit_mode = str(data.get("audit_mode") or "")
    need_evidence = evidence_required(require_evidence, audit_mode)
    errors, payload = validate_scores(
        scores,
        reported_overall=reported_overall,
        reported_rank=str(data.get("rank") or ""),
        reported_coverage=data.get("evidence_coverage")
        if isinstance(data.get("evidence_coverage"), int)
        else parse_coverage(str(data.get("evidence_coverage") or "")),
        evidence=evidence,
        require_evidence=need_evidence,
        census=census,
    )
    payload["project"] = data.get("project", "")
    payload["date"] = data.get("date", "")
    payload["audit_mode"] = audit_mode
    payload["errors"] = parse_errors + errors
    return payload["errors"], payload


def main(argv: list[str]) -> int:
    if len(argv) < 2 or argv[1] in {"-h", "--help"}:
        print(USAGE, file=sys.stderr)
        return 2
    src: Path | None = None
    json_out: Path | None = None
    require_evidence = False
    args = argv[1:]
    i = 0
    while i < len(args):
        if args[i] == "--json" and i + 1 < len(args):
            json_out = Path(args[i + 1])
            i += 2
        elif args[i] == "--require-evidence":
            require_evidence = True
            i += 1
        elif args[i].startswith("-"):
            print(USAGE, file=sys.stderr)
            return 2
        else:
            src = Path(args[i])
            i += 1
    if src is None:
        print(USAGE, file=sys.stderr)
        return 2
    if not src.is_file():
        print(f"error: input not found: {src}", file=sys.stderr)
        return 1
    try:
        text = src.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    if src.suffix.lower() == ".json":
        try:
            data = json.loads(text)
        except json.JSONDecodeError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
        if not isinstance(data, dict):
            print("error: json root must be an object", file=sys.stderr)
            return 1
        errors, payload = validate_json_payload(data, require_evidence=require_evidence)
    else:
        errors, payload = validate_markdown(text, require_evidence=require_evidence)
    dest = json_out
    if dest is not None:
        dest.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    if errors:
        print(f"{src}: {len(errors)} error(s)", file=sys.stderr)
        for err in errors:
            print(f"- {err}", file=sys.stderr)
        return 1
    print(str(src))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
