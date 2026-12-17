"""Command-line interface for serp-geo-rank-tracker."""

from __future__ import annotations

import argparse
import csv
import io
import json
import sys
from typing import List, Optional

from .prober import DEFAULT_IP_CHECK_URL, check_countries, summarize_differences


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        prog="serp-geo-check",
        description="Verify localized SEO metadata, redirects, hreflang tags, and regional prices across countries.",
    )
    ap.add_argument("--url", required=True, help="Target URL to check across countries")
    ap.add_argument(
        "--countries",
        default="us,gb,de,tr",
        help="Comma-separated 2-letter ISO country codes (default: us,gb,de,tr)",
    )
    ap.add_argument("--state", default=None, help="Optional state/region slug (e.g. ny, ca)")
    ap.add_argument("--city", default=None, help="Optional city slug (e.g. london, berlin, istanbul)")
    ap.add_argument(
        "--proxy-template",
        default=None,
        help="Custom proxy URL template with {country}, {city}, {state}, {user}, {pass}, {host}, {port}",
    )
    ap.add_argument(
        "--preset",
        default="hasproxy-residential",
        choices=["hasproxy-residential", "hasproxy-premium", "dash"],
        help="Proxy provider geo-targeting preset (default: hasproxy-residential)",
    )
    ap.add_argument("--scheme", default="http", help="Proxy scheme: http, socks5, socks5h (default: http)")
    ap.add_argument("--concurrency", type=int, default=5, help="Parallel country workers (default: 5)")
    ap.add_argument("--timeout", type=float, default=20.0, help="Per-request timeout in seconds (default: 20)")
    ap.add_argument("--no-ip-check", action="store_true", help="Skip exit IP verification request")
    ap.add_argument("--ip-check-url", default=DEFAULT_IP_CHECK_URL, help="JSON IP echo endpoint")
    ap.add_argument("--json", action="store_true", help="Output JSON report")
    ap.add_argument("--csv", action="store_true", help="Output CSV report")
    ap.add_argument("--diff", action="store_true", help="Include cross-country difference summary")
    return ap


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    countries = [c.strip().lower() for c in args.countries.split(",") if c.strip()]
    results = check_countries(
        args.url,
        countries,
        city=args.city,
        state=args.state,
        proxy_template=args.proxy_template,
        preset=args.preset,
        scheme=args.scheme,
        verify_ip=not args.no_ip_check,
        ip_check_url=args.ip_check_url,
        timeout=args.timeout,
        concurrency=args.concurrency,
    )

    if args.json:
        payload: object = (
            {"results": [r.to_dict() for r in results], "summary": summarize_differences(results)}
            if args.diff
            else [r.to_dict() for r in results]
        )
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0

    if args.csv:
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["country", "city", "exit_ip", "status", "ms", "final_url", "title", "prices", "error"])
        for r in results:
            writer.writerow(
                [
                    r.country,
                    r.city or "",
                    r.exit_ip or "",
                    r.status,
                    r.ms,
                    r.final_url or "",
                    r.title,
                    "; ".join(r.prices),
                    r.error or "",
                ]
            )
        sys.stdout.write(buf.getvalue())
        return 0

    for r in results:
        tag = r.country.upper() + (f"/{r.city}" if r.city else "")
        if r.error:
            print(f"[{tag}] ERROR: {r.error}")
        else:
            price_str = f" | prices={', '.join(r.prices[:3])}" if r.prices else ""
            print(
                f"[{tag}] HTTP {r.status} | ip={r.exit_ip or '-'} | {r.ms}ms | "
                f"hreflang={r.hreflang_count}{price_str} | {r.title}"
            )

    if args.diff:
        diff = summarize_differences(results)
        print(
            f"\nSummary: {diff['succeeded']}/{diff['checked']} ok | "
            f"geo_varies={diff['geo_varies']} | statuses={diff['unique_statuses']}"
        )

    return 0
