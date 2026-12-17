# Ülke Bazlı SERP Anahtar Kelime Sıra Takip ve Lokal Fiyat Kontrol Aracı (Python)

[English Documentation (README.md)](./README.md) · [Русская документация (README.ru.md)](./README.ru.md)

İki modlu hafif Python SEO aracı:
1. **`rank_check.py` (Sıfır Bağımlılık):** Bing ve DuckDuckGo üzerinde **ülke bazlı (`tr`, `us`, `ru`, `de`, `gb`, `fr` vb.) anahtar kelime sırasını** doğrudan veya ilgili ülkenin residential proxy IP'si üzerinden ölçer; ilk 3 rakip domain'i ve eşleşen URL'yi tablo ya da `--json` olarak döndürür.
2. **`geo_check.py`:** 195+ ülke ve şehirdeki gerçek residential IP'ler üzerinden **lokal sayfa başlığı, bölgesel fiyatlandırma ve hreflang yönlendirmelerini** doğrular.

## Hızlı Kullanım

```bash
# Sıfır kurulumla ülke bazlı Bing anahtar kelime sıra kontrolü
python rank_check.py --domain hasproxy.com --countries tr,us,ru,de --keywords "hasproxy,no kyc residential proxy,socks5 udp proxy"

# DuckDuckGo ile JSON çıktılı kontrol
python rank_check.py --domain hasproxy.com --engine ddg --countries tr,us --keywords "hasproxy" --json

# Her ülke sorgusunu o ülkenin gerçek residential IP'sinden geçirme (--use-proxy)
python rank_check.py --domain hasproxy.com --countries tr,us,de --keywords "hasproxy" --use-proxy
```

## Rehberler & Ücretsiz Araçlar

- [Ülke, Şehir ve ASN Proxy Hedefleme Rehberi](https://hasproxy.com/tr/blog/geo-targeting-country-city-asn-proxies)
- [SERP & SEO Sıralama Takibi Proxy Rehberi](https://hasproxy.com/tr/use-cases/serp-seo-tracking)
- [SOCKS5 UDP Checker CLI](https://github.com/voltYazilim/socks5-udp-checker) · [Trafik Hesaplayıcı](https://hasproxy.com/tr/tools/bandwidth-calculator) · [IP Sorgulama](https://hasproxy.com/tr/tools/ip-lookup)

**[HasProxy](https://hasproxy.com/tr)** — Ülke, eyalet, şehir ve ASN hedefli, süresi dolmayan residential proxy (**$1/GB**'dan başlayan fiyatlar, SOCKS5 UDP, KYC yok, kriptoda **+%5 bonus**).
