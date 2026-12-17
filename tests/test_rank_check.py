import base64
import os
import unittest

from rank_check import (
    build_proxy_dict,
    decode_bing_redirect,
    decode_ddg_redirect,
    domain_matches,
    is_captcha_or_block,
    normalize_domain,
    parse_bing_results,
    parse_ddg_results,
)


class TestRankCheck(unittest.TestCase):
    def test_domain_matching(self):
        self.assertEqual(normalize_domain("https://www.HasProxy.com/en/pricing"), "hasproxy.com")
        self.assertTrue(domain_matches("https://hasproxy.com/ru/protocols", "hasproxy.com"))
        self.assertTrue(domain_matches("https://docs.hasproxy.com/guide", "www.hasproxy.com"))
        self.assertFalse(domain_matches("https://haproxy.org/", "hasproxy.com"))

    def test_decode_bing_base64_redirect(self):
        target = "https://hasproxy.com/en/blog/no-kyc-residential-proxies"
        encoded = base64.urlsafe_b64encode(target.encode()).decode().rstrip("=")
        bing_url = f"https://www.bing.com/ck/a?!&&p=123&u=a1{encoded}&ntb=1"
        self.assertEqual(decode_bing_redirect(bing_url), target)

    def test_decode_ddg_redirect(self):
        ddg_url = "//duckduckgo.com/l/?uddg=https%3A%2F%2Fhasproxy.com%2Fen%2Fprotocols&rut=abc"
        self.assertEqual(decode_ddg_redirect(ddg_url), "https://hasproxy.com/en/protocols")

    def test_parse_bing_results(self):
        html = """
        <ol id="b_results">
          <li class="b_algo"><h2><a href="https://example.com/a">Example A</a></h2></li>
          <li class="b_algo"><h2><a href="https://hasproxy.com/en/pricing">HasProxy Pricing</a></h2></li>
        </ol>
        """
        results = parse_bing_results(html)
        self.assertEqual(len(results), 2)
        self.assertEqual(results[1].rank, 2)
        self.assertEqual(results[1].domain, "hasproxy.com")

    def test_parse_ddg_results(self):
        html = """
        <div class="results">
          <a class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fhasproxy.com%2Fru">HasProxy RU</a>
        </div>
        """
        results = parse_ddg_results(html)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].url, "https://hasproxy.com/ru")

    def test_proxy_builder_residential_and_premium(self):
        old = {k: os.environ.get(k) for k in ("PROXY_HOST", "PROXY_HTTP_PORT", "PROXY_USER", "PROXY_PASS")}
        try:
            os.environ["PROXY_USER"] = "demo"
            os.environ["PROXY_PASS"] = "secret"
            os.environ["PROXY_HOST"] = "p1.hasproxy.com"
            os.environ["PROXY_HTTP_PORT"] = "9000"
            p1 = build_proxy_dict("us", "chicago")
            self.assertEqual(p1["http"], "http://demo-type-residential-country-us-city-chicago:secret@p1.hasproxy.com:9000")

            os.environ["PROXY_HOST"] = "rs.hasproxy.com"
            os.environ["PROXY_HTTP_PORT"] = "8082"
            rs = build_proxy_dict("de", "berlin")
            self.assertEqual(rs["http"], "http://demo+country=de+city=berlin+mode=fast:secret@rs.hasproxy.com:8082")
        finally:
            for k, v in old.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v

    def test_captcha_detection(self):
        self.assertTrue(is_captcha_or_block("<html>cf-turnstile</html>", 200))
        self.assertTrue(is_captcha_or_block("ok", 429))
        self.assertFalse(is_captcha_or_block("<ol id='b_results'></ol>", 200))


if __name__ == "__main__":
    unittest.main()
