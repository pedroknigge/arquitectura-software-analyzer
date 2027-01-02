#!/usr/bin/env python3
"""Static site checks: metadata, JSON-LD, FAQ, crawl files, links, OG image, version."""

from __future__ import annotations

import json
import re
import unittest
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
CANONICAL = "https://pedroknigge.github.io/arquitectura-software-analyzer/"
INSTALL = "npx skills add pedroknigge/arquitectura-software-analyzer -g -y"


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


class PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.ids: list[str] = []
        self.links: list[tuple[str, str]] = []
        self.metas: list[dict[str, str]] = []
        self.links_rel: list[dict[str, str]] = []
        self.title = ""
        self._in_title = False
        self._in_jsonld = False
        self._jsonld_chunks: list[str] = []
        self.jsonld_blocks: list[str] = []
        self.h1_count = 0
        self.headings: list[str] = []
        self.faq: list[tuple[str, str]] = []
        self._in_faq = False
        self._in_summary = False
        self._in_faq_answer = False
        self._summary = ""
        self._answer = ""
        self._capture_text = False
        self._text_buf = ""
        self.has_header = False
        self.has_nav = False
        self.has_main = False
        self.has_footer = False
        self.has_skip = False
        self.images: list[dict[str, str]] = []
        self.scripts: list[dict[str, str]] = []
        self.lang = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        ad = {k: (v or "") for k, v in attrs}
        if tag == "html":
            self.lang = ad.get("lang", "")
        if tag == "header":
            self.has_header = True
        if tag == "nav":
            self.has_nav = True
        if tag == "main":
            self.has_main = True
        if tag == "footer":
            self.has_footer = True
        if tag == "a" and "skip" in ad.get("class", "").split():
            self.has_skip = True
        if "id" in ad:
            self.ids.append(ad["id"])
            if ad["id"] == "faq":
                self._in_faq = True
        if tag in ("h1", "h2", "h3"):
            self.headings.append(tag)
            if tag == "h1":
                self.h1_count += 1
        if tag == "title":
            self._in_title = True
        if tag == "meta":
            self.metas.append(ad)
        if tag == "link":
            self.links_rel.append(ad)
        if tag == "img":
            self.images.append(ad)
        if tag == "script":
            self.scripts.append(ad)
            if ad.get("type") == "application/ld+json":
                self._in_jsonld = True
                self._jsonld_chunks = []
        if tag == "summary" and self._in_faq:
            self._in_summary = True
            self._summary = ""
        if tag == "p" and self._in_faq and self.faq and self.faq[-1][1] == "":
            self._in_faq_answer = True
            self._answer = ""
        for key in ("href", "src"):
            if key in ad:
                self.links.append((tag, ad[key]))

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self._in_title = False
        if tag == "script" and self._in_jsonld:
            self.jsonld_blocks.append("".join(self._jsonld_chunks))
            self._in_jsonld = False
        if tag == "summary" and self._in_summary:
            self._in_summary = False
            self.faq.append((_norm(self._summary), ""))
        if tag == "p" and self._in_faq_answer:
            self._in_faq_answer = False
            question, _ = self.faq[-1]
            self.faq[-1] = (question, _norm(self._answer))
        if tag == "section" and self._in_faq:
            self._in_faq = False

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self.title += data
        if self._in_jsonld:
            self._jsonld_chunks.append(data)
        if self._in_summary:
            self._summary += data
        if self._in_faq_answer:
            self._answer += data


def _meta(page: PageParser, *, name: str | None = None, prop: str | None = None) -> str:
    for meta in page.metas:
        if name and meta.get("name") == name:
            return meta.get("content", "")
        if prop and meta.get("property") == prop:
            return meta.get("content", "")
    return ""


def _png_size(path: Path) -> tuple[int, int]:
    data = path.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise AssertionError(f"{path} is not a PNG")
    width = int.from_bytes(data[16:20], "big")
    height = int.from_bytes(data[20:24], "big")
    return width, height


class SiteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
        cls.html = (SITE / "index.html").read_text(encoding="utf-8")
        cls.page = PageParser()
        cls.page.feed(cls.html)
        cls.llms = (SITE / "llms.txt").read_text(encoding="utf-8")
        cls.llms_full = (SITE / "llms-full.txt").read_text(encoding="utf-8")

    def test_required_files_exist(self) -> None:
        required = [
            SITE / "index.html",
            SITE / "assets" / "styles.css",
            SITE / "assets" / "favicon.svg",
            SITE / "assets" / "og.png",
            SITE / "assets" / "copy.js",
            SITE / "sitemap.xml",
            SITE / "robots.txt",
            SITE / "llms.txt",
            SITE / "llms-full.txt",
        ]
        for path in required:
            self.assertTrue(path.is_file(), path)

    def test_head_metadata(self) -> None:
        page = self.page
        self.assertEqual(page.lang, "en")
        self.assertIn('charset="utf-8"', self.html)
        self.assertEqual(_meta(page, name="viewport"), "width=device-width, initial-scale=1")
        self.assertEqual(
            page.title.strip(),
            "Arquitectura Software Analyzer — Score software architecture 0–10",
        )
        description = _meta(page, name="description")
        self.assertGreaterEqual(len(description), 120)
        self.assertLessEqual(len(description), 160)
        self.assertIn("index", _meta(page, name="robots"))
        self.assertIn("follow", _meta(page, name="robots"))
        canonical = [
            link.get("href")
            for link in page.links_rel
            if link.get("rel") == "canonical"
        ]
        self.assertEqual(canonical, [CANONICAL])
        icons = [link.get("href") for link in page.links_rel if link.get("rel") == "icon"]
        self.assertEqual(icons, ["assets/favicon.svg"])
        alternates = [
            link
            for link in page.links_rel
            if link.get("rel") == "alternate" and link.get("type") == "text/plain"
        ]
        self.assertTrue(alternates)
        self.assertEqual(alternates[0].get("href"), "llms.txt")
        self.assertEqual(_meta(page, prop="og:type"), "website")
        self.assertEqual(_meta(page, prop="og:url"), CANONICAL)
        self.assertEqual(
            _meta(page, prop="og:image"),
            CANONICAL + "assets/og.png",
        )
        self.assertEqual(_meta(page, prop="og:image:width"), "1200")
        self.assertEqual(_meta(page, prop="og:image:height"), "630")
        self.assertTrue(_meta(page, prop="og:image:alt"))
        self.assertEqual(_meta(page, name="twitter:card"), "summary_large_image")
        self.assertEqual(_meta(page, name="twitter:image"), CANONICAL + "assets/og.png")
        self.assertTrue(_meta(page, name="twitter:image:alt"))
        self.assertNotIn('href="/', self.html)
        self.assertNotIn('src="/', self.html)

    def test_semantics_and_no_js_content(self) -> None:
        page = self.page
        self.assertTrue(page.has_header)
        self.assertTrue(page.has_nav)
        self.assertTrue(page.has_main)
        self.assertTrue(page.has_footer)
        self.assertTrue(page.has_skip)
        self.assertEqual(page.h1_count, 1)
        self.assertEqual(page.headings[0], "h1")
        self.assertIn(INSTALL, self.html)
        self.assertIn("https://github.com/pedroknigge/arquitectura-software-analyzer", self.html)
        deferred = [
            script
            for script in page.scripts
            if script.get("src") == "assets/copy.js"
        ]
        self.assertTrue(deferred)
        self.assertIn("defer", deferred[0])
        html_css_js = (
            (SITE / "index.html").stat().st_size
            + (SITE / "assets" / "styles.css").stat().st_size
            + (SITE / "assets" / "copy.js").stat().st_size
        )
        self.assertLess(html_css_js, 300 * 1024)
        for image in page.images:
            self.assertTrue(image.get("alt"))
            self.assertTrue(image.get("width"))
            self.assertTrue(image.get("height"))

    def test_jsonld_parses_and_faq_matches(self) -> None:
        self.assertTrue(self.page.jsonld_blocks)
        graphs = []
        for block in self.page.jsonld_blocks:
            graphs.append(json.loads(block))
        types: set[str] = set()
        faq_entities = []
        software_version = None
        for graph in graphs:
            nodes = graph.get("@graph", [graph])
            for node in nodes:
                node_type = node.get("@type")
                if isinstance(node_type, list):
                    types.update(node_type)
                elif node_type:
                    types.add(node_type)
                if node_type == "FAQPage" or (
                    isinstance(node_type, list) and "FAQPage" in node_type
                ):
                    faq_entities = node.get("mainEntity", [])
                if isinstance(node_type, list) and "SoftwareApplication" in node_type:
                    software_version = node.get("softwareVersion")
                    self.assertNotIn("aggregateRating", node)
        self.assertIn("SoftwareApplication", types)
        self.assertIn("SoftwareSourceCode", types)
        self.assertIn("FAQPage", types)
        self.assertEqual(software_version, self.version)
        visible = [(q, a) for q, a in self.page.faq if q]
        self.assertGreaterEqual(len(visible), 5)
        self.assertLessEqual(len(visible), 8)
        structured = [
            (
                item["name"],
                item["acceptedAnswer"]["text"],
            )
            for item in faq_entities
        ]
        self.assertEqual(visible, structured)

    def test_sitemap_and_robots(self) -> None:
        tree = ET.parse(SITE / "sitemap.xml")
        root = tree.getroot()
        ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
        locs = [loc.text for loc in root.findall("sm:url/sm:loc", ns)]
        self.assertEqual(locs, [CANONICAL])
        for loc in locs:
            parsed = urlparse(loc or "")
            self.assertEqual(parsed.path, "/arquitectura-software-analyzer/")
            self.assertTrue((SITE / "index.html").is_file())
        robots = (SITE / "robots.txt").read_text(encoding="utf-8")
        self.assertIn(
            "Sitemap: https://pedroknigge.github.io/arquitectura-software-analyzer/sitemap.xml",
            robots,
        )
        self.assertNotRegex(robots, r"(?im)^Disallow:\s*/\s*$")
        self.assertIn("User-agent: *", robots)
        self.assertIn("Allow: /", robots)

    def test_llms_files(self) -> None:
        lines = self.llms.splitlines()
        self.assertTrue(lines[0].startswith("# "))
        rest = [line for line in lines[1:] if line.strip()]
        self.assertTrue(rest[0].startswith("> "))
        self.assertIn(self.version, self.llms)
        self.assertIn(self.version, self.llms_full)
        self.assertIn(INSTALL, self.llms)
        self.assertIn(INSTALL, self.llms_full)
        self.assertIn("llms-full.txt", self.llms)

    def test_local_links_assets_and_fragments(self) -> None:
        self.assertEqual(len(self.page.ids), len(set(self.page.ids)), "duplicate id")
        ids = set(self.page.ids)
        extras = re.findall(r"\]\((\S+?)\)", self.llms + "\n" + self.llms_full)
        hrefs = [href for _, href in self.page.links] + extras
        for href in hrefs:
            if href.startswith("#"):
                self.assertIn(href[1:], ids, href)
                continue
            if href.startswith(("https://", "http://", "mailto:")):
                continue
            parsed = urlparse(href)
            target = unquote(parsed.path)
            if parsed.fragment:
                self.assertIn(parsed.fragment, ids, href)
            if not target:
                continue
            self.assertFalse(target.startswith("/"), href)
            path = SITE / target
            self.assertTrue(path.is_file(), href)

    def test_og_image_and_version_consistency(self) -> None:
        width, height = _png_size(SITE / "assets" / "og.png")
        self.assertEqual((width, height), (1200, 630))
        self.assertLess((SITE / "assets" / "og.png").stat().st_size, 300 * 1024)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn(f"`{self.version}`", readme)
        self.assertNotIn("`0.1.0`", readme)
        for name, text in (
            ("index.html", self.html),
            ("llms.txt", self.llms),
            ("llms-full.txt", self.llms_full),
        ):
            named = set(re.findall(r"\b\d+\.\d+\.\d+\b", text))
            self.assertEqual(named, {self.version}, name)
        self.assertIn(f'"softwareVersion": "{self.version}"', self.html)
        self.assertIn(INSTALL, readme)

    def test_website_files_are_not_skill_runtime(self) -> None:
        skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        self.assertNotIn("site/", skill)
        self.assertNotIn("index.html", skill)
        layout = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("site/", layout)


if __name__ == "__main__":
    unittest.main()
