# Ülke & Şehir Bazlı SERP ve Lokal Fiyat Kontrol Aracı (Python)

[English Documentation (README.md)](./README.md)

SEO uzmanları ve e-ticaret ekipleri için 195+ ülke ve şehirdeki gerçek residential IP'ler üzerinden **lokal sayfa görünümü, bölgesel fiyatlandırma ve hreflang yönlendirmelerini** test eden hafif Python aracı.

## Hızlı Kullanım

```bash
pip install -r requirements.txt
cp .env.example .env

python geo_check.py --url https://example.com --countries tr,us,de,gb
python geo_check.py --url https://example.com --countries de --city berlin --json
```

## Rehberler & Ücretsiz Araçlar

- [SERP & SEO Sıralama Takibi Proxy Rehberi](https://hasproxy.com/tr/use-cases/serp-seo-tracking)
- [E-Ticaret Fiyat Takibi Rehberi](https://hasproxy.com/tr/use-cases/e-commerce-price-monitoring)
- [Trafik Hesaplayıcı](https://hasproxy.com/tr/tools/bandwidth-calculator) · [IP Sorgulama](https://hasproxy.com/tr/tools/ip-lookup)

**[HasProxy](https://hasproxy.com/tr)** — Ülke, şehir ve ASN hedefli, süresi dolmayan residential proxy (**$1/GB**'dan başlayan fiyatlarla).
