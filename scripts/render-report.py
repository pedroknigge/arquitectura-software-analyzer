#!/usr/bin/env python3
"""Render an architecture-analyzer markdown report into self-contained HTML.

Stdlib only. Offline (system fonts). Does not invent scores, overall, or rank
tokens — it styles whatever the markdown already contains. Math lives in
``scripts/score_report.py`` (ADR 0001).
"""

from __future__ import annotations

import html
import re
import sys
from pathlib import Path

META_LABELS = (
    "Project",
    "Date",
    "Audit mode",
    "Overall Score",
    "Rank",
    "Evidence coverage",
)

SKIP_BODY_HEADINGS = {
    "scorecard",
}

RANK_CLASS = {
    "Excellent": "excellent",
    "Good": "good",
    "Fair": "fair",
    "Poor": "poor",
}
RANK_TOKEN_RE = re.compile(r"(Excellent|Good|Fair|Poor)(?:\s+\(.*\))?$")


def esc(text: str) -> str:
    return html.escape(text, quote=True)


def inline(text: str) -> str:
    text = esc(text)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", text)
    return text


def strip_inline_md(text: str) -> str:
    text = text.strip()
    text = re.sub(r"^`+|`+$", "", text)
    text = re.sub(r"\*\*", "", text)
    return text.strip()


def parse_meta(md: str) -> dict[str, str]:
    meta: dict[str, str] = {}
    for label in META_LABELS:
        m = re.search(
            rf"^\*\*{re.escape(label)}:\*\*\s*(.+?)\s*$",
            md,
            re.MULTILINE,
        )
        if m:
            meta[label] = strip_inline_md(m.group(1))
    return meta


def parse_tables(md: str) -> dict[str, list[list[str]]]:
    """Map lowercase heading → table rows (header first)."""
    tables: dict[str, list[list[str]]] = {}
    heading = ""
    lines = md.splitlines()
    i = 0
    while i < len(lines):
        h = re.match(r"^#{2,6}\s+(.+)$", lines[i])
        if h:
            heading = re.sub(r"\s+", " ", h.group(1)).strip().lower()
            heading = re.sub(r"^\d+\.\s+", "", heading)
            heading = re.sub(r"\s*\(.*\)$", "", heading)
            i += 1
            continue
        if lines[i].lstrip().startswith("|") and heading:
            rows: list[list[str]] = []
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                raw = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{3,}:?", c.replace(" ", "")) for c in raw):
                    rows.append(raw)
                i += 1
            if rows:
                tables[heading] = rows
            continue
        i += 1
    return tables


def extract_score(raw: str) -> str:
    m = re.search(r"(\d+(?:\.\d+)?)", raw or "")
    return m.group(1) if m else "—"


def score_number(raw: str) -> float | None:
    m = re.search(r"(\d+(?:\.\d+)?)", raw or "")
    return float(m.group(1)) if m else None


def rank_token(raw: str) -> str:
    """Exact rank token; optional trailing parenthetical. Slash lists are not a rank."""
    text = (raw or "").strip()
    m = RANK_TOKEN_RE.fullmatch(text)
    return m.group(1) if m else ""


def rank_class(rank: str) -> str:
    token = rank_token(rank)
    return RANK_CLASS.get(token, "na")


def project_name(path: str) -> str:
    if not path:
        return "untitled"
    cleaned = path.strip().strip("`").rstrip("/")
    return Path(cleaned).name or cleaned


def ticks(score: float | None) -> str:
    filled = 0 if score is None else max(0, min(10, int(round(score))))
    cells = []
    for i in range(10):
        cls = "on" if i < filled else "off"
        cells.append(f'<i class="{cls}"></i>')
    return '<span class="ticks">' + "".join(cells) + "</span>"


def _header_index(header: list[str], *names: str) -> int | None:
    lowered = [h.lower() for h in header]
    for name in names:
        if name in lowered:
            return lowered.index(name)
    for i, h in enumerate(lowered):
        for name in names:
            if name in h:
                return i
    return None


def render_scorecard(table: list[list[str]] | None) -> str:
    if not table or len(table) < 2:
        return ""
    header = table[0]
    i_prin = _header_index(header, "principle")
    i_score = _header_index(header, "score (0-10)", "score")
    if i_prin is None or i_score is None:
        return ""
    i_ev = _header_index(header, "key evidence", "evidence")
    cards = []
    for row in table[1:]:
        if max(i_prin, i_score) >= len(row):
            continue
        prin = strip_inline_md(row[i_prin])
        score_raw = strip_inline_md(row[i_score])
        evidence = (
            strip_inline_md(row[i_ev]) if i_ev is not None and i_ev < len(row) else ""
        )
        n = score_number(score_raw)
        if n is None:
            band = "na"
        elif n >= 9:
            band = "excellent"
        elif n >= 7:
            band = "good"
        elif n >= 5:
            band = "fair"
        else:
            band = "poor"
        notes_html = f'<p class="notes">{inline(evidence)}</p>' if evidence else ""
        display = score_raw if n is None else (str(int(n)) if n == int(n) else score_raw)
        cards.append(
            f"""<article class="cat {band}">
  <header>
    <span class="cat-name">{esc(prin)}</span>
    <span class="pill {band}">{esc(display)}</span>
  </header>
  <div class="cat-score">
    <b>{esc(display)}</b>
    {ticks(n)}
  </div>
  {notes_html}
</article>"""
        )
    if not cards:
        return ""
    return (
        '<section class="scorecard"><h2>Scorecard</h2><div class="cat-grid">'
        + "".join(cards)
        + "</div></section>"
    )


def split_cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def is_sep_row(cells: list[str]) -> bool:
    return bool(cells) and all(re.fullmatch(r":?-{3,}:?", c.replace(" ", "")) for c in cells)


def md_body_html(md: str) -> str:
    """Convert report markdown to HTML, skipping dashboard-duplicated sections."""
    lines = md.splitlines()
    out: list[str] = []
    i = 0
    skip = False
    while i < len(lines) and (not lines[i].strip() or lines[i].startswith("# ")):
        i += 1
    while i < len(lines):
        m = re.match(r"^\*\*([^:*]+):\*\*\s+", lines[i])
        if m and m.group(1) in META_LABELS:
            i += 1
            continue
        break

    para: list[str] = []

    def flush_para() -> None:
        nonlocal para
        if not para:
            return
        text = " ".join(para)
        para = []
        out.append(f"<p>{inline(text)}</p>")

    while i < len(lines):
        line = lines[i]
        heading = re.match(r"^(#{2,6})\s+(.+)$", line)
        if heading:
            flush_para()
            level = len(heading.group(1))
            title = heading.group(2).strip()
            key = re.sub(r"\s+", " ", title).strip().lower()
            key = re.sub(r"^\d+\.\s+", "", key)
            key = re.sub(r"\s*\(.*\)$", "", key)
            skip = key in SKIP_BODY_HEADINGS
            if not skip:
                tag = f"h{min(level, 4)}"
                slug = re.sub(r"[^a-z0-9]+", "-", key).strip("-")
                out.append(f'<{tag} id="{esc(slug)}">{inline(title)}</{tag}>')
            i += 1
            continue

        if skip:
            i += 1
            continue

        if line.startswith("```"):
            flush_para()
            fence = line[3:].strip()
            i += 1
            buf: list[str] = []
            while i < len(lines) and not lines[i].startswith("```"):
                buf.append(lines[i])
                i += 1
            if i < len(lines):
                i += 1
            lang = f' class="lang-{esc(fence)}"' if fence else ""
            out.append(f"<pre{lang}><code>{esc(chr(10).join(buf))}</code></pre>")
            continue

        if line.lstrip().startswith("|"):
            flush_para()
            rows: list[list[str]] = []
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                cells = split_cells(lines[i])
                if not is_sep_row(cells):
                    rows.append(cells)
                i += 1
            if rows:
                thead = "".join(f"<th>{inline(c)}</th>" for c in rows[0])
                body = []
                for row in rows[1:]:
                    tds = "".join(f"<td>{inline(c)}</td>" for c in row)
                    body.append(f"<tr>{tds}</tr>")
                out.append(
                    f"<div class='table-wrap'><table><thead><tr>{thead}</tr></thead>"
                    f"<tbody>{''.join(body)}</tbody></table></div>"
                )
            continue

        ul = re.match(r"^[-*]\s+(.+)$", line)
        ol = re.match(r"^(\d+)\.\s+(.+)$", line)
        if ul or ol:
            flush_para()
            ordered = bool(ol)
            tag = "ol" if ordered else "ul"
            items: list[str] = []
            while i < len(lines):
                um = re.match(r"^[-*]\s+(.+)$", lines[i])
                om = re.match(r"^\d+\.\s+(.+)$", lines[i])
                if ordered and om:
                    items.append(f"<li>{inline(om.group(1))}</li>")
                elif not ordered and um:
                    items.append(f"<li>{inline(um.group(1))}</li>")
                elif not lines[i].strip():
                    break
                else:
                    break
                i += 1
            out.append(f"<{tag}>{''.join(items)}</{tag}>")
            continue

        if not line.strip():
            flush_para()
            i += 1
            continue

        para.append(line.strip())
        i += 1

    flush_para()
    return "\n".join(out)


CSS = """
:root {
  --bg: #0b0f14;
  --paper: #121821;
  --ink: #e8eef6;
  --muted: #9aa8b8;
  --faint: #6e7c8c;
  --line: #1e2833;
  --line-strong: #2c3a4a;
  --excellent: #3dd68c;
  --good: #7ec8ff;
  --fair: #e8a317;
  --poor: #ff5d4a;
  --na: #6e7c8c;
  --font-display: ui-sans-serif, system-ui, "Segoe UI", sans-serif;
  --font-sans: ui-sans-serif, system-ui, "Segoe UI", sans-serif;
  --font-mono: ui-monospace, "SFMono-Regular", Menlo, Consolas, monospace;
}
* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; }
body {
  background: var(--bg);
  color: var(--ink);
  font-family: var(--font-sans);
  font-size: 17px;
  line-height: 1.6;
  -webkit-font-smoothing: antialiased;
}
.sheet {
  max-width: 1080px;
  margin: 0 auto;
  padding: 28px 22px 80px;
}
.masthead {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  gap: 16px;
  border-bottom: 1px solid var(--line-strong);
  padding-bottom: 14px;
  margin-bottom: 28px;
}
.wordmark {
  font-family: var(--font-display);
  font-weight: 700;
  letter-spacing: -0.02em;
  font-size: 13px;
  line-height: 1.2;
}
.wordmark b { display: block; font-size: 22px; letter-spacing: -0.02em; }
.wordmark span {
  color: var(--muted);
  font-family: var(--font-mono);
  font-weight: 400;
  font-size: 11px;
  letter-spacing: 0.16em;
  text-transform: uppercase;
}
.mast-meta {
  font-family: var(--font-mono);
  font-size: 12px;
  letter-spacing: 0.04em;
  color: var(--muted);
  text-align: right;
  line-height: 1.45;
}
.hero {
  display: grid;
  grid-template-columns: minmax(240px, 340px) 1fr;
  align-items: stretch;
  margin-bottom: 36px;
  border: 1px solid var(--line);
  background: var(--paper);
}
.score-block {
  padding: 22px 28px 24px;
  border-right: 1px solid var(--line);
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  min-height: 220px;
}
.score-block .label {
  font-family: var(--font-mono);
  font-size: 12px;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: var(--muted);
}
.score {
  font-family: var(--font-display);
  font-weight: 700;
  font-size: clamp(3.4rem, 7vw, 5.2rem);
  letter-spacing: -0.03em;
  line-height: 1;
  margin: 12px 0;
}
.denom {
  font-family: var(--font-mono);
  font-size: 12px;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: var(--muted);
}
.status-block {
  padding: 22px 24px 20px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 18px;
}
.status-block.excellent { box-shadow: inset 6px 0 0 var(--excellent); }
.status-block.good { box-shadow: inset 6px 0 0 var(--good); }
.status-block.fair { box-shadow: inset 6px 0 0 var(--fair); }
.status-block.poor { box-shadow: inset 6px 0 0 var(--poor); }
.stamp {
  font-family: var(--font-display);
  font-weight: 700;
  font-size: clamp(1.6rem, 3.6vw, 2.5rem);
  letter-spacing: -0.02em;
  line-height: 1.15;
  text-transform: uppercase;
}
.stamp-excellent { color: var(--excellent); }
.stamp-good { color: var(--good); }
.stamp-fair { color: var(--fair); }
.stamp-poor { color: var(--poor); }
.hero-kicker {
  color: var(--muted);
  font-size: 16px;
  line-height: 1.5;
  max-width: 48ch;
}
.chips { display: flex; flex-wrap: wrap; gap: 6px; }
.chip {
  font-family: var(--font-mono);
  font-size: 12px;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  border: 1px solid var(--line-strong);
  padding: 5px 8px;
  color: var(--ink);
}
h2 {
  font-family: var(--font-mono);
  font-weight: 500;
  font-size: 13px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  margin: 0 0 14px;
  color: var(--muted);
}
.scorecard { margin-bottom: 36px; }
.cat-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 1px;
  background: var(--line);
  border: 1px solid var(--line);
}
.cat {
  background: var(--paper);
  padding: 14px 16px 12px;
}
.cat header { display: flex; justify-content: space-between; gap: 8px; align-items: baseline; }
.cat-name { font-weight: 600; font-size: 15px; }
.cat-score { display: flex; align-items: center; gap: 12px; margin-top: 10px; }
.cat-score b {
  font-family: var(--font-display);
  font-size: 28px;
  font-weight: 700;
  letter-spacing: -0.03em;
  line-height: 1.05;
  min-width: 1.4ch;
}
.ticks { display: flex; gap: 3px; flex: 1; }
.ticks i { display: block; height: 8px; flex: 1; background: var(--line-strong); }
.ticks i.on { background: var(--ink); }
.cat.poor .ticks i.on { background: var(--poor); }
.cat.fair .ticks i.on { background: var(--fair); }
.cat.good .ticks i.on { background: var(--good); }
.cat.excellent .ticks i.on { background: var(--excellent); }
.notes { margin: 8px 0 0; color: var(--muted); font-size: 14px; line-height: 1.45; }
.pill {
  font-family: var(--font-mono);
  font-size: 11px;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  padding: 3px 7px;
  border: 1px solid currentColor;
  white-space: nowrap;
}
.pill.excellent { color: var(--excellent); }
.pill.good { color: var(--good); }
.pill.fair { color: var(--fair); }
.pill.poor { color: var(--poor); }
.pill.na { color: var(--na); }
.article {
  border-top: 1px solid var(--line-strong);
  padding-top: 28px;
}
.article h2 {
  font-size: 13px;
  margin: 32px 0 12px;
  color: var(--ink);
  letter-spacing: 0.12em;
}
.article h3 {
  font-family: var(--font-sans);
  font-size: 20px;
  font-weight: 600;
  margin: 28px 0 10px;
  letter-spacing: -0.01em;
  line-height: 1.3;
}
.article h4 { font-size: 16px; margin: 20px 0 8px; line-height: 1.35; }
.article p { margin: 0 0 12px; max-width: 68ch; }
.article ul, .article ol { margin: 0 0 16px; padding-left: 1.2em; max-width: 68ch; }
.article li { margin: 0 0 8px; }
code {
  font-family: var(--font-mono);
  font-size: 0.9em;
  background: #0a1016;
  border: 1px solid var(--line);
  padding: 0.05em 0.35em;
}
pre {
  background: #070b10;
  border: 1px solid var(--line-strong);
  padding: 16px 18px;
  overflow-x: auto;
  margin: 0 0 20px;
}
pre code { background: none; border: 0; padding: 0; font-size: 13.5px; line-height: 1.55; }
.table-wrap { overflow-x: auto; margin: 0 0 20px; border: 1px solid var(--line); }
table { width: 100%; border-collapse: collapse; font-size: 14px; line-height: 1.45; }
th, td {
  text-align: left;
  padding: 8px 10px;
  border-bottom: 1px solid var(--line);
  vertical-align: top;
}
th {
  font-family: var(--font-mono);
  font-size: 11px;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--muted);
  background: var(--paper);
}
.foot {
  margin-top: 48px;
  padding-top: 14px;
  border-top: 1px solid var(--line);
  font-family: var(--font-mono);
  font-size: 12px;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--faint);
  display: flex;
  justify-content: space-between;
  gap: 12px;
}
@media (max-width: 760px) {
  .hero, .cat-grid { grid-template-columns: 1fr; }
  .score-block { border-right: 0; border-bottom: 1px solid var(--line); min-height: 0; }
  .masthead { flex-direction: column; align-items: flex-start; }
  .mast-meta { text-align: left; }
}
@media print {
  body { background: #fff; color: #111; }
  .sheet { padding: 0; }
  .hero, .cat, pre, code { background: #fff; }
  .cat-grid, .hero { border-color: #111; background: #111; }
  a { color: inherit; }
}
"""


def render_html(md: str) -> str:
    meta = parse_meta(md)
    tables = parse_tables(md)
    rank = meta.get("Rank", "")
    rclass = rank_class(rank)
    score = extract_score(meta.get("Overall Score", ""))
    name = project_name(meta.get("Project", ""))
    kicker = ""
    m = re.search(r"(?im)^[-*]\s*(?:verdict|veredicto):\s*(.+)$", md)
    if m:
        kicker = f'<p class="hero-kicker">{inline(m.group(1))}</p>'

    chips = []
    for key in ("Audit mode", "Date", "Evidence coverage"):
        val = meta.get(key)
        if val:
            label = val if key != "Evidence coverage" else f"coverage {val}"
            chips.append(f'<span class="chip">{esc(label)}</span>')

    title = f"{name} — {rank or 'architecture report'}"
    path = meta.get("Project", "")
    scorecard = tables.get("scorecard")
    if scorecard is None:
        for key, rows in tables.items():
            if "scorecard" in key:
                scorecard = rows
                break

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{esc(title)}</title>
  <style>{CSS}</style>
</head>
<body>
  <main class="sheet">
    <header class="masthead">
      <div class="wordmark"><b>Arquitectura</b><span>analyzer</span></div>
      <div class="mast-meta">{esc(path)}<br>{esc(meta.get("Date", ""))}</div>
    </header>
    <section class="hero">
      <div class="score-block">
        <div class="label">Overall score</div>
        <div class="score">{esc(score)}</div>
        <div class="denom">/ 10</div>
      </div>
      <div class="status-block {rclass}">
        <div class="stamp stamp-{rclass}">{esc(rank_token(rank) or "UNSET")}</div>
        {kicker}
        <div class="chips">{"".join(chips)}</div>
      </div>
    </section>
    {render_scorecard(scorecard)}
    <div class="article">
      {md_body_html(md)}
    </div>
    <footer class="foot">
      <span>arquitectura-software-analyzer</span>
      <span>markdown + html · evidence only</span>
    </footer>
  </main>
</body>
</html>
"""


def main(argv: list[str]) -> int:
    if len(argv) < 2 or argv[1] in {"-h", "--help"}:
        print("usage: render-report.py INPUT.md [OUTPUT.html]", file=sys.stderr)
        return 2
    src = Path(argv[1])
    if not src.is_file():
        print(f"error: markdown not found: {src}", file=sys.stderr)
        return 1
    dest = Path(argv[2]) if len(argv) > 2 else src.with_suffix(".html")
    try:
        dest.write_text(render_html(src.read_text(encoding="utf-8")), encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(str(dest))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
