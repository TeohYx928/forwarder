# Remove ShippingRates.org client and D&D web scraper

Removed `fowarder/shippingrates/` and the web scraping code from `fowarder/dd_scraper/scraper.py`
(now `loaders.py`) because both produced zero usable data for any configured route.

## ShippingRates.org

`POST /api/dd/compare` is India-centric — returns `{}` for CN, TH, CA, JP.
`GET /api/vessel-schedule-options` returns no sailings for any CN/CA/JP -> TH pair.
Every call consumed free-tier quota (25 req/month) with no return.

## D&D web scraper

Attempted to extract demurrage/detention free days from carrier websites for CA/JP routes.
All carriers blocked:

| Carrier | Blocker |
|---|---|
| MAERSK, ONE | D&D table embedded as PNG image — regex finds 0 text hits |
| COSCO | JavaScript SPA — static fetch returns empty body |
| EVERGREEN, YANG MING | JavaScript-rendered content |
| WAN HAI LINES | DNS resolution failure |

Playwright fallback handles JS rendering but cannot read text inside PNG images.
`dd_standard.json` covers the same carriers manually and is more reliable.

## What remains

D&D data now comes exclusively from two committed JSON files:
- `data/dd_contracted.json` — negotiated CN->TH terms
- `data/dd_standard.json` — manually-maintained CA/JP->TH published tariffs

These are maintained by the logistics team and have full coverage for current routes.
