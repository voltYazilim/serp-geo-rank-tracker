# serp-geo-rank-tracker

[![CI](https://github.com/voltYazilim/serp-geo-rank-tracker/actions/workflows/ci.yml/badge.svg)](https://github.com/voltYazilim/serp-geo-rank-tracker/actions/workflows/ci.yml)
[![PyPI version](https://img.shields.io/pypi/v/serp-geo-rank-tracker.svg)](https://pypi.org/project/serp-geo-rank-tracker/)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](https://github.com/voltYazilim/serp-geo-rank-tracker/blob/main/LICENSE)

**Zero-dependency Python library & CLI for SEO engineers, QA teams, and e-commerce analysts to verify localized page rendering, regional pricing, `hreflang` tags, canonical URLs, and geo redirects across multiple countries using residential proxies.**

Checking how a store, landing page, or SERP renders in `US`, `GB`, `DE`, `TR`, `RU`, or `JP` from your local IP almost always returns skewed redirects or cached currencies. `serp-geo-rank-tracker` verifies the real proxy exit IP first, then concurrently probes each country and highlights regional differences.

---

## Install

```bash
pip install serp-geo-rank-tracker

# Optional: add SOCKS5 proxy support
pip install "serp-geo-rank-tracker[socks]"
```

---

## Quick Start (CLI)

Configure any geo-targeted HTTP(S) proxy gateway via `--proxy-template` or environment variables (`PROXY_USER`, `PROXY_PASS`, optional `PROXY_HOST`, `PROXY_PORT`):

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

### Example Output

```text
[US] HTTP 200 | ip=73.162.41.18 | 412ms | hreflang=12 | prices=$1.00, $3.00 | Example Pricing
[DE] HTTP 200 | ip=91.45.102.14 | 388ms | hreflang=12 | prices=€0.92, €2.76 | Beispiel Preise
[TR] HTTP 200 | ip=88.241.19.63 | 351ms | hreflang=12 | prices=$1.00, $3.00 | Örnek Fiyatlar

Summary: 3/3 ok | geo_varies=True | statuses=[200]
```

---

## Python API

```python
from serp_geo_rank_tracker import check_countries, summarize_differences

results = check_countries(
    "https://example.com/pricing",
    ["us", "gb", "de", "tr"],
    preset="hasproxy-residential",  # or pass proxy_template="http://..."
    user="YOUR_USER",
    password="YOUR_PASS",
    concurrency=4,
)

for r in results:
    print(r.country, r.exit_ip, r.status, r.prices, r.canonical)

print(summarize_differences(results))
```

---

## What It Extracts Per Country

- **Verified Exit IP & Country** — confirms proxy routing before trusting page output
- **HTTP Status & Final URL** — catches silent geo-redirects and regional `403`/`302` rules
- **SEO Metadata** — `<title>`, first `<h1>`, `<html lang>`, `meta[name=description]`, `<link rel="canonical">`
- **`hreflang` Map** — counts and maps all `<link rel="alternate" hreflang="...">` targets
- **Visible Prices & Currencies** — detects `$`, `€`, `£`, `₺`, `₽`, `¥`, `₹`, `USD`, `EUR`, `GBP`, `TRY`, `RUB` (ignoring `<script>`/`<style>` blocks)
- **Cross-Country Diff (`--diff`)** — flags `geo_varies=True` when redirects, titles, or currencies diverge across locations

---

## Related Proxy Tools & Guides

- [SERP & SEO Rank Tracking with Residential Proxies](https://hasproxy.com/en/use-cases/serp-seo-tracking)
- [E-Commerce Price Monitoring Guide](https://hasproxy.com/en/use-cases/e-commerce-price-monitoring)
- [Country, State, City & ASN Geo-Targeting Guide](https://hasproxy.com/en/blog/geo-targeting-country-city-asn-proxies)
- Free browser utilities: [IP Lookup](https://hasproxy.com/en/tools/ip-lookup) · [Free Proxy Checker](https://hasproxy.com/en/tools/proxy-checker) · [Bandwidth Calculator](https://hasproxy.com/en/tools/bandwidth-calculator)
- Need pay-as-you-go country/city residential proxies (`$1/GB`, never-expiring GB, no KYC)? See [HasProxy Residential](https://hasproxy.com/en/products/residential) & [Pricing](https://hasproxy.com/en/pricing).
- Companion PyPI tools: [`proxy-string-kit`](https://pypi.org/project/proxy-string-kit/) · [`socks5-udp-checker`](https://pypi.org/project/socks5-udp-checker/)

---

## Development

```bash
python -m unittest discover -s tests -v
```

Maintained by [Volt Yazilim](https://github.com/voltYazilim) / [HasProxy](https://hasproxy.com/en/use-cases/serp-seo-tracking).
