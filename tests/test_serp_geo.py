from http.server import BaseHTTPRequestHandler, HTTPServer
import io
import json
import threading
import unittest
from unittest.mock import patch

from serp_geo_rank_tracker import (
    GeoProbeResult,
    build_geo_proxy_url,
    check_country,
    extract_page_snapshot,
    summarize_differences,
)
from serp_geo_rank_tracker.cli import main as cli_main


SAMPLE_HTML = """<!doctype html>
<html lang="en-US">
  <head>
    <title>Residential Proxies — $1/GB | Example</title>
    <meta name="description" content="Compare regional pricing across countries." />
    <link rel="canonical" href="https://example.com/en/pricing" />
    <link rel="alternate" hreflang="en" href="https://example.com/en/pricing" />
    <link rel="alternate" hreflang="de" href="https://example.com/de/pricing" />
    <link rel="alternate" hreflang="tr" href="https://example.com/tr/pricing" />
    <script>const hiddenPrice = "$999.99";</script>
  </head>
  <body>
    <h1>Global Pricing</h1>
    <p>Starter: $1.00 / GB or €0.92 / GB (also 35,00 TL).</p>
  </body>
</html>
"""


class _MockHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:  # noqa: N802
        if self.path == "/ip":
            body = json.dumps({"ip": "203.0.113.42", "country": "US"}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(body)
            return

        body = SAMPLE_HTML.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        return


class TestSerpGeoRankTracker(unittest.TestCase):
    def test_extract_page_snapshot(self) -> None:
        snap = extract_page_snapshot(SAMPLE_HTML)
        self.assertEqual(snap.html_lang, "en-US")
        self.assertEqual(snap.title, "Residential Proxies — $1/GB | Example")
        self.assertEqual(snap.h1, "Global Pricing")
        self.assertEqual(snap.canonical, "https://example.com/en/pricing")
        self.assertEqual(snap.meta_description, "Compare regional pricing across countries.")
        self.assertEqual(snap.hreflangs["de"], "https://example.com/de/pricing")
        self.assertEqual(len(snap.hreflangs), 3)
        self.assertIn("$1.00", snap.prices)
        self.assertIn("€0.92", snap.prices)
        # Script contents must be ignored
        self.assertNotIn("$999.99", snap.prices)

    def test_build_geo_proxy_presets_and_template(self) -> None:
        res_url = build_geo_proxy_url(
            "US",
            state="NY",
            city="New York City",
            preset="hasproxy-residential",
            user="u1",
            password="p1",
        )
        self.assertEqual(
            res_url,
            "http://u1-type-residential-country-us-state-ny-city-newyorkcity:p1@p1.hasproxy.com:9000",
        )

        prem_url = build_geo_proxy_url(
            "DE",
            city="Berlin",
            preset="hasproxy-premium",
            user="u2",
            password="p2",
        )
        self.assertEqual(
            prem_url,
            "http://u2+country=de+city=berlin+mode=fast:p2@rs.hasproxy.com:8082",
        )

        tpl_url = build_geo_proxy_url(
            "gb",
            city="london",
            proxy_template="http://{user}_{country}_{city}:{pass}@{host}:{port}",
            user="alice",
            password="pw",
            host="proxy.local",
            port=8080,
        )
        self.assertEqual(tpl_url, "http://alice_gb_london:pw@proxy.local:8080")

    def test_live_local_http_probe_and_cli(self) -> None:
        server = HTTPServer(("127.0.0.1", 0), _MockHandler)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            url = f"http://127.0.0.1:{port}/pricing"
            ip_url = f"http://127.0.0.1:{port}/ip"
            res = check_country(url, "us", proxy_url=None, verify_ip=True, ip_check_url=ip_url)
            self.assertIsNone(res.error)
            self.assertEqual(res.status, 200)
            self.assertEqual(res.exit_ip, "203.0.113.42")
            self.assertEqual(res.exit_country, "US")
            self.assertEqual(res.hreflang_count, 3)

            buf = io.StringIO()
            with patch("sys.stdout", buf):
                rc = cli_main(["--url", url, "--countries", "us,de", "--ip-check-url", ip_url, "--json", "--diff"])
            self.assertEqual(rc, 0)
            parsed = json.loads(buf.getvalue())
            self.assertEqual(len(parsed["results"]), 2)
            self.assertEqual(parsed["summary"]["succeeded"], 2)
            self.assertFalse(parsed["summary"]["geo_varies"])
        finally:
            server.shutdown()
            server.server_close()

    def test_summarize_differences_detects_geo_variation(self) -> None:
        r_us = GeoProbeResult(country="us", status=200, final_url="https://shop.test/us", title="Shop US", prices=["$19.99"])
        r_de = GeoProbeResult(country="de", status=200, final_url="https://shop.test/de", title="Shop DE", prices=["€18.49"])
        diff = summarize_differences([r_us, r_de])
        self.assertTrue(diff["geo_varies"])
        self.assertEqual(diff["prices_by_country"], {"us": ["$19.99"], "de": ["€18.49"]})


if __name__ == "__main__":
    unittest.main()
