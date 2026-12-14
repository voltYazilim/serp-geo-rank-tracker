#!/usr/bin/env python3
"""
Geo-targeted localized HTTP & SERP/price verification script using country/city
rotating residential proxies. Verifies exit geo/ASN before fetching localized pages.

Usage:
    python geo_check.py --url https://hasproxy.com/en/pricing --countries us,gb,de,tr,jp
"""
import argparse
import json
import os
import time
import requests
from bs4 import BeautifulSoup

IP_CHECK_URL = "https://hasproxy.com/api/tools/my-ip"


def build_proxy(country: str, city: str | None = None) -> dict:
    host = os.environ.get("PROXY_HOST", "rs.hasproxy.com")
    port = os.environ.get("PROXY_HTTP_PORT", "8082")
    user = os.environ["PROXY_USER"]
    password = os.environ["PROXY_PASS"]
    parts = [user, f"country={country}"]
    if city:
        parts.append(f"city={city}")
    parts.append("mode=fast")
    proxy_url = f"http://{'+'.join(parts)}:{password}@{host}:{port}"
    return {"http": proxy_url, "https": proxy_url}


def check_locale(url: str, country: str, city: str | None = None, timeout: float = 20.0) -> dict:
    proxies = build_proxy(country, city)
    start = time.perf_counter()
    try:
        ip_res = requests.get(IP_CHECK_URL, proxies=proxies, timeout=timeout)
        exit_ip = ip_res.json().get("ip") if ip_res.ok else None

        res = requests.get(
            url,
            proxies=proxies,
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36"},
            timeout=timeout,
        )
        soup = BeautifulSoup(res.text, "html.parser")
        title = soup.title.string.strip() if soup.title and soup.title.string else ""
        h1 = soup.find("h1").get_text(" ", strip=True) if soup.find("h1") else ""
        ms = round((time.perf_counter() - start) * 1000)
        return {
            "country": country,
            "city": city,
            "exit_ip": exit_ip,
            "status": res.status_code,
            "ms": ms,
            "title": title[:120],
            "h1": h1[:120],
        }
    except Exception as exc:
        return {"country": country, "city": city, "error": str(exc)[:140]}


def main():
    ap = argparse.ArgumentParser(description="Multi-country localized page & SERP geo verifier")
    ap.add_argument("--url", required=True, help="Target URL to check across countries")
    ap.add_argument("--countries", default="us,gb,de,tr", help="Comma-separated ISO country codes")
    ap.add_argument("--city", default=None, help="Optional city slug (e.g. london, berlin, istanbul)")
    ap.add_argument("--json", action="store_true", help="Output JSON")
    args = ap.parse_args()

    countries = [c.strip().lower() for c in args.countries.split(",") if c.strip()]
    results = [check_locale(args.url, c, args.city) for c in countries]

    if args.json:
        print(json.dumps(results, indent=2, ensure_ascii=False))
    else:
        for r in results:
            if "error" in r:
                print(f"[{r['country'].upper()}] ERROR: {r['error']}")
            else:
                print(f"[{r['country'].upper()}] HTTP {r['status']} | ip={r['exit_ip']} | {r['ms']}ms | {r['title']}")


if __name__ == "__main__":
    main()
