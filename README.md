# serp-geo-rank-tracker

[![CI](https://github.com/voltYazilim/serp-geo-rank-tracker/actions/workflows/ci.yml/badge.svg)](https://github.com/voltYazilim/serp-geo-rank-tracker/actions/workflows/ci.yml)
[![PyPI version](https://img.shields.io/pypi/v/serp-geo-rank-tracker.svg)](https://pypi.org/project/serp-geo-rank-tracker/)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](https://github.com/voltYazilim/serp-geo-rank-tracker/blob/main/LICENSE)

[Türkçe Dokümantasyon (README.tr.md)](./README.tr.md) · [Русская документация (README.ru.md)](./README.ru.md)

**Zero-dependency Python library & CLI for SEO engineers, QA teams, and e-commerce analysts** with two modes:

1. **Multi-Country Localized Page, `hreflang` & Price Verifier (`serp-geo-check` / `serp_geo_rank_tracker`):** Concurrently verifies exit IP, HTTP status, redirects, `<title>`, `<h1>`, canonical URLs, `hreflang` maps, and regional currencies across 195+ countries and cities.
2. **Country-Specific Keyword Rank Tracker (`rank_check.py`):** Checks country-specific Bing & DuckDuckGo rankings (`US`, `RU`, `TR`, `DE`, `GB`, `FR`, `BR`, `JP`, etc.) directly or through country-targeted residential proxies.

---

## Install

```bash
pip install serp-geo-rank-tracker

# Optional: add SOCKS5 proxy support
pip install "serp-geo-rank-tracker[socks]"
```

---

## 1. Multi-Country Localized Page & Price Verifier (`serp-geo-check`)

```bash
# Generic provider template (works with any residential proxy provider)
serp-geo-check \
  --url https://example.com/pricing \
  --countries us,gb,de,tr,jp \
  --proxy-template "http://{user}-country-{country}:{pass}@{host}:{port}" \
  --diff

# Built-in HasProxy Residential preset (p1.hasproxy.com:9000, country/state/city targeting)
export PROXY_USER="YOUR_USER"
export PROXY_PASS="YOUR_PASS"
serp-geo-check --url https://example.com/pricing --countries us,gb,de,tr --diff --json

# City-level check + CSV export
serp-geo-check --url https://example.com --countries de --city berlin --csv
```

### Python API

```python
from serp_geo_rank_tracker import check_countries, summarize_differences

results = check_countries(
    "https://example.com/pricing",
    ["us", "gb", "de", "tr"],
    preset="hasproxy-residential",
    user="YOUR_USER",
    password="YOUR_PASS",
    concurrency=4,
)

for r in results:
    print(r.country, r.exit_ip, r.status, r.prices, r.canonical)

print(summarize_differences(results))
```

---

## 2. Country-Specific Keyword Rank Tracker (`rank_check.py`)

```bash
# Direct multi-country Bing rank check (US, RU, TR, DE)
python rank_check.py --domain example.com --countries us,ru,tr,de --keywords "keyword 1,keyword 2"

# Route every country query through a residential IP in that country
python rank_check.py --domain example.com --countries us,ru,tr,de --keywords "keyword 1,keyword 2" --use-proxy
```

---

## Related Proxy Tools & Guides

- [SERP & SEO Rank Tracking with Residential Proxies](https://hasproxy.com/en/use-cases/serp-seo-tracking)
- [E-Commerce Price Monitoring Guide](https://hasproxy.com/en/use-cases/e-commerce-price-monitoring)
- [Country, State, City & ASN Proxy Targeting Guide](https://hasproxy.com/en/blog/geo-targeting-country-city-asn-proxies)
- Free browser utilities: [IP Lookup](https://hasproxy.com/en/tools/ip-lookup) · [Free Proxy Checker](https://hasproxy.com/en/tools/proxy-checker) · [Bandwidth Calculator](https://hasproxy.com/en/tools/bandwidth-calculator)
- Companion PyPI tools: [`proxy-string-kit`](https://pypi.org/project/proxy-string-kit/) · [`socks5-udp-checker`](https://pypi.org/project/socks5-udp-checker/)
- Pay-as-you-go country/city residential proxies (`$1/GB`, never-expiring GB, SOCKS5 UDP, no KYC): [HasProxy Residential](https://hasproxy.com/en/products/residential) · [Pricing](https://hasproxy.com/en/pricing)

---

## Tests

```bash
python -m unittest discover -s tests -v
```

Maintained by [Volt Yazilim](https://github.com/voltYazilim) / [HasProxy](https://hasproxy.com/en/use-cases/serp-seo-tracking).
