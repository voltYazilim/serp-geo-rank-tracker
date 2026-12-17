# Geo-Targeted SERP Keyword Rank Tracker & Localized Page Checker (Python)

[![CI](https://github.com/voltYazilim/serp-geo-rank-tracker/actions/workflows/ci.yml/badge.svg)](https://github.com/voltYazilim/serp-geo-rank-tracker/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

[Türkçe Dokümantasyon (README.tr.md)](./README.tr.md) · [Русская документация (README.ru.md)](./README.ru.md)

Lightweight Python SEO toolkit with **two modes**:
1. **`rank_check.py` (Zero Dependencies — Python stdlib only):** Check **country-specific Bing & DuckDuckGo keyword rankings** (`US`, `RU`, `TR`, `DE`, `GB`, `FR`, `BR`, `NL`, `JP`, `KR`, etc.) directly or through country-targeted residential proxies, decoding Bing Base64 tracking links and reporting top competing domains transparently.
2. **`geo_check.py`:** Verify **localized page rendering, regional pricing, and hreflang redirects** across 195+ countries and cities via residential proxies.

## 1. Country-Specific Keyword Rank Tracker (`rank_check.py`, Zero Dependencies)

Runs out of the box with Python 3.10+ (no `pip install` needed):

```bash
# Direct multi-country Bing rank check (US, RU, TR, DE)
python rank_check.py --domain hasproxy.com --countries us,ru,tr,de --keywords "hasproxy,no kyc residential proxy,socks5 udp residential proxy"

# DuckDuckGo regional rank check with JSON export
python rank_check.py --domain hasproxy.com --engine ddg --countries us,de,fr --keywords "hasproxy,residential proxy 1 gb" --json

# Route every country query through a real residential IP in that country (HasProxy)
cp .env.example .env
# export PROXY_HOST=p1.hasproxy.com PROXY_HTTP_PORT=9000 PROXY_USER=... PROXY_PASS=...
python rank_check.py --domain hasproxy.com --countries us,ru,tr,de --keywords "hasproxy,socks5 udp proxy" --use-proxy
```

## 2. Multi-Country Localized Page & Price Verifier (`geo_check.py`)

```bash
pip install -r requirements.txt
cp .env.example .env

python geo_check.py --url https://example.com --countries us,gb,de,tr,jp
python geo_check.py --url https://example.com --countries de --city berlin --json
```

## Tests

```bash
python -m unittest discover -s tests -v
```

## Use Cases & Free Tools

- [Country, State, City & ASN Proxy Targeting Guide](https://hasproxy.com/en/blog/geo-targeting-country-city-asn-proxies)
- [SERP & SEO Rank Tracking with Residential Proxies](https://hasproxy.com/en/use-cases/serp-seo-tracking)
- [E-Commerce Price Monitoring Guide](https://hasproxy.com/en/use-cases/e-commerce-price-monitoring)
- [SOCKS5 UDP Checker CLI](https://github.com/voltYazilim/socks5-udp-checker) · [Proxy Bandwidth Calculator](https://hasproxy.com/en/tools/bandwidth-calculator) · [IP Lookup](https://hasproxy.com/en/tools/ip-lookup) · [Free Proxy Checker](https://hasproxy.com/en/tools/proxy-checker)

Powered by **[HasProxy](https://hasproxy.com)** — Country, State, City & ASN targeted Residential Proxies from **$1/GB** (never-expiring GB, SOCKS5 UDP, no KYC, **+5% crypto bonus**).
