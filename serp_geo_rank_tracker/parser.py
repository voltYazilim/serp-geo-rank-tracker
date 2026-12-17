"""Zero-dependency HTML SEO metadata, hreflang, and regional price extractor."""

from __future__ import annotations

from dataclasses import dataclass, field
from html.parser import HTMLParser
import re
from typing import Dict, List, Optional

_PRICE_RE = re.compile(
    r"(?:(?:US\$|CA\$|A\$|R\$|[$€£₺₽¥₹])\s?\d{1,3}(?:[.,]\d{3})*(?:[.,]\d{2})?"
    r"|\d{1,3}(?:[.,]\d{3})*(?:[.,]\d{2})?\s?(?:USD|EUR|GBP|TRY|RUB|JPY|BRL|TL))"
)
_WS_RE = re.compile(r"\s+")


@dataclass
class PageSnapshot:
    """Structured SEO and localization snapshot extracted from an HTML response."""

    title: str = ""
    h1: str = ""
    canonical: Optional[str] = None
    meta_description: str = ""
    html_lang: Optional[str] = None
    hreflangs: Dict[str, str] = field(default_factory=dict)
    prices: List[str] = field(default_factory=list)


class _SeoHTMLParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title_parts: List[str] = []
        self.h1_parts: List[str] = []
        self.text_parts: List[str] = []
        self.canonical: Optional[str] = None
        self.meta_description: str = ""
        self.html_lang: Optional[str] = None
        self.hreflangs: Dict[str, str] = {}
        self._in_title = False
        self._in_h1 = False
        self._h1_captured = False
        self._skip_depth = 0

    def handle_starttag(self, tag: str, attrs: List[tuple[str, Optional[str]]]) -> None:
        t = tag.lower()
        attr_map = {k.lower(): (v or "") for k, v in attrs}

        if t in ("script", "style", "noscript"):
            self._skip_depth += 1
            return

        if t == "html" and not self.html_lang and attr_map.get("lang"):
            self.html_lang = attr_map["lang"].strip()
        elif t == "title":
            self._in_title = True
        elif t == "h1" and not self._h1_captured:
            self._in_h1 = True
        elif t == "meta":
            name = attr_map.get("name", "").lower()
            if name == "description" and not self.meta_description:
                self.meta_description = _WS_RE.sub(" ", attr_map.get("content", "")).strip()
        elif t == "link":
            rels = set(attr_map.get("rel", "").lower().split())
            href = attr_map.get("href", "").strip()
            if "canonical" in rels and href and not self.canonical:
                self.canonical = href
            if "alternate" in rels and attr_map.get("hreflang") and href:
                hl = attr_map["hreflang"].strip().lower()
                if hl not in self.hreflangs:
                    self.hreflangs[hl] = href

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in ("script", "style", "noscript") and self._skip_depth > 0:
            self._skip_depth -= 1
        elif t == "title":
            self._in_title = False
        elif t == "h1" and self._in_h1:
            self._in_h1 = False
            self._h1_captured = True

    def handle_data(self, data: str) -> None:
        if self._skip_depth > 0:
            return
        if self._in_title:
            self.title_parts.append(data)
        if self._in_h1:
            self.h1_parts.append(data)
        if data.strip():
            self.text_parts.append(data)


def extract_page_snapshot(html: str, *, max_prices: int = 8) -> PageSnapshot:
    """Parse HTML and extract title, first H1, canonical, meta description, hreflang links, and sample prices."""
    parser = _SeoHTMLParser()
    parser.feed(html or "")
    parser.close()

    title = _WS_RE.sub(" ", "".join(parser.title_parts)).strip()
    h1 = _WS_RE.sub(" ", "".join(parser.h1_parts)).strip()
    visible_text = _WS_RE.sub(" ", " ".join(parser.text_parts))

    prices: List[str] = []
    seen = set()
    for match in _PRICE_RE.findall(visible_text):
        cleaned = _WS_RE.sub(" ", match).strip()
        if cleaned and cleaned not in seen:
            seen.add(cleaned)
            prices.append(cleaned)
            if len(prices) >= max_prices:
                break

    return PageSnapshot(
        title=title[:200],
        h1=h1[:200],
        canonical=parser.canonical,
        meta_description=parser.meta_description[:300],
        html_lang=parser.html_lang,
        hreflangs=parser.hreflangs,
        prices=prices,
    )
