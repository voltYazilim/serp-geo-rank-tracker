# Проверка позиций по странам (SERP Rank Tracker) и локальных цен на Python

[English README](./README.md) · [Türkçe (README.tr.md)](./README.tr.md)

Лёгкий Python-инструмент для SEO-специалистов с двумя режимами работы:
1. **`rank_check.py` (без сторонних зависимостей):** проверяет **позиции домена по ключевым словам в Bing и DuckDuckGo с учётом страны** (`ru`, `us`, `tr`, `de`, `fr`, `gb` и др.) напрямую или через резидентный прокси нужной страны (`--use-proxy`).
2. **`geo_check.py`:** проверяет локальную выдачу, региональные цены и `hreflang`-редиректы в 195+ странах и городах.

## Быстрый старт (`rank_check.py`)

```bash
# Проверка позиций по странам в Bing без установки пакетов
python rank_check.py --domain hasproxy.com --countries ru,us,tr,de --keywords "hasproxy,no kyc residential proxy,socks5 udp proxy"

# Проверка в DuckDuckGo с экспортом в JSON
python rank_check.py --domain hasproxy.com --engine ddg --countries ru,us --keywords "hasproxy" --json

# Через реальные резидентные IP каждой страны (HasProxy)
python rank_check.py --domain hasproxy.com --countries ru,us,de --keywords "hasproxy" --use-proxy
```

## Полезные ссылки

- [Гайд по геотаргетингу: штат США, город и ASN (RU)](https://hasproxy.com/ru/blog/geo-targeting-country-city-asn-proxies)
- [Резидентные прокси США](https://hasproxy.com/ru/locations/united-states) · [Прокси Германия](https://hasproxy.com/ru/locations/germany) · [Прокси Нидерланды](https://hasproxy.com/ru/locations/netherlands)
- [SOCKS5 UDP Checker CLI](https://github.com/voltYazilim/socks5-udp-checker) · [Калькулятор трафика](https://hasproxy.com/ru/tools/bandwidth-calculator) · [IP Lookup](https://hasproxy.com/ru/tools/ip-lookup)

Поддерживается **[HasProxy](https://hasproxy.com/ru)** — от **$1/ГБ** без доплат за город и ASN, SOCKS5 UDP, без KYC, **+5% бонус** за пополнение криптовалютой.
