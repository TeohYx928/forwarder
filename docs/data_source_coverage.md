# Data Source Coverage

**Routes:** Dalian / Nansha / Shanghai (CN) → Laemchabang (TH) · Vancouver (CA) → Laemchabang (TH) · Tokyo (JP) → Laemchabang (TH)

---

## FreightPulse API

Base URL: `https://freightpulsehq.com`  
Auth: `X-API-Key: fp_live_MA30x2pVXj2kiZkVm1AaBLMEFrlxEFYi` header. Called every run (no quota limit observed).

### Endpoints

**`GET /api/v1/port-congestion`**

Response fields used: `data.data.ports[]` → `port_code`, `port`, `congestion_level`, `avg_wait_time_hours`, `trend`  
Keyed by `port_code` (UN/LOCODE). Used to build col AD Remarks for POL and POD.

**`GET /api/v1/carriers`**

Response fields used: `data.data.ocean[]` → `code` (SCAC), `name`, `on_time_performance`, `reliability_score`, `avg_transit_delay_hours`, `customer_rating`  
Keyed by SCAC code (e.g. `MAEU`, `ONEY`, `EGLV`). Used to build col AE TTAP Comment.

**`GET /api/v1/disruptions`**

Response fields used: `data.data.alerts[]` → `severity`, `title`, `affected_regions[]`, `impact.transit_delay_days`  
Filtered to Asia / Southeast Asia / South Asia / Asia-Pacific regions. Used in col AD Remarks.

**`GET /api/v1/freight-rates?mode=ocean`**

Response fields used: `data.data.ocean.indices` → `fbx_global`, `fbx_change_week`, `scfi`, `wci`  
Used in Row 1 market index banner only.

### Output columns

| Output column | Endpoint | Fields used |
|---|---|---|
| AD — Remarks | `/api/v1/port-congestion` + `/api/v1/disruptions` | congestion_level, avg_wait_time_hours, trend; severity, title, transit_delay_days |
| AE — TTAP Comment | `/api/v1/carriers` | on_time_performance, reliability_score, avg_transit_delay_hours, customer_rating |
| Row 1 — Market index | `/api/v1/freight-rates` | fbx_global, fbx_change_week, scfi, wci |

**Carrier coverage for col AE:**

| Carrier | Covered | Routes |
|---|---|---|
| MAERSK | ✅ | All 5 |
| OCEAN NETWORK EXPRESS | ✅ | CA, JP |
| EVERGREEN | ✅ | CA, JP |
| WAN HAI LINES | ✅ | CA, JP |
| COSCO | ✅ | CA, JP |
| YANG MING | ✅ | CA |
| DIMERCO | ❌ freight forwarder | CN |
| NNR GLOBAL LOGISTICS | ❌ freight forwarder | CN |
| KWE | ❌ freight forwarder | CN |
| OOCL | ❌ not in FreightPulse | CN |
| SITC CONTAINER LINES | ❌ not in FreightPulse | CN |
| NYK LINE | ❌ not in FreightPulse | JP |

---

## GoComet Public API

No auth. Free tier: **3 searches/month**. Cache TTL: 30 days (`scrape_cache/sched_*.json`).

### Endpoints

**`GET https://library.gocomet.com/api/v1/ports?search_query[keyword]=<name>`**

Purpose: resolve port name → internal UUID needed for schedule query.  
Response fields used: `ports[]` → `id` (UUID), `code` (UN/LOCODE). Prefers port where `code` matches LOCODE exactly (fixes ambiguous results e.g. Shanghai vs Pudong).  
Cache TTL: 90 days (`scrape_cache/port_uuid_<LOCODE>.json`).

**`GET https://tracking.gocomet.com/api/v1/public/vessel-schedules?schedule[pol_id]=UUID&schedule[pod_id]=UUID`**

Purpose: fetch all sailings for a route.  
Response fields used from `data[]`:

| Field | Type | Used for |
|---|---|---|
| `carrier_name` | string | match to config carrier |
| `transit` | float | transit days (col P) |
| `transshipment` | int | transshipment count |
| `etd` | YYYY-MM-DD | ETD day of week (col U), CY cutoff estimate (col T) |
| `eta` | YYYY-MM-DD | ETA day of week (col W) |
| `leg[].vessel_name` | string | vessel name (col S) |
| `leg[].service_name` | string | service name |
| `leg[].pod.name` | string | transshipment port names (col R) — extracted from all legs except last |
| `usage_info.used_count` / `limit` | int | monthly quota tracking (logged only) |

Sailings aggregated per carrier: picks earliest departure in 56-day window. Frequency = count of sailings in that window.  
CY cutoff = ETD − 2 days (GoComet free tier does not return actual cutoff dates).

### Output columns

| Output column | Endpoint | Fields used |
|---|---|---|
| P — Transit Day | vessel-schedules | `transit` or `(eta - etd).days` |
| Q — Frequency Weekly | vessel-schedules | count of sailings in 56-day window |
| R — Transshipment Port | vessel-schedules | `leg[:-1][].pod.name` joined with ` / ` |
| S — Vessel/Provider | vessel-schedules | `leg[0].vessel_name` |
| T — CY Closed | vessel-schedules | `etd − 2 days` **(estimated)** |
| U — Day of ETD from POL | vessel-schedules | `etd` → day of week |
| V — Start Depart POL | — | Hardcoded `0` |
| W — Duration POD to inland | vessel-schedules | `eta` → day of week |

**Carrier match per route** (config carriers found in GoComet response):

| Route | GoComet carriers returned | Config matches | Config carriers missing from GoComet |
|---|---|---|---|
| Dalian (CN) → LCH | ONE, KMTC, MAERSK, CMA CGM, EVERGREEN, RCL | **MAERSK** | DIMERCO, NNR, KWE (forwarders); SITC, OOCL (no data for this pair) |
| Nansha (CN) → LCH | ONE, MAERSK, HAPAG-LLOYD, MSC, RCL, CMA CGM | **MAERSK** | DIMERCO, NNR, KWE (forwarders); SITC, OOCL (no data for this pair) |
| Shanghai (CN) → LCH | MAERSK, RCL, KMTC, HAPAG-LLOYD, ONE, MSC, CMA CGM, EVERGREEN | **MAERSK, ONE** | DIMERCO, NNR, KWE (forwarders); SITC, OOCL (no data for this pair) |
| Vancouver (CA) → LCH | MSC, CMA CGM, MAERSK, EVERGREEN, HAPAG-LLOYD, ONE | **MAERSK, EVERGREEN, ONE** | WAN HAI LINES, COSCO, YANG MING (not returned for this pair) |
| Tokyo (JP) → LCH | KMTC, EVERGREEN, HAPAG-LLOYD, CMA CGM, MAERSK, MSC | **EVERGREEN, MAERSK** | ONE, WAN HAI LINES, COSCO, NYK LINE (not returned for this pair) |

Forwarders (DIMERCO, NNR, KWE) will never appear — they are not vessel operators.

---

## ShippingRates.org API

Base URL: `https://shippingrates.org`  
Free tier: 25 req/month. No auth. Cache TTL: 7 days (D&D), 24h (schedules).

### Endpoints

**`POST /api/dd/compare`**

```json
{ "country": "IN", "container_type": "20GP", "days": 30 }
```

Response: `{ "result": { "comparison": [{ "line": "maersk", "free_days": 4 }, ...] } }`  
Returns D&D free days per carrier for a given country.  
**India-centric** — returns empty `{}` for CN, TH, CA, JP. No data for current routes.

**`GET /api/vessel-schedule-options?origin=LOCODE&destination=LOCODE&days_ahead=28&limit=50`**

Response: sailing list with departure/arrival dates, carrier, vessel, transshipment.  
**No usable data returned for any current route** — ShippingRates.org does not cover CN/CA/JP→TH pairs.

### Output columns

| Output column | Endpoint | Result for current routes |
|---|---|---|
| X–AC — D&D free time | `/api/dd/compare` | ❌ empty — India only |
| P–W — Schedule | `/api/vessel-schedule-options` | ❌ empty — routes not covered |

Relevant only if India routes (INMAA, IDJKT) are added to `ROUTES`.

---

## Web Scraping — `dd_scraper.py`

Target: standard published D&D tariffs from carrier websites → cols X–AC.  
Method: `requests` first, Playwright fallback. Cache TTL: 30 days (`scrape_cache/dd_std_*.json`).  
**Current status: 0 carriers scraped successfully.**

### URLs targeted per carrier

| Carrier | URL | Context | Result |
|---|---|---|---|
| MAERSK | `https://www.maersk.com/local-information/asia-pacific/thailand` | POD Thailand | D&D table is a PNG image — text regex 0 hits |
| MAERSK | `https://www.maersk.com/local-information/north-america/canada` | POL Canada | Not reached (Thailand already failed) |
| MAERSK | `https://www.maersk.com/local-information/asia-pacific/japan` | POL Japan | Not reached |
| OCEAN NETWORK EXPRESS | `https://th.one-line.com/standard-page/detention-and-demurrage-charges` | POD Thailand | D&D table is a PNG image — text regex 0 hits |
| OCEAN NETWORK EXPRESS | `https://th.one-line.com/customer-advisory/new-demurrage-and-detention-tariff` | POD Thailand | Fallback; same issue |
| COSCO | `https://elines.coscoshipping.com/ebusiness/demurrageDetentionTariff` | General | JavaScript SPA — static fetch returns empty body |
| EVERGREEN | `https://www.shipmentlink.com/th/` | POD Thailand | JavaScript-rendered — 0 hits |
| EVERGREEN | `https://www.evergreen-line.com/tariff/jsp/TariffAndRates.jsp` | General | Fallback |
| YANG MING | `https://e-solution.yangming.com/LocalSite/Local_News_Info_Rwd_Country.aspx?func=LOCAL_IMP&localver=TH` | POD Thailand | JavaScript form — 0 hits from static fetch |
| YANG MING | `https://e-solution.yangming.com/LocalSite/Local_News_Info_Rwd_Country.aspx?func=LOCAL_EXP&localver=TH` | POD Thailand | Same |
| YANG MING | `https://www.yangming.com/en/esolution/price_and_tariff/demurrage_and_detention` | General | Fallback |
| WAN HAI LINES | `https://web.wanhai.com/index.jsp?web=whlhke&file_num=67418` | General | DNS resolution failure |

### What the scraper tries to extract

From HTML text (after stripping tags), sliding window regex looks for:
- Day counts near keywords: `demurrage`, `detention`, `free time`, `free days`, `DEM`, `DET`, `combined free`
- Pattern: `\b\d{1,3}\s*(calendar\s*)?days?\b`
- Categories assigned: `dem` / `det` / `comb` / `free`
- Geographic context: `th` / `ca` / `jp` / `general`
- Maps to: `dem_pol`, `det_pol`, `comb_pol`, `dem_pod`, `det_pod`, `comb_pod`

### Why it fails

| Blocker | Affects |
|---|---|
| D&D table embedded as **PNG image** in HTML | MAERSK, ONE — confirmed by extracting base64 PNGs from page source |
| **JavaScript SPA** — page body empty without JS execution | COSCO |
| **JavaScript-rendered content** — Playwright needed | EVERGREEN, YANG MING |
| **DNS failure** — domain unreachable | WAN HAI LINES |

Playwright fallback in `_fetch_html()` handles JS rendering but cannot read text inside PNG images.

---

## Column coverage matrix

Legend: ✅ Auto-filled · ⚠️ Partial/estimated · ❌ Blank (manual required) · — Not applicable

| Col | Name | Status | FreightPulse | GoComet | ShippingRates | Web Scraping | Notes |
|---|---|---|---|---|---|---|---|
| A | Port Of Loading | ✅ | — | — | — | — | From `config.py` ROUTES; first carrier row only |
| B | Port Of Discharge | ✅ | — | — | — | — | From `config.py` ROUTES; first carrier row only |
| C | Shipping Calendar Control | ❌ | — | — | — | — | WisE system field — manual |
| D | WisE Shipping Route ID | ❌ | — | — | — | — | Internal code e.g. `SRCNTH001` — manual |
| E | WisE Shipping Route Desc | ❌ | — | — | — | — | Programme name — manual |
| F | Forecast for 6 Months | ❌ | — | — | — | — | Volume commitment e.g. `6x20ft / 21x40ft` — manual |
| G | Port Of Loading (Ref) | ✅ | — | — | — | — | Row-level repeat of A; from `config.py` |
| H | Port Of Discharge (Ref) | ✅ | — | — | — | — | Row-level repeat of B; from `config.py` |
| I | Carriers | ✅ | — | — | — | — | From `config.py` ROUTES carriers list |
| J | Final Nominated Carrier | ❌ | — | — | — | — | Human selection — manual |
| K | Current Selling (20ft) | ❌ | — | — | — | — | Previous contract rate — manual |
| L | Current Selling (40ft) | ❌ | — | — | — | — | Previous contract rate — manual |
| M | New Selling (20ft) | ❌ | — | — | — | — | Proposed rate from carrier negotiation — manual |
| N | New Selling (40ft) | ❌ | — | — | — | — | Proposed rate from carrier negotiation — manual |
| O | Freight Condition | ❌ | — | — | — | — | Surcharge terms e.g. EFS/BAF — manual |
| P | Transit Day | ✅ | — | ✅ | ❌ no data | — | Days POL→POD; blank for carriers not in GoComet |
| Q | Frequency Weekly | ✅ | — | ✅ | ❌ no data | — | Sailing count in 56-day window |
| R | Transshipment Port | ✅ | — | ✅ | ❌ no data | — | `"Direct"` or port names from leg data |
| S | Vessel / Provider | ⚠️ | — | ⚠️ | ❌ no data | — | Vessel name when GoComet has it; ~15% sailings missing vessel |
| T | CY Closed | ⚠️ | — | ⚠️ | ❌ no data | — | **ETD − 2 days estimate** — GoComet free tier has no actual cutoff |
| U | Day of ETD from POL | ✅ | — | ✅ | ❌ no data | — | Day of week of departure |
| V | Start Depart from POL | ✅ | — | — | — | — | Always `0` — hardcoded reference day |
| W | Duration POD to Inland | ✅ | — | ✅ | ❌ no data | — | ETA day of week at POD |
| X | Demurrage (POL) | ❌ | — | — | ❌ India only | ❌ blocked | No split DEM data available via any API or scraper |
| Y | Detention (POL) | ❌ | — | — | ❌ India only | ❌ blocked | No split DET data available via any API or scraper |
| Z | Combined DEM+DET (POL) | ❌ | — | — | ❌ India only | ❌ blocked | No combined POL data via any API or scraper |
| AA | Demurrage (POD) | ❌ | — | — | ❌ India only | ❌ blocked | No split DEM data available via any API or scraper |
| AB | Detention (POD) | ❌ | — | — | ❌ India only | ❌ blocked | No split DET data available via any API or scraper |
| AC | Combined DEM+DET (POD) | ❌ | — | — | ❌ India only | ❌ blocked | No combined POD data via any API or scraper |
| AD | Remarks | ✅ | ✅ | — | — | — | Congestion at POL+POD + active disruption alerts |
| AE | TTAP Comment | ⚠️ | ⚠️ | — | — | — | Carrier performance metrics; blank for forwarders + OOCL/SITC/NYK |
| AF | Importer Comment | ❌ | — | — | — | — | Stakeholder feedback — manual |
| AG | Exporter Comment | ❌ | — | — | — | — | Stakeholder feedback — manual |

**Summary:**

| Status | Count | Columns |
|---|---|---|
| ✅ Auto-filled | 10 | A, B, G, H, I, P, Q, R, U, V, W, AD |
| ⚠️ Partial / estimated | 3 | S (vessel sometimes missing), T (CY cutoff estimated), AE (forwarders blank) |
| ❌ Blank — no API/scraper covers it | 20 | C, D, E, F, J, K, L, M, N, O, X, Y, Z, AA, AB, AC, AF, AG + V always 0 |

D&D columns X–AC: ShippingRates.org returns data **only for India routes**. Web scraping blocked on all carriers (PNG images or JS-rendered). No automated source available for CN/CA/JP routes.

---

## Full carrier × source matrix

| Carrier | Route(s) | GoComet P–W | D&D X–AC (scraped) | FreightPulse AE |
|---|---|---|---|---|
| DIMERCO | CN→TH | ❌ forwarder | ❌ | ❌ forwarder |
| NNR GLOBAL LOGISTICS | CN→TH | ❌ forwarder | ❌ | ❌ forwarder |
| KWE | CN→TH | ❌ forwarder | ❌ | ❌ forwarder |
| SITC CONTAINER LINES | CN→TH | ❌ not in GoComet | ❌ | ❌ not in FP |
| MAERSK | All 5 | ✅ all routes | ❌ image-blocked | ✅ |
| OOCL | CN→TH | ❌ not in GoComet | ❌ | ❌ not in FP |
| OCEAN NETWORK EXPRESS | CA, JP→TH | ✅ CA · ❌ JP | ❌ image-blocked | ✅ |
| EVERGREEN | CA, JP→TH | ✅ CA · ✅ JP | ❌ JS-blocked | ✅ |
| WAN HAI LINES | CA, JP→TH | ❌ not in GoComet | ❌ DNS fail | ✅ |
| COSCO | CA, JP→TH | ❌ not in GoComet | ❌ JS SPA | ✅ |
| YANG MING | CA→TH | ❌ not in GoComet | ❌ JS form | ✅ |
| NYK LINE | JP→TH | ❌ not in GoComet | ❌ merged into ONE | ❌ not in FP |
