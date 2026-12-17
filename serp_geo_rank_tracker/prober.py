"""Multi-country HTTP prober with verified exit IP and localized SEO diffing."""

from __future__ import annotations

import concurrent.futures
from dataclasses import asdict, dataclass, field
import json
import os
import re
import time
from typing import Dict, Iterable, List, Optional
import urllib.error
import urllib.request

from .parser import extract_page_snapshot

DEFAULT_IP_CHECK_URL = "https://hasproxy.com/api/tools/my-ip"
DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)

_SLUG_RE = re.compile(r"[^a-z0-9]+")


@dataclass
class GeoProbeResult:
    """Result of fetching a target URL from a specific country/city exit."""

    country: str
    city: Optional[str] = None
    state: Optional[str] = None
    exit_ip: Optional[str] = None
    exit_country: Optional[str] = None
    status: int = 0
    final_url: Optional[str] = None
    ms: int = 0
    html_lang: Optional[str] = None
    title: str = ""
    h1: str = ""
    canonical: Optional[str] = None
    meta_description: str = ""
    hreflang_count: int = 0
    hreflangs: Dict[str, str] = field(default_factory=dict)
    prices: List[str] = field(default_factory=list)
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, object]:
        return asdict(self)


def _slug(value: str) -> str:
    return _SLUG_RE.sub("", value.lower().strip())


def build_geo_proxy_url(
    country: str,
    *,
    city: Optional[str] = None,
    state: Optional[str] = None,
    proxy_template: Optional[str] = None,
    preset: str = "hasproxy-residential",
    host: Optional[str] = None,
    port: Optional[int] = None,
    user: Optional[str] = None,
    password: Optional[str] = None,
    scheme: str = "http",
) -> Optional[str]:
    """Construct a geo-targeted proxy URL for a given country/state/city.

    If ``proxy_template`` (or env ``PROXY_URL_TEMPLATE``) is set, placeholders
    ``{country}``, ``{COUNTRY}``, ``{city}``, ``{state}``, ``{user}``, ``{pass}``,
    ``{host}``, ``{port}`` are substituted directly.

    Otherwise builds credentials using ``preset`` (``hasproxy-residential``,
    ``hasproxy-premium``, or ``dash``) from arguments or ``PROXY_HOST`` /
    ``PROXY_PORT`` / ``PROXY_USER`` / ``PROXY_PASS`` environment variables.
    Returns ``None`` if no proxy credentials are configured (direct request mode).
    """
    c = _slug(country)
    city_s = _slug(city) if city else ""
    state_s = _slug(state) if state else ""

    tpl = proxy_template or os.environ.get("PROXY_URL_TEMPLATE")
    env_host = host or os.environ.get("PROXY_HOST")
    env_port = port or (int(os.environ["PROXY_PORT"]) if os.environ.get("PROXY_PORT") else None)
    env_user = user or os.environ.get("PROXY_USER")
    env_pass = password or os.environ.get("PROXY_PASS")

    if tpl:
        return tpl.format(
            country=c,
            COUNTRY=c.upper(),
            city=city_s,
            state=state_s,
            user=env_user or "",
            password=env_pass or "",
            **{"pass": env_pass or ""},
            host=env_host or "",
            port=env_port or "",
        )

    if not env_user or not env_pass:
        return None

    p_key = preset.lower().strip()
    if p_key == "hasproxy-premium":
        gw_host = env_host or "rs.hasproxy.com"
        gw_port = env_port or (1082 if scheme.startswith("socks") else 8082)
        parts = [env_user, f"country={c}"]
        if state_s:
            parts.append(f"state={state_s}")
        if city_s:
            parts.append(f"city={city_s}")
        parts.append("mode=fast")
        return f"{scheme}://{'+'.join(parts)}:{env_pass}@{gw_host}:{gw_port}"

    if p_key == "hasproxy-residential":
        gw_host = env_host or "p1.hasproxy.com"
        gw_port = env_port or (11000 if scheme.startswith("socks") else 9000)
        parts = [env_user]
        if "-type-residential" not in env_user:
            parts.append("type-residential")
        parts.append(f"country-{c}")
        if state_s:
            parts.append(f"state-{state_s}")
        if city_s:
            parts.append(f"city-{city_s}")
        return f"{scheme}://{'-'.join(parts)}:{env_pass}@{gw_host}:{gw_port}"

    gw_host = env_host or "p1.hasproxy.com"
    gw_port = env_port or 9000
    parts = [env_user, f"country-{c}"]
    if state_s:
        parts.append(f"state-{state_s}")
    if city_s:
        parts.append(f"city-{city_s}")
    return f"{scheme}://{'-'.join(parts)}:{env_pass}@{gw_host}:{gw_port}"


def _http_get(
    url: str,
    *,
    proxy_url: Optional[str],
    headers: Dict[str, str],
    timeout: float,
) -> tuple[int, str, str]:
    """Fetch a URL using stdlib urllib (or requests when SOCKS proxy is requested)."""
    if proxy_url and proxy_url.lower().startswith("socks"):
        try:
            import requests  # type: ignore
        except ImportError as exc:
            raise RuntimeError(
                "SOCKS proxy URLs require optional extras: pip install 'serp-geo-rank-tracker[socks]'"
            ) from exc
        resp = requests.get(
            url,
            proxies={"http": proxy_url, "https": proxy_url},
            headers=headers,
            timeout=timeout,
            allow_redirects=True,
        )
        return resp.status_code, resp.url, resp.text

    handlers = []
    if proxy_url:
        handlers.append(urllib.request.ProxyHandler({"http": proxy_url, "https": proxy_url}))
    opener = urllib.request.build_opener(*handlers)
    req = urllib.request.Request(url, headers=headers)
    try:
        with opener.open(req, timeout=timeout) as resp:
            raw = resp.read()
            charset = resp.headers.get_content_charset() or "utf-8"
            return resp.status, resp.geturl(), raw.decode(charset, errors="replace")
    except urllib.error.HTTPError as err:
        raw = err.read() if err.fp else b""
        return err.code, err.geturl(), raw.decode("utf-8", errors="replace")


def check_country(
    url: str,
    country: str,
    *,
    city: Optional[str] = None,
    state: Optional[str] = None,
    proxy_url: Optional[str] = None,
    verify_ip: bool = True,
    ip_check_url: str = DEFAULT_IP_CHECK_URL,
    accept_language: Optional[str] = None,
    user_agent: str = DEFAULT_USER_AGENT,
    timeout: float = 20.0,
) -> GeoProbeResult:
    """Probe a single target URL via an optional geo-targeted proxy and extract SEO/localization data."""
    headers = {"User-Agent": user_agent}
    if accept_language:
        headers["Accept-Language"] = accept_language

    start = time.perf_counter()
    exit_ip: Optional[str] = None
    exit_country: Optional[str] = None

    try:
        if verify_ip and ip_check_url:
            try:
                ip_status, _, ip_body = _http_get(
                    ip_check_url,
                    proxy_url=proxy_url,
                    headers={"User-Agent": user_agent, "Accept": "application/json"},
                    timeout=min(timeout, 12.0),
                )
                if ip_status == 200:
                    payload = json.loads(ip_body)
                    exit_ip = payload.get("ip") or payload.get("query")
                    exit_country = payload.get("country") or payload.get("countryCode")
            except Exception:
                pass

        status, final_url, html = _http_get(
            url,
            proxy_url=proxy_url,
            headers=headers,
            timeout=timeout,
        )
        ms = round((time.perf_counter() - start) * 1000)
        snap = extract_page_snapshot(html)
        return GeoProbeResult(
            country=country.lower(),
            city=city,
            state=state,
            exit_ip=exit_ip,
            exit_country=exit_country,
            status=status,
            final_url=final_url,
            ms=ms,
            html_lang=snap.html_lang,
            title=snap.title,
            h1=snap.h1,
            canonical=snap.canonical,
            meta_description=snap.meta_description,
            hreflang_count=len(snap.hreflangs),
            hreflangs=snap.hreflangs,
            prices=snap.prices,
        )
    except Exception as exc:
        ms = round((time.perf_counter() - start) * 1000)
        return GeoProbeResult(
            country=country.lower(),
            city=city,
            state=state,
            exit_ip=exit_ip,
            exit_country=exit_country,
            ms=ms,
            error=str(exc)[:180],
        )


def check_countries(
    url: str,
    countries: Iterable[str],
    *,
    city: Optional[str] = None,
    state: Optional[str] = None,
    proxy_template: Optional[str] = None,
    preset: str = "hasproxy-residential",
    host: Optional[str] = None,
    port: Optional[int] = None,
    user: Optional[str] = None,
    password: Optional[str] = None,
    scheme: str = "http",
    verify_ip: bool = True,
    ip_check_url: str = DEFAULT_IP_CHECK_URL,
    timeout: float = 20.0,
    concurrency: int = 5,
) -> List[GeoProbeResult]:
    """Concurrently probe ``url`` across multiple countries, preserving input country order."""
    country_list = [c.strip().lower() for c in countries if c.strip()]
    if not country_list:
        return []

    def _run(code: str) -> GeoProbeResult:
        p_url = build_geo_proxy_url(
            code,
            city=city,
            state=state,
            proxy_template=proxy_template,
            preset=preset,
            host=host,
            port=port,
            user=user,
            password=password,
            scheme=scheme,
        )
        return check_country(
            url,
            code,
            city=city,
            state=state,
            proxy_url=p_url,
            verify_ip=verify_ip,
            ip_check_url=ip_check_url,
            timeout=timeout,
        )

    workers = max(1, min(concurrency, len(country_list)))
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(_run, country_list))


def summarize_differences(results: Iterable[GeoProbeResult]) -> Dict[str, object]:
    """Highlight localized differences (status, redirect URL, canonical, title, prices) across countries."""
    ok = [r for r in results if not r.error]
    return {
        "checked": len(list(results)) if not isinstance(results, list) else len(results),
        "succeeded": len(ok),
        "unique_statuses": sorted({r.status for r in ok}),
        "unique_final_urls": sorted({r.final_url for r in ok if r.final_url}),
        "unique_titles": sorted({r.title for r in ok if r.title}),
        "unique_canonicals": sorted({r.canonical for r in ok if r.canonical}),
        "prices_by_country": {r.country: r.prices for r in ok if r.prices},
        "geo_varies": len({(r.final_url, r.title, tuple(r.prices[:2])) for r in ok}) > 1,
    }
