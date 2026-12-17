"""Multi-country localized SEO, hreflang, redirect, and regional price verifier over geo-targeted proxies."""

from .parser import PageSnapshot, extract_page_snapshot
from .prober import (
    GeoProbeResult,
    build_geo_proxy_url,
    check_countries,
    check_country,
    summarize_differences,
)

__version__ = "1.0.0"

__all__ = [
    "GeoProbeResult",
    "PageSnapshot",
    "build_geo_proxy_url",
    "check_countries",
    "check_country",
    "extract_page_snapshot",
    "summarize_differences",
    "__version__",
]
