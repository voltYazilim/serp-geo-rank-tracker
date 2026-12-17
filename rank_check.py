#!/usr/bin/env python3
"""
Zero-dependency country-specific SERP keyword rank tracker for Bing & DuckDuckGo.

Supports direct queries or country-targeted residential proxies (HasProxy
Residential p1.hasproxy.com or Premium Residential rs.hasproxy.com).
Never attempts to bypass CAPTCHAs; reports challenge pages transparently.

Usage:
    python rank_check.py --domain hasproxy.com --keywords "hasproxy,no kyc residential proxy" --countries us,ru,tr
    python rank_check.py --domain hasproxy.com --keywords "socks5 udp proxy" --countries us,de --engine ddg --use-proxy
"""
from __future__ import annotations

import argparse
import base64
import dataclasses
import gzip
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# Country code -> (Bing mkt/setlang, DuckDuckGo kl region)
COUNTRY_LOCALES: Dict[str, Tuple[str, str]] = {
    "us": ("en-US", "us-en"),
    "gb": ("en-GB", "uk-en"),
    "ca": ("en-CA", "ca-en"),
    "au": ("en-AU", "au-en"),
    "de": ("de-DE", "de-de"),
    "fr": ("fr-FR", "fr-fr"),
    "nl": ("nl-NL", "nl-nl"),
    "es": ("es-ES", "es-es"),
    "br": ("pt-BR", "br-pt"),
    "pt": ("pt-PT", "pt-pt"),
    "ru": ("ru-RU", "ru-ru"),
    "tr": ("tr-TR", "tr-tr"),
    "jp": ("ja-JP", "jp-jp"),
    "kr": ("ko-KR", "kr-kr"),
    "in": ("en-IN", "in-en"),
    "ae": ("ar-AE", "xa-ar"),
}

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/132.0.0.0 Safari/537.36"
)


@dataclasses.dataclass
class OrganicResult:
    rank: int
    title: str
    url: str
    domain: str


@dataclasses.dataclass
class RankCheckRow:
    keyword: str
    country: str
    engine: str
    domain: str
    status: str  # found | not_found | blocked_or_captcha | error
    rank: Optional[int] = None
    matched_url: Optional[str] = None
    matched_title: Optional[str] = None
    checked_results: int = 0
    top_competitors: List[str] = dataclasses.field(default_factory=list)
    latency_ms: int = 0
    error: Optional[str] = None

    def to_dict(self) -> dict:
        return dataclasses.asdict(self)


def normalize_domain(url_or_host: str) -> str:
    raw = url_or_host.strip().lower()
    if "://" in raw:
        host = urllib.parse.urlparse(raw).hostname or ""
    else:
        host = raw.split("/")[0].split(":")[0]
    return host[4:] if host.startswith("www.") else host


def domain_matches(result_url: str, target_domain: str) -> bool:
    target = normalize_domain(target_domain)
    host = normalize_domain(result_url)
    return bool(host and target) and (host == target or host.endswith(f".{target}"))


def decode_bing_redirect(href: str) -> str:
    """Decode Bing tracking links (/ck/a?...&u=a1<base64url>) to the real target URL."""
    if not href:
        return ""
    parsed = urllib.parse.urlparse(href)
    if "bing.com" in (parsed.hostname or "") and parsed.path.startswith("/ck/"):
        qs = urllib.parse.parse_qs(parsed.query)
        u_vals = qs.get("u") or []
        if u_vals and u_vals[0].startswith("a1"):
            b64 = u_vals[0][2:]
            pad = "=" * ((4 - len(b64) % 4) % 4)
            try:
                decoded = base64.urlsafe_b64decode(b64 + pad).decode("utf-8", errors="replace")
                if decoded.startswith(("http://", "https://")):
                    return decoded
            except Exception:
                pass
    return href


def decode_ddg_redirect(href: str) -> str:
    """Decode DuckDuckGo HTML redirect links (//duckduckgo.com/l/?uddg=...)."""
    if not href:
        return ""
    if href.startswith("//"):
        href = "https:" + href
    parsed = urllib.parse.urlparse(href)
    if "duckduckgo.com" in (parsed.hostname or "") and parsed.path.startswith("/l/"):
        qs = urllib.parse.parse_qs(parsed.query)
        uddg = qs.get("uddg") or []
        if uddg:
            return urllib.parse.unquote(uddg[0])
    return href


def build_proxy_dict(country: str, city: Optional[str] = None) -> Optional[Dict[str, str]]:
    user = os.environ.get("PROXY_USER", "").strip()
    password = os.environ.get("PROXY_PASS", "").strip()
    if not user or not password:
        return None
    host = os.environ.get("PROXY_HOST", "p1.hasproxy.com").strip()
    port = os.environ.get("PROXY_HTTP_PORT", "9000" if "p1." in host else "8082").strip()
    cc = country.lower()

    if "p1." in host:
        tokens = [f"{user}-type-residential-country-{cc}"]
        if city:
            tokens.append(f"-city-{city.lower()}")
        username = "".join(tokens)
    else:
        parts = [user, f"country={cc}"]
        if city:
            parts.append(f"city={city.lower()}")
        parts.append("mode=fast")
        username = "+".join(parts)

    url = f"http://{username}:{password}@{host}:{port}"
    return {"http": url, "https": url}


def is_captcha_or_block(html: str, status_code: int) -> bool:
    if status_code in (403, 429, 503):
        return True
    low = html.lower()
    markers = (
        "one last step",
        "please solve the challenge",
        "cf-turnstile",
        "hcaptcha",
        "g-recaptcha",
        "anomaly.js",
        "bots use duckduckgo too",
        "unusual traffic from your computer",
    )
    return any(m in low for m in markers)


class _BingAlgoParser(HTMLParser):
    """Extract organic <li class='b_algo'><h2><a href='...'>title</a></h2></li> links."""

    def __init__(self) -> None:
        super().__init__()
        self.li_depth = 0
        self.in_algo = False
        self.in_h2 = False
        self.in_a = False
        self.cur_href = ""
        self.cur_text: List[str] = []
        self.links: List[Tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]) -> None:
        attr_map = dict(attrs)
        if tag == "li":
            classes = (attr_map.get("class") or "").split()
            if self.in_algo:
                self.li_depth += 1
            elif "b_algo" in classes:
                self.in_algo = True
                self.li_depth = 1
        elif self.in_algo and tag == "h2":
            self.in_h2 = True
        elif self.in_algo and self.in_h2 and tag == "a":
            href = (attr_map.get("href") or "").strip()
            if href:
                self.in_a = True
                self.cur_href = href
                self.cur_text = []

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self.in_a:
            title = " ".join("".join(self.cur_text).split())
            self.links.append((self.cur_href, title))
            self.in_a = False
            self.cur_href = ""
            self.cur_text = []
        elif tag == "h2" and self.in_h2:
            self.in_h2 = False
        elif tag == "li" and self.in_algo:
            self.li_depth -= 1
            if self.li_depth <= 0:
                self.in_algo = False
                self.in_h2 = False
                self.in_a = False

    def handle_data(self, data: str) -> None:
        if self.in_a:
            self.cur_text.append(data)


class _DdgResultParser(HTMLParser):
    """Extract organic <a class='result__a' href='...'>title</a> links."""

    def __init__(self) -> None:
        super().__init__()
        self.in_a = False
        self.cur_href = ""
        self.cur_text: List[str] = []
        self.links: List[Tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]) -> None:
        if tag == "a":
            attr_map = dict(attrs)
            classes = (attr_map.get("class") or "").split()
            if "result__a" in classes:
                href = (attr_map.get("href") or "").strip()
                if href:
                    self.in_a = True
                    self.cur_href = href
                    self.cur_text = []

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self.in_a:
            title = " ".join("".join(self.cur_text).split())
            self.links.append((self.cur_href, title))
            self.in_a = False
            self.cur_href = ""
            self.cur_text = []

    def handle_data(self, data: str) -> None:
        if self.in_a:
            self.cur_text.append(data)


def parse_bing_results(html: str, start_rank: int = 1) -> List[OrganicResult]:
    parser = _BingAlgoParser()
    parser.feed(html)
    results: List[OrganicResult] = []
    seen: set[str] = set()
    rank = start_rank

    for raw_href, title in parser.links:
        url = decode_bing_redirect(raw_href)
        if not url.startswith(("http://", "https://")) or url in seen:
            continue
        seen.add(url)
        results.append(OrganicResult(rank=rank, title=title, url=url, domain=normalize_domain(url)))
        rank += 1
    return results


def parse_ddg_results(html: str) -> List[OrganicResult]:
    parser = _DdgResultParser()
    parser.feed(html)
    results: List[OrganicResult] = []
    seen: set[str] = set()
    rank = 1

    for raw_href, title in parser.links:
        url = decode_ddg_redirect(raw_href)
        if not url.startswith(("http://", "https://")) or url in seen:
            continue
        seen.add(url)
        results.append(OrganicResult(rank=rank, title=title, url=url, domain=normalize_domain(url)))
        rank += 1
    return results


def _http_fetch(
    url: str,
    *,
    headers: Dict[str, str],
    data: Optional[bytes] = None,
    proxies: Optional[Dict[str, str]] = None,
    timeout: float = 15.0,
) -> Tuple[int, str]:
    handlers: list = []
    if proxies:
        handlers.append(urllib.request.ProxyHandler(proxies))
    opener = urllib.request.build_opener(*handlers)
    req = urllib.request.Request(url, data=data, headers={"Accept-Encoding": "gzip", **headers})
    try:
        with opener.open(req, timeout=timeout) as resp:
            raw = resp.read()
            if resp.headers.get("Content-Encoding", "").lower() == "gzip":
                raw = gzip.decompress(raw)
            return resp.status, raw.decode("utf-8", errors="replace")
    except urllib.error.HTTPError as err:
        raw = err.read()
        try:
            if err.headers and err.headers.get("Content-Encoding", "").lower() == "gzip":
                raw = gzip.decompress(raw)
        except Exception:
            pass
        return err.code, raw.decode("utf-8", errors="replace")


def check_keyword_rank(
    keyword: str,
    domain: str,
    country: str = "us",
    *,
    engine: str = "bing",
    max_results: int = 20,
    use_proxy: bool = False,
    city: Optional[str] = None,
    timeout: float = 15.0,
) -> RankCheckRow:
    cc = country.lower()
    mkt, ddg_kl = COUNTRY_LOCALES.get(cc, ("en-US", "wt-wt"))
    proxies = build_proxy_dict(cc, city) if use_proxy else None
    headers = {
        "User-Agent": USER_AGENT,
        "Accept-Language": f"{mkt},{mkt.split('-')[0]};q=0.9,en;q=0.7",
    }

    t0 = time.perf_counter()
    organic: List[OrganicResult] = []

    try:
        if engine == "bing":
            pages = max(1, (max_results + 9) // 10)
            for page_idx in range(pages):
                qs = urllib.parse.urlencode(
                    {
                        "q": keyword,
                        "cc": cc.upper(),
                        "setlang": mkt,
                        "mkt": mkt,
                        "first": str(page_idx * 10 + 1),
                    }
                )
                status_code, body = _http_fetch(
                    f"https://www.bing.com/search?{qs}",
                    headers=headers,
                    proxies=proxies,
                    timeout=timeout,
                )
                if is_captcha_or_block(body, status_code):
                    return RankCheckRow(
                        keyword=keyword,
                        country=cc,
                        engine=engine,
                        domain=domain,
                        status="blocked_or_captcha",
                        latency_ms=int((time.perf_counter() - t0) * 1000),
                        error=f"HTTP {status_code} challenge/block detected",
                    )
                batch = parse_bing_results(body, start_rank=len(organic) + 1)
                if not batch:
                    break
                organic.extend(batch)
                if len(organic) >= max_results:
                    break
        elif engine == "ddg":
            form = urllib.parse.urlencode({"q": keyword, "kl": ddg_kl}).encode("utf-8")
            status_code, body = _http_fetch(
                "https://html.duckduckgo.com/html/",
                headers={**headers, "Referer": "https://html.duckduckgo.com/", "Content-Type": "application/x-www-form-urlencoded"},
                data=form,
                proxies=proxies,
                timeout=timeout,
            )
            if is_captcha_or_block(body, status_code):
                return RankCheckRow(
                    keyword=keyword,
                    country=cc,
                    engine=engine,
                    domain=domain,
                    status="blocked_or_captcha",
                    latency_ms=int((time.perf_counter() - t0) * 1000),
                    error=f"HTTP {status_code} challenge/block detected",
                )
            organic = parse_ddg_results(body)[:max_results]
        else:
            raise ValueError(f"Unsupported engine: {engine}")

        elapsed_ms = int((time.perf_counter() - t0) * 1000)
        organic = organic[:max_results]
        top_domains = [r.domain for r in organic[:3]]

        for item in organic:
            if domain_matches(item.url, domain):
                return RankCheckRow(
                    keyword=keyword,
                    country=cc,
                    engine=engine,
                    domain=domain,
                    status="found",
                    rank=item.rank,
                    matched_url=item.url,
                    matched_title=item.title[:100],
                    checked_results=len(organic),
                    top_competitors=top_domains,
                    latency_ms=elapsed_ms,
                )

        return RankCheckRow(
            keyword=keyword,
            country=cc,
            engine=engine,
            domain=domain,
            status="not_found",
            checked_results=len(organic),
            top_competitors=top_domains,
            latency_ms=elapsed_ms,
        )
    except Exception as exc:
        return RankCheckRow(
            keyword=keyword,
            country=cc,
            engine=engine,
            domain=domain,
            status="error",
            latency_ms=int((time.perf_counter() - t0) * 1000),
            error=str(exc)[:160],
        )


def _print_table(rows: List[RankCheckRow]) -> None:
    headers = ["COUNTRY", "ENGINE", "RANK", "CHECKED", "KEYWORD", "MATCHED URL / TOP 3"]
    table_rows = []
    for r in rows:
        if r.status == "found":
            rank_col = f"#{r.rank}"
            detail = r.matched_url or "-"
        elif r.status == "not_found":
            rank_col = f">{r.checked_results}" if r.checked_results else "-"
            detail = "top3: " + ", ".join(r.top_competitors) if r.top_competitors else "no organic results"
        else:
            rank_col = r.status.upper()
            detail = r.error or "-"
        table_rows.append([r.country.upper(), r.engine, rank_col, str(r.checked_results), r.keyword, detail])

    widths = [max(len(h), *(len(row[i]) for row in table_rows)) for i, h in enumerate(headers)] if table_rows else [len(h) for h in headers]
    fmt = "  ".join(f"{{:<{w}}}" for w in widths)
    print(fmt.format(*headers))
    print("  ".join("-" * w for w in widths))
    for row in table_rows:
        print(fmt.format(*row))


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Zero-dependency country-specific Bing & DuckDuckGo SERP rank checker")
    ap.add_argument("--domain", required=True, help="Target domain to track (e.g. hasproxy.com)")
    ap.add_argument("--keywords", default="", help="Comma-separated keywords to check")
    ap.add_argument("-f", "--file", type=Path, help="Read keywords from a text file (one per line)")
    ap.add_argument("--countries", default="us", help="Comma-separated ISO country codes (e.g. us,ru,tr,de)")
    ap.add_argument("--city", default=None, help="Optional city slug when using --use-proxy")
    ap.add_argument("--engine", choices=["bing", "ddg"], default="bing", help="Search engine (default: bing)")
    ap.add_argument("--max-results", type=int, default=20, help="Max organic results to inspect (default: 20)")
    ap.add_argument("--use-proxy", action="store_true", help="Route through country-targeted residential proxy from env")
    ap.add_argument("--delay", type=float, default=1.0, help="Polite delay between queries in seconds (default: 1.0)")
    ap.add_argument("--timeout", type=float, default=15.0, help="HTTP timeout in seconds (default: 15.0)")
    ap.add_argument("--json", action="store_true", dest="as_json", help="Output JSON")
    args = ap.parse_args(argv)

    keywords = [k.strip() for k in args.keywords.split(",") if k.strip()]
    if args.file:
        for line in args.file.read_text(encoding="utf-8").splitlines():
            s = line.strip()
            if s and not s.startswith("#"):
                keywords.append(s)
    if not keywords:
        ap.error("Provide at least one keyword via --keywords or --file")

    countries = [c.strip().lower() for c in args.countries.split(",") if c.strip()]
    rows: List[RankCheckRow] = []
    total = len(keywords) * len(countries)
    idx = 0
    for kw in keywords:
        for cc in countries:
            idx += 1
            rows.append(
                check_keyword_rank(
                    kw,
                    args.domain,
                    cc,
                    engine=args.engine,
                    max_results=args.max_results,
                    use_proxy=args.use_proxy,
                    city=args.city,
                    timeout=args.timeout,
                )
            )
            if idx < total and args.delay > 0:
                time.sleep(args.delay)

    if args.as_json:
        print(json.dumps([r.to_dict() for r in rows], indent=2, ensure_ascii=False))
    else:
        _print_table(rows)
    return 0


if __name__ == "__main__":
    sys.exit(main())
