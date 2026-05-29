# Data Platform Coverage — Freight Summary Generator

**Routes:** Dalian / Nansha / Shanghai (CN) → Laemchabang (TH) · Vancouver (CA) → Laemchabang (TH) · Tokyo (JP) → Laemchabang (TH)

---

## 1. Overview

Nine data platforms were explored to automate the Freight Summary Excel. They fall into two groups:

**Active — integrated and running:**

| Platform | Purpose |
|---|---|
| FreightPulse API | Market intelligence — port congestion, carrier performance, disruption alerts, freight indices |
| GoComet Public API | Vessel schedules — transit days, frequency, transshipment ports, ETD/ETA days |
| ShippingRates.org API | D&D free days + vessel schedules — active but India-centric; no data for current routes |
| Web Scraping (`dd_scraper.py`) | Standard published D&D tariffs from carrier websites — active but blocked on all carriers |

**Evaluated — not yet integrated:**

| Platform | Purpose | Status |
|---|---|---|
| Searates | Spot freight rate comparison | Web access available; API pending approval |
| Freightos | Spot freight rate comparison | Web access available; API pending approval |
| Freightify | Freight rate platform — scope TBD | Meeting booked; awaiting confirmation |
| Xeneta | Rate benchmarks + schedule reliability | Research only — no access |
| Cargorates.ai | Freight rate platform — scope unknown | Name only — cannot be found online |

Searates and Freightos were tested via web UI against the Dalian → Laem Chabang lane. Neither returned our nominated carriers. Both are candidates for spot rate benchmarking once API access is granted — not replacements for contracted rates. Freightify has not yet been demoed; column coverage and carrier support unknown pending the meeting. Xeneta is a paid rate-benchmark and schedule-reliability platform; endpoints and carrier coverage researched from API docs but no account obtained. Cargorates.ai is known by name only and cannot be found via public internet search.

---

## 2. Current Access Status

| Platform | Type | Auth | Quota | Status |
|---|---|---|---|---|
| FreightPulse | REST API | `X-API-Key` header | No limit observed | ✅ Active |
| GoComet | Public REST API | None | 3 searches/month (free tier) | ✅ Active |
| ShippingRates.org | REST API | None | 25 req/month (free tier) | ✅ Active — no data for current routes |
| Web Scraping | HTTP requests + Playwright | None | No limit | ✅ Active — 0 hits (carriers block extraction) |
| Searates | Web UI tested; API not yet integrated | API key (pending) | Unknown | ⏳ Pending API approval |
| Freightos | Web UI tested; API not yet integrated | API key (pending) | Unknown | ⏳ Pending API approval |
| Freightify | Not yet accessed | Unknown | Unknown | 📅 Meeting booked — awaiting confirmation |
| Xeneta | REST API | `X-Auth` header | Unknown | 🔍 Research only — no API access |
| Cargorates.ai | Unknown | Unknown | Unknown | 🔍 Research only — cannot be found online |

---

## 3. Column Coverage Matrix

Legend: ✅ Auto-filled · ⚠️ Partial/estimated · ❌ Blank (no data) · — Not applicable

| Col | Name | Status | FreightPulse | GoComet | ShippingRates | Web Scraping | Searates | Freightos | Freightify | Xeneta | Cargorates.ai |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | Port Of Loading | ✅ | — | — | — | — | — | — | — | — | — |
| B | Port Of Discharge | ✅ | — | — | — | — | — | — | — | — | — |
| C | Shipping Calendar Control | ❌ | — | — | — | — | — | — | — | — | — |
| D | WisE Shipping Route ID | ❌ | — | — | — | — | — | — | — | — | — |
| E | WisE Shipping Route Desc | ❌ | — | — | — | — | — | — | — | — | — |
| F | Forecast for 6 Months | ❌ | — | — | — | — | — | — | — | — | — |
| G | Port Of Loading (Ref) | ✅ | — | — | — | — | — | — | — | — | — |
| H | Port Of Discharge (Ref) | ✅ | — | — | — | — | — | — | — | — | — |
| I | Carriers | ✅ | — | — | — | — | — | — | — | — | — |
| J | Final Nominated Carrier | ❌ | — | — | — | — | — | — | — | — | — |
| K | Current Selling (20ft) | ❌ | — | — | — | — | ❌ not tested | ❌ not tested | ❓ unknown | ⚠️ market benchmark | ❓ unknown |
| L | Current Selling (40ft) | ❌ | — | — | — | — | ❌ not tested | ❌ not tested | ❓ unknown | ⚠️ market benchmark | ❓ unknown |
| M | New Selling (20ft) | ❌ | — | — | — | — | ❌ not tested | ❌ not tested | ❓ unknown | ⚠️ carrier spread | ❓ unknown |
| N | New Selling (40ft) | ❌ | — | — | — | — | ❌ not tested | ❌ not tested | ❓ unknown | ⚠️ carrier spread | ❓ unknown |
| O | Freight Condition | ❌ | — | — | — | — | — | — | ❓ unknown | — | ❓ unknown |
| P | Transit Day | ✅ | — | ✅ | ❌ no data | — | ❌ not tested | ❌ not tested | ❓ unknown | ❌ | ❓ unknown |
| Q | Frequency Weekly | ✅ | — | ✅ | ❌ no data | — | ❌ not tested | ❌ not tested | ❓ unknown | ❌ | ❓ unknown |
| R | Transshipment Port | ✅ | — | ✅ | ❌ no data | — | ❌ not tested | ❌ not tested | ❓ unknown | ❌ | ❓ unknown |
| S | Vessel / Provider | ⚠️ | — | ⚠️ | ❌ no data | — | ❌ not tested | ❌ not tested | ❓ unknown | ❌ | ❓ unknown |
| T | CY Closed | ⚠️ | — | ⚠️ | ❌ no data | — | ❌ not tested | ❌ not tested | ❓ unknown | ❌ | ❓ unknown |
| U | Day of ETD from POL | ✅ | — | ✅ | ❌ no data | — | ❌ not tested | ❌ not tested | ❓ unknown | ❌ | ❓ unknown |
| V | Start Depart from POL | ✅ | — | — | — | — | — | — | — | — | — |
| W | Duration POD to Inland | ✅ | — | ✅ | ❌ no data | — | ❌ not tested | ❌ not tested | ❓ unknown | ❌ | ❓ unknown |
| X | Demurrage (POL) | ❌ | — | — | ❌ India only | ❌ blocked | ❌ not tested | ❌ not tested | ❓ unknown | ❌ | ❓ unknown |
| Y | Detention (POL) | ❌ | — | — | ❌ India only | ❌ blocked | ❌ not tested | ❌ not tested | ❓ unknown | ❌ | ❓ unknown |
| Z | Combined DEM+DET (POL) | ❌ | — | — | ❌ India only | ❌ blocked | ❌ not tested | ❌ not tested | ❓ unknown | ❌ | ❓ unknown |
| AA | Demurrage (POD) | ❌ | — | — | ❌ India only | ❌ blocked | ❌ not tested | ❌ not tested | ❓ unknown | ❌ | ❓ unknown |
| AB | Detention (POD) | ❌ | — | — | ❌ India only | ❌ blocked | ❌ not tested | ❌ not tested | ❓ unknown | ❌ | ❓ unknown |
| AC | Combined DEM+DET (POD) | ❌ | — | — | ❌ India only | ❌ blocked | ❌ not tested | ❌ not tested | ❓ unknown | ❌ | ❓ unknown |
| AD | Remarks | ✅ | ✅ | — | — | — | — | — | — | — | ❓ unknown |
| AE | TTAP Comment | ⚠️ | ⚠️ | — | — | — | — | — | — | ⚠️ reliability % | ❓ unknown |
| AF | Importer Comment | ❌ | — | — | — | — | — | — | — | — | — |
| AG | Exporter Comment | ❌ | — | — | — | — | — | — | — | — | — |

**Summary:**

| Status | Count | Columns |
|---|---|---|
| ✅ Auto-filled | 11 | A, B, G, H, I, P, Q, R, U, V, W, AD |
| ⚠️ Partial / estimated | 3 | S (vessel sometimes missing), T (CY cutoff estimated), AE (forwarders blank) |
| ❌ Blank — no source covers it | 19 | C, D, E, F, J, K, L, M, N, O, X, Y, Z, AA, AB, AC, AF, AG |

**Notes:**
- Cols K–N (selling rates): Searates/Freightos not tested — API pending. Xeneta provides market benchmark (K/L) and carrier-spread (M/N) for MAERSK and ONE; other config carriers not available in Xeneta.
- Cols X–AC (D&D): ShippingRates.org India-centric. Web scraping blocked on all carriers. Xeneta, Searates, Freightos D&D coverage unknown or not applicable.
- Col AE (TTAP Comment): Xeneta provides `schedule_reliability` % + avg late arrivals for MAERSK, ONE, YANG MING.
- V always `0` — hardcoded reference, not a data gap.

---

## 4. Full Carrier × Source Matrix

| Carrier | Route(s) | GoComet P–W | D&D X–AC (scraper) | FreightPulse AE | Searates (rates) | Freightos (rates) | Freightify | Xeneta K–N | Xeneta AE | Cargorates.ai |
|---|---|---|---|---|---|---|---|---|---|---|
| DIMERCO | CN→TH | ❌ forwarder | ❌ | ❌ forwarder | ❌ not returned | ❌ not returned | ❓ unknown | ❌ forwarder | ❌ forwarder | ❓ unknown |
| NNR GLOBAL LOGISTICS | CN→TH | ❌ forwarder | ❌ | ❌ forwarder | ❌ not returned | ❌ not returned | ❓ unknown | ❌ forwarder | ❌ forwarder | ❓ unknown |
| KWE | CN→TH | ❌ forwarder | ❌ | ❌ forwarder | ❌ not returned | ❌ not returned | ❓ unknown | ❌ forwarder | ❌ forwarder | ❓ unknown |
| SITC CONTAINER LINES | CN→TH | ❌ not in GoComet | ❌ | ❌ not in FP | ✅ returned (web test) | ❌ not returned | ❓ unknown | ❌ not in Xeneta | ❌ not in Xeneta | ❓ unknown |
| MAERSK | All 5 | ✅ all routes | ❌ image-blocked | ✅ | ❌ not returned | ❌ not returned | ❓ unknown | ✅ maersk_line | ✅ | ❓ unknown |
| OOCL | CN→TH | ❌ not in GoComet | ❌ | ❌ not in FP | ❌ not returned | ❌ not returned | ❓ unknown | ❌ not in Xeneta | ❌ not in Xeneta | ❓ unknown |
| OCEAN NETWORK EXPRESS | CA, JP→TH | ✅ CA · ❌ JP | ❌ image-blocked | ✅ | ❌ not returned | ❌ not returned | ❓ unknown | ✅ ocean_network_express | ✅ | ❓ unknown |
| EVERGREEN | CA, JP→TH | ✅ CA · ✅ JP | ❌ JS-blocked | ✅ | ❌ not returned | ❌ not returned | ❓ unknown | ❌ not in carrier-spread | ❌ not confirmed | ❓ unknown |
| WAN HAI LINES | CA, JP→TH | ❌ not in GoComet | ❌ DNS fail | ✅ | ❌ not returned | ❌ not returned | ❓ unknown | ❌ not in Xeneta | ❌ not in Xeneta | ❓ unknown |
| COSCO | CA, JP→TH | ❌ not in GoComet | ❌ JS SPA | ✅ | ❌ not returned | ❌ not returned | ❓ unknown | ❌ not in Xeneta | ❌ not in Xeneta | ❓ unknown |
| YANG MING | CA→TH | ❌ not in GoComet | ❌ JS form | ✅ | ❌ not returned | ❌ not returned | ❓ unknown | ❌ not in carrier-spread | ✅ yang_ming_lines | ❓ unknown |
| NYK LINE | JP→TH | ❌ not in GoComet | ❌ merged into ONE | ❌ not in FP | ❌ not returned | ❌ not returned | ❓ unknown | ❌ not in Xeneta | ❌ not in Xeneta | ❓ unknown |

**Searates/Freightos web test** (Dalian → Laem Chabang, FCL 40'HC, June 2026):
- Searates returned: TBN, SITC — SITC is a config carrier but has no contracted rate; all nominated carriers missing
- Freightos returned: Seabay only — none of our carriers present
- Both platforms surface **spot market rates from carriers with open digital distribution** — contracted forwarders (DIMERCO, NNR, KWE) do not participate in spot marketplaces

---

## 5. Platform Details

---

### FreightPulse API

Base URL: `https://freightpulsehq.com`  
Auth: `X-API-Key: fp_live_MA30x2pVXj2kiZkVm1AaBLMEFrlxEFYi` header. Called every run.

**`GET /api/v1/port-congestion`**

Response fields used: `data.data.ports[]` → `port_code`, `port`, `congestion_level`, `avg_wait_time_hours`, `trend`  
Keyed by UN/LOCODE. Used to build col AD Remarks for POL and POD.

**`GET /api/v1/carriers`**

Response fields used: `data.data.ocean[]` → `code` (SCAC), `name`, `on_time_performance`, `reliability_score`, `avg_transit_delay_hours`, `customer_rating`  
Keyed by SCAC (e.g. `MAEU`, `ONEY`, `EGLV`). Used to build col AE TTAP Comment.

**`GET /api/v1/disruptions`**

Response fields used: `data.data.alerts[]` → `severity`, `title`, `affected_regions[]`, `impact.transit_delay_days`  
Filtered to Asia / Southeast Asia / South Asia / Asia-Pacific. Used in col AD Remarks.

**`GET /api/v1/freight-rates?mode=ocean`**

Response fields used: `data.data.ocean.indices` → `fbx_global`, `fbx_change_week`, `scfi`, `wci`  
Used in Row 1 market index banner only.

| Output column | Endpoint | Fields used |
|---|---|---|
| AD — Remarks | `/api/v1/port-congestion` + `/api/v1/disruptions` | congestion_level, avg_wait_time_hours, trend; severity, title, transit_delay_days |
| AE — TTAP Comment | `/api/v1/carriers` | on_time_performance, reliability_score, avg_transit_delay_hours, customer_rating |
| Row 1 — Market index | `/api/v1/freight-rates` | fbx_global, fbx_change_week, scfi, wci |

SCAC codes configured: MAEU (MAERSK), ONEY (ONE), EGLV (EVERGREEN), WHLC (WAN HAI), COSU (COSCO), YMLU (YANG MING). Forwarders DIMERCO/NNR/KWE and lines OOCL/SITC/NYK have no SCAC mapping — col AE blank for these.

---

### GoComet Public API

No auth. Free tier: **3 searches/month**. Cache TTL: 30 days (`scrape_cache/sched_*.json`).

**`GET https://library.gocomet.com/api/v1/ports?search_query[keyword]=<name>`**

Resolves port name → internal UUID. Response: `ports[]` → `id` (UUID), `code` (UN/LOCODE).  
Prefers port where `code` matches LOCODE exactly (prevents Shanghai → Pudong mismatch).  
Cache TTL: 90 days (`scrape_cache/port_uuid_<LOCODE>.json`).

**`GET https://tracking.gocomet.com/api/v1/public/vessel-schedules?schedule[pol_id]=UUID&schedule[pod_id]=UUID`**

| Response field | Type | Used for |
|---|---|---|
| `carrier_name` | string | match to config carrier |
| `transit` | float | transit days (col P) |
| `transshipment` | int | transshipment count |
| `etd` | YYYY-MM-DD | ETD day of week (col U), CY cutoff estimate (col T) |
| `eta` | YYYY-MM-DD | ETA day of week (col W) |
| `leg[].vessel_name` | string | vessel name (col S) |
| `leg[].pod.name` | string | transshipment port names (col R) — all legs except last |
| `usage_info.used_count` / `limit` | int | quota tracking (logged only) |

Sailings aggregated per carrier: earliest departure in 56-day window. Frequency = count in window.  
CY cutoff = ETD − 2 days — GoComet free tier does not expose actual cutoff dates.  
JPTYO→THLCH returns 422 (no GoComet data for this pair) — handled gracefully as `{}`.

| Output column | Endpoint | Fields used |
|---|---|---|
| P — Transit Day | vessel-schedules | `transit` or `(eta - etd).days` |
| Q — Frequency Weekly | vessel-schedules | count of sailings in 56-day window |
| R — Transshipment Port | vessel-schedules | `leg[:-1][].pod.name` joined with ` / ` |
| S — Vessel/Provider | vessel-schedules | `leg[0].vessel_name` |
| T — CY Closed | vessel-schedules | `etd − 2 days` (estimated) |
| U — Day of ETD from POL | vessel-schedules | `etd` → day of week |
| V — Start Depart POL | — | Hardcoded `0` |
| W — Duration POD to inland | vessel-schedules | `eta` → day of week |

---

### ShippingRates.org API

Base URL: `https://shippingrates.org`  
Free tier: 25 req/month. No auth. Cache TTL: 7 days (D&D), 24h (schedules).

**`POST /api/dd/compare`**

Request: `{ "country": "IN", "container_type": "20GP", "days": 30 }`  
Response: `{ "result": { "comparison": [{ "line": "maersk", "free_days": 4 }, ...] } }`  
India-centric — returns empty `{}` for CN, TH, CA, JP.

**`GET /api/vessel-schedule-options?origin=LOCODE&destination=LOCODE&days_ahead=28&limit=50`**

No usable data returned for any current route — CN/CA/JP→TH pairs not covered.

| Output column | Endpoint | Result |
|---|---|---|
| X–AC — D&D free time | `/api/dd/compare` | ❌ empty — India only |
| P–W — Schedule | `/api/vessel-schedule-options` | ❌ empty — routes not covered |

Would return data if India routes (INMAA, IDJKT) are added to `ROUTES`.

---

### Web Scraping — `dd_scraper.py`

Target: standard published D&D tariffs → cols X–AC.  
Method: `requests` first, Playwright fallback. Cache TTL: 30 days (`scrape_cache/dd_std_*.json`).  
**Current status: 0 carriers scraped successfully.**

| Carrier | URL | Context | Result |
|---|---|---|---|
| MAERSK | `https://www.maersk.com/local-information/asia-pacific/thailand` | POD Thailand | D&D table embedded as PNG image — text regex 0 hits |
| MAERSK | `https://www.maersk.com/local-information/north-america/canada` | POL Canada | Not reached (Thailand already failed) |
| MAERSK | `https://www.maersk.com/local-information/asia-pacific/japan` | POL Japan | Not reached |
| OCEAN NETWORK EXPRESS | `https://th.one-line.com/standard-page/detention-and-demurrage-charges` | POD Thailand | D&D table embedded as PNG image — text regex 0 hits |
| OCEAN NETWORK EXPRESS | `https://th.one-line.com/customer-advisory/new-demurrage-and-detention-tariff` | POD Thailand | Fallback; same issue |
| COSCO | `https://elines.coscoshipping.com/ebusiness/demurrageDetentionTariff` | General | JavaScript SPA — static fetch returns empty body |
| EVERGREEN | `https://www.shipmentlink.com/th/` | POD Thailand | JavaScript-rendered — 0 hits |
| EVERGREEN | `https://www.evergreen-line.com/tariff/jsp/TariffAndRates.jsp` | General | Fallback |
| YANG MING | `https://e-solution.yangming.com/LocalSite/Local_News_Info_Rwd_Country.aspx?func=LOCAL_IMP&localver=TH` | POD Thailand | JavaScript form — 0 hits |
| YANG MING | `https://e-solution.yangming.com/LocalSite/Local_News_Info_Rwd_Country.aspx?func=LOCAL_EXP&localver=TH` | POD Thailand | Same |
| YANG MING | `https://www.yangming.com/en/esolution/price_and_tariff/demurrage_and_detention` | General | Fallback |
| WAN HAI LINES | `https://web.wanhai.com/index.jsp?web=whlhke&file_num=67418` | General | DNS resolution failure |

Regex looks for `\b\d{1,3}\s*(calendar\s*)?days?\b` near keywords `demurrage`, `detention`, `free time`, `DEM`, `DET`, `combined free`. Assigns categories `dem` / `det` / `comb` and geo context `th` / `ca` / `jp` / `general`.

| Blocker | Affects |
|---|---|
| D&D table embedded as PNG image in HTML | MAERSK, ONE (confirmed by extracting base64 PNGs from page source) |
| JavaScript SPA — page body empty without JS | COSCO |
| JavaScript-rendered content | EVERGREEN, YANG MING |
| DNS resolution failure | WAN HAI LINES |

Playwright fallback handles JS rendering but cannot read text inside PNG images.

---

### Searates

Web: `https://www.searates.com/logistics-explorer/`  
API: `https://www.searates.com/integrations/api-container-tracking/` — **pending approval**

**Web test** (Dalian → Laem Chabang, FCL 40'HC, June 2026):  
Returned: TBN, SITC  
Missing: DIMERCO, NNR GLOBAL LOGISTICS, KWE, MAERSK (all nominated carriers)

Carriers returned are those with open digital rate distribution on the spot market. Contracted forwarders (DIMERCO, NNR, KWE) do not participate in public spot marketplaces.

**Potential value once API access granted:**
- Cols M/N (New Selling rates) — spot rate as market benchmark, not a direct replacement for contracted quotes
- Schedule data (cols P–W) — coverage for current routes unknown until tested via API

---

### Freightos

Web: `https://ship.freightos.com/`  
API: `https://developers.freightos.com/apis` — **pending approval**

**Web test** (Dalian → Laem Chabang, FCL 40'HC, June 2026):  
Returned: Seabay only  
Missing: all nominated carriers

Weakest coverage of the two evaluated platforms for current trade lanes. API access needed to assess whether coverage improves with programmatic queries.

**Potential value once API access granted:**
- Same as Searates — spot rate benchmark for cols M/N
- Full column coverage assessment requires API testing

---

### Freightify

Web: `https://www.freightify.com`  
API: Unknown — to be assessed at meeting  
**Status: 📅 Meeting booked, awaiting confirmation**

No demo or web test conducted yet. All column coverage and carrier support is unknown pending the meeting.

**Questions to assess at the meeting:**
- Does it return rates for CN/CA/JP → TH lanes?
- Which carriers are on the platform — specifically DIMERCO, NNR, KWE, MAERSK, ONE, EVERGREEN?
- Does it offer contracted rate storage or spot rates only?
- Are D&D free time days available via API?
- Are vessel schedule details (transit days, transshipment port, ETD/ETA) available?
- What is API pricing / quota?

---

### Xeneta

Web: `https://www.xeneta.com`
API Docs: `https://help.xeneta.com/reference/api`
Auth: `X-Auth` header. Base URL: `https://api.xeneta.com/v3.0`. Max 31-day date range per request.
**Status: 🔍 Research only — no API access obtained**

Endpoints researched (not yet integrated):

**`GET /ocean/market-rates`** → cols K/L  
Returns `low` / `median` / `high` benchmarks (USD/container) for a trade lane + date range. Covers all current routes.

**`GET /ocean/carrier-spread`** → cols M/N  
Returns carrier-specific `mean` rate. 10 carriers available — config carriers confirmed: MAERSK (`maersk_line`), ONE (`ocean_network_express`). Config carriers not available: EVERGREEN, WAN HAI LINES, COSCO, YANG MING, DIMERCO, NNR, KWE, OOCL, SITC, NYK LINE.

**`GET /ocean/schedule-reliability`** → col AE  
Returns `reliability_percent` + `average_late_arrivals_in_days`. Config carriers confirmed: MAERSK, ONE, YANG MING (`yang_ming_lines`). Not confirmed: EVERGREEN, WAN HAI LINES, COSCO.

---

### Cargorates.ai

Web: Unknown — platform cannot be found via public internet search
API: Unknown
**Status: 🔍 Research only — name only, no details available**

No demo, web test, or API documentation reviewed. All column coverage and carrier support unknown.

---

## 6. Reference Links

| Platform | Link |
|---|---|
| FreightPulse | `https://freightpulsehq.com` |
| GoComet Port Lookup | `https://library.gocomet.com/api/v1/ports` |
| GoComet Vessel Schedules | `https://tracking.gocomet.com/api/v1/public/vessel-schedules` |
| ShippingRates.org | `https://shippingrates.org` |
| ONE Thailand D&D | `https://th.one-line.com/standard-page/detention-and-demurrage-charges` |
| Maersk Thailand Local Info | `https://www.maersk.com/local-information/asia-pacific/thailand` |
| COSCO D&D Tariff | `https://elines.coscoshipping.com/ebusiness/demurrageDetentionTariff` |
| Evergreen ShipmentLink TH | `https://www.shipmentlink.com/th/` |
| Yang Ming D&D Tariff | `https://www.yangming.com/en/esolution/price_and_tariff/demurrage_and_detention` |
| Searates Web | `https://www.searates.com/logistics-explorer/` |
| Searates API | `https://www.searates.com/integrations/api-container-tracking/` |
| Freightos Web | `https://ship.freightos.com/` |
| Freightos API Docs | `https://developers.freightos.com/apis` |
| Freightify | `https://www.freightify.com` |
| Xeneta | `https://www.xeneta.com` |
| Xeneta API Docs | `https://help.xeneta.com/reference/api` |
| Cargorates.ai | Unknown — not found online |
