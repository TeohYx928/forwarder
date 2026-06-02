# Data Platform Coverage — Freight Summary Generator

**Routes:** Dalian / Nansha / Shanghai (CN) -> Laemchabang (TH) · Vancouver (CA) -> Laemchabang (TH) · Tokyo (JP) -> Laemchabang (TH)

**Last updated:** 2026-06-02 (harness layer + cache management added; Freightos PIC no-show 2 Jun 2026; Portcast follow-up date 3 Jun 2026 2pm pending confirmation)

**Previous snapshot:** `docs/platform_coverage_0529.md`

---

## Changes since 2026-05-29

### Engineering changes (no new data sources)

**Harness layer added (`fowarder/harness/`)** — uniform contract over all sources.

All sources now implement the `FreightSource` Protocol (`base.py`). The runner
(`runner.py`) calls `collect(routes)` and returns a nested cell map
`{ route_key: { carrier: { col_letter: value } } }`. Generators (`excel_gen`,
`json_gen`) consume this map and no longer import any source client directly.
Adapters (`adapters.py`) wrap existing `*/client.py` files non-invasively.
Registry (`registry.py`) is the single registration point — adding a source is one
line.

| adapter | status | target cols |
|---|---|---|
| `GoCometSource` | ACTIVE | P Q R S T U W |
| `FreightPulseSource` | ACTIVE | AD AE + Row 1 (via `market_indices()`) |
| `DDScraperSource` | STUB — skipped | X Y Z AA AB AC |

Replay mode (`collect(replay=True)`): GoComet returns cached data only; FreightPulse
skipped. Zero network egress, zero quota burn. `tests/test_harness.py` asserts this.

**Cache management flags added to `main.py`:**

| flag | effect |
|---|---|
| `--cache-status` | list all `cache/scrape/` files: kind, age, TTL, fresh/stale/corrupt |
| `--clear-cache [schedules\|ports\|all]` | delete cache files; warns on schedules/all (quota cost) |

`cache/sr/` confirmed orphaned (ShippingRates.org removed 2026-05-29). All files under
it are dead — no code reads them.

### Platform status changes

No new platforms integrated since 2026-05-29. Searates meeting is the next action.

---

## 1. Overview

### Active — integrated and producing data

| Platform | Purpose | Harness adapter |
|---|---|---|
| FreightPulse API | Market intelligence — port congestion, carrier performance, disruption alerts, freight indices | `FreightPulseSource` |
| GoComet Public API | Vessel schedules — transit days, frequency, transshipment ports, ETD/ETA days | `GoCometSource` |

### Tried — integrated but removed (yielded no data)

| Platform | Reason removed |
|---|---|
| ShippingRates.org API | India-centric — returns `{}` for CN, TH, CA, JP on all endpoints |
| D&D web scraper | All carrier sites block text extraction (PNG images / JS SPAs / DNS failure) |

See `docs/adr/0001-remove-shippingrates-and-dd-webscraper.md` for full details.
`cache/sr/` files orphaned — safe to delete.

### Pending — access request / demo not yet completed

| Platform | Purpose | Status |
|---|---|---|
| Searates | Spot freight rates; D&D coverage TBD | **Meeting 4 Jun 2026 2pm MYT** |
| Freightos | Spot freight rate comparison | Meeting 2 Jun 2026 2pm — PIC no-show; to reschedule |
| Freightify | Freight rate platform — scope TBD; D&D candidate | Demo meeting booked; awaiting confirmation |
| Portcast | AI-powered vessel schedule predictions + port intelligence | Follow-up reply received — date proposed 3 Jun 2026 2pm, awaiting confirmation |
| Xeneta | Rate benchmarks + schedule reliability | Contacted — waiting for API approval |
| Cargorates.ai | Freight rate platform — scope unknown | Contacted — waiting for API approval |

---

## 2. Current Access Status

| Platform | Type | Auth | Quota | Status |
|---|---|---|---|---|
| FreightPulse | REST API | `X-API-Key` header | No limit observed | Active |
| GoComet | Public REST API | None | 3 searches/month (free tier) | Active |
| ShippingRates.org | REST API | None | 25 req/month (free tier) | Removed — India-only, no data for current routes |
| D&D web scraper | HTTP + Playwright | None | No limit | Removed — all carriers block text extraction |
| Searates | Web UI tested; API not yet integrated | API key (pending) | Unknown | Meeting 4 Jun 2026 2pm MYT |
| Freightos | Web UI tested; API not yet integrated | API key (pending) | Unknown | Meeting 2 Jun 2026 2pm — PIC no-show; to reschedule |
| Freightify | Not yet accessed | Unknown | Unknown | Demo booked — awaiting confirmation |
| Portcast | Not yet accessed | Unknown | Unknown | Follow-up reply received — date proposed 3 Jun 2026 2pm, awaiting confirmation |
| Xeneta | REST API | `X-Auth` header | Unknown | Waiting for API approval |
| Cargorates.ai | Unknown | Unknown | Unknown | Waiting for API approval |

---

## 3. Column Coverage Matrix

Legend: Auto-filled · Partial/estimated · Blank (no data) · — Not applicable

| Col | Name | Status | FreightPulse | GoComet | Searates | Freightos | Freightify | Portcast | Xeneta | Cargorates.ai |
|---|---|---|---|---|---|---|---|---|---|---|
| A | Port Of Loading | Auto | — | — | — | — | — | — | — | — |
| B | Port Of Discharge | Auto | — | — | — | — | — | — | — | — |
| C | Shipping Calendar Control | Blank | — | — | — | — | — | — | — | — |
| D | WisE Shipping Route ID | Blank | — | — | — | — | — | — | — | — |
| E | WisE Shipping Route Desc | Blank | — | — | — | — | — | — | — | — |
| F | Forecast for 6 Months | Blank | — | — | — | — | — | — | — | — |
| G | Port Of Loading (Ref) | Auto | — | — | — | — | — | — | — | — |
| H | Port Of Discharge (Ref) | Auto | — | — | — | — | — | — | — | — |
| I | Carriers | Auto | — | — | — | — | — | — | — | — |
| J | Final Nominated Carrier | Blank | — | — | — | — | — | — | — | — |
| K | Current Selling (20ft) | Blank | — | — | not tested | not tested | unknown | — | unknown | unknown |
| L | Current Selling (40ft) | Blank | — | — | not tested | not tested | unknown | — | unknown | unknown |
| M | New Selling (20ft) | Blank | — | — | not tested | not tested | unknown | — | — | unknown |
| N | New Selling (40ft) | Blank | — | — | not tested | not tested | unknown | — | — | unknown |
| O | Freight Condition | Blank | — | — | — | — | unknown | — | — | unknown |
| P | Transit Day | Auto | — | Auto | not tested | not tested | unknown | unknown | No | unknown |
| Q | Frequency Weekly | Auto | — | Auto | not tested | not tested | unknown | unknown | No | unknown |
| R | Transshipment Port | Auto | — | Auto | not tested | not tested | unknown | unknown | No | unknown |
| S | Vessel / Provider | Partial | — | Partial | not tested | not tested | unknown | unknown | No | unknown |
| T | CY Closed | Partial | — | Partial | not tested | not tested | unknown | unknown | No | unknown |
| U | Day of ETD from POL | Auto | — | Auto | not tested | not tested | unknown | unknown | No | unknown |
| V | Start Depart from POL | Auto | — | — | — | — | — | — | — | — |
| W | Duration POD to Inland | Auto | — | Auto | not tested | not tested | unknown | unknown | No | unknown |
| X | Demurrage (POL) | Blank | — | — | not tested | not tested | unknown | — | No | unknown |
| Y | Detention (POL) | Blank | — | — | not tested | not tested | unknown | — | No | unknown |
| Z | Combined DEM+DET (POL) | Blank | — | — | not tested | not tested | unknown | — | No | unknown |
| AA | Demurrage (POD) | Blank | — | — | not tested | not tested | unknown | — | No | unknown |
| AB | Detention (POD) | Blank | — | — | not tested | not tested | unknown | — | No | unknown |
| AC | Combined DEM+DET (POD) | Blank | — | — | not tested | not tested | unknown | — | No | unknown |
| AD | Remarks | Auto | Auto | — | — | — | — | unknown | — | unknown |
| AE | TTAP Comment | Partial | Partial | — | — | — | — | — | — | unknown |
| AF | Importer Comment | Blank | — | — | — | — | — | — | — | — |
| AG | Exporter Comment | Blank | — | — | — | — | — | — | — | — |

**Summary:**

| Status | Count | Columns |
|---|---|---|
| Auto-filled | 12 | A, B, G, H, I, P, Q, R, U, V, W, AD |
| Partial / estimated | 3 | S (vessel sometimes missing), T (CY cutoff estimated ETD-2), AE (forwarders blank) |
| Blank — no active source | 18 | C, D, E, F, J, K, L, M, N, O, X, Y, Z, AA, AB, AC, AF, AG |

**Notes:**
- Cols K-N (selling rates): Searates/Freightos/Xeneta API pending. Xeneta provides market benchmark (K/L) and carrier-spread (M/N) for MAERSK and ONE only.
- Cols X-AC (D&D): all sources removed or pending. Blank until Searates/Freightify/Xeneta assessed.
- Col AE (TTAP Comment): FreightPulse only. Forwarders (DIMERCO/NNR/KWE) and lines (OOCL/SITC/NYK) blank — no SCAC mapping.
- Portcast cols P-W and AD: potential coverage — to be assessed at demo.
- V always `0` — hardcoded reference, not a data gap.

---

## 4. Full Carrier x Source Matrix

| Carrier | Route(s) | GoComet | FreightPulse | Searates (rates) | Freightos (rates) | Freightify | Portcast | Xeneta | Cargorates.ai |
|---|---|---|---|---|---|---|---|---|---|
| DIMERCO | CN->TH | No (forwarder) | No (forwarder) | No (forwarder) | No (forwarder) | unknown | unknown | No (forwarder) | unknown |
| NNR GLOBAL LOGISTICS | CN->TH | No (forwarder) | No (forwarder) | No (forwarder) | No (forwarder) | unknown | unknown | No (forwarder) | unknown |
| KWE | CN->TH | No (forwarder) | No (forwarder) | No (forwarder) | No (forwarder) | unknown | unknown | No (forwarder) | unknown |
| SITC CONTAINER LINES | CN->TH | No | No | Yes (web test) | No | unknown | unknown | No | unknown |
| MAERSK | All 5 routes | Yes (all routes) | Yes | No | No | unknown | unknown | Yes (maersk_line) | unknown |
| OOCL | CN->TH | No | No | No | No | unknown | unknown | No | unknown |
| OCEAN NETWORK EXPRESS | CA, JP->TH | Yes (CA) / No (JP) | Yes | No | No | unknown | unknown | Yes (ocean_network_express) | unknown |
| EVERGREEN | CA, JP->TH | Yes (CA+JP) | Yes | No | No | unknown | unknown | No | unknown |
| WAN HAI LINES | CA, JP->TH | No | Yes | No | No | unknown | unknown | No | unknown |
| COSCO | CA, JP->TH | No | Yes | No | No | unknown | unknown | No | unknown |
| YANG MING | CA->TH | No | Yes | No | No | unknown | unknown | Yes (yang_ming_lines) | unknown |
| NYK LINE | JP->TH | No | No | No | No | unknown | unknown | No | unknown |

---

## 5. Platform Details

---

### FreightPulse API

Base URL: `https://freightpulsehq.com`
Auth: `X-API-Key` header (set via `FP_API_KEY` env var). Called every run (no cache).

Harness adapter: `FreightPulseSource` — global prefetch (`prefetch()` calls `fetch_fp_all()`
once per run), then `cells()` per carrier from prefetched data.

**`GET /api/v1/port-congestion`**
Response fields used: `data.data.ports[]` -> `port_code`, `port`, `congestion_level`, `avg_wait_time_hours`, `trend`
Used to build col AD Remarks for POL and POD.

**`GET /api/v1/carriers`**
Response fields used: `data.data.ocean[]` -> `code` (SCAC), `name`, `on_time_performance`, `reliability_score`, `avg_transit_delay_hours`, `customer_rating`
Used to build col AE TTAP Comment.

**`GET /api/v1/disruptions`**
Response fields used: `data.data.alerts[]` -> `severity`, `title`, `affected_regions[]`, `impact.transit_delay_days`
Filtered to Asia / Southeast Asia / South Asia / Asia-Pacific. Used in col AD Remarks.

**`GET /api/v1/freight-rates?mode=ocean`**
Response fields used: `data.data.ocean.indices` -> `fbx_global`, `fbx_change_week`, `scfi`, `wci`
Used in Row 1 market index banner only (via `market_indices()`, not in cell map).

| Output column | Endpoint | Fields used |
|---|---|---|
| AD — Remarks | `/api/v1/port-congestion` + `/api/v1/disruptions` | congestion_level, avg_wait_time_hours, trend; severity, title, transit_delay_days |
| AE — TTAP Comment | `/api/v1/carriers` | on_time_performance, reliability_score, avg_transit_delay_hours, customer_rating |
| Row 1 — Market index | `/api/v1/freight-rates` | fbx_global, fbx_change_week, scfi, wci |

SCAC codes configured: MAEU (MAERSK), ONEY (ONE), EGLV (EVERGREEN), WHLC (WAN HAI), COSU (COSCO), YMLU (YANG MING).
Forwarders DIMERCO/NNR/KWE and lines OOCL/SITC/NYK have no SCAC mapping — col AE blank for these.

---

### GoComet Public API

No auth. Free tier: **3 searches/month**. Cache TTL: 30 days (`cache/scrape/sched_*.json`).

Harness adapter: `GoCometSource` — per-route `fetch_route()` calls
`scrape_schedule_for_route()`, then `cells()` calls `get_schedule_for_carrier()` per carrier.
Replay mode: checks `sched_<POL>_<POD>.json` exists before calling network; returns `{}` if no cache.

Cache management (via `main.py`):
- `--cache-status` — shows all `cache/scrape/` files, age, TTL, fresh/stale
- `--clear-cache schedules` — deletes `sched_*.json` (warns: costs 1 search/route next run)
- `--clear-cache ports` — deletes `port_uuid_*.json` (free; UUID lookup not rate-limited)
- `--clear-cache all` — deletes everything in `cache/scrape/`

**`GET https://library.gocomet.com/api/v1/ports?search_query[keyword]=<name>`**
Resolves port name -> internal UUID. Cache TTL: 90 days (`cache/scrape/port_uuid_<LOCODE>.json`).
Prefers port where `code` matches LOCODE exactly (prevents Shanghai -> Pudong mismatch).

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
CY cutoff = ETD - 2 days — GoComet free tier does not expose actual cutoff dates.
JPTYO->THLCH returns 422 (no GoComet data for this pair) — handled gracefully as `{}`, cached to avoid retrying.

Data freshness note: schedule cache is 30 days old at maximum. Sailings announced or updated
after the cache write date are invisible until the next forced refresh.

| Output column | Endpoint | Fields used |
|---|---|---|
| P — Transit Day | vessel-schedules | `transit` or `(eta - etd).days` |
| Q — Frequency Weekly | vessel-schedules | count of sailings in 56-day window |
| R — Transshipment Port | vessel-schedules | `leg[:-1][].pod.name` joined with ` / ` |
| S — Vessel/Provider | vessel-schedules | `leg[0].vessel_name` |
| T — CY Closed | vessel-schedules | `etd - 2 days` (estimated) |
| U — Day of ETD from POL | vessel-schedules | `etd` -> day of week |
| V — Start Depart POL | — | Hardcoded `0` |
| W — Duration POD to inland | vessel-schedules | `eta` -> day of week |

---

### ShippingRates.org API — REMOVED

**Removed 2026-05-29.** India-centric — returns `{}` for all current route countries.
`cache/sr/` contains orphaned files from this integration — safe to delete.
See `docs/adr/0001-remove-shippingrates-and-dd-webscraper.md`.

---

### D&D Web Scraper — REMOVED

**Removed 2026-05-29.** All carrier sites block text extraction.

| Carrier | Blocker |
|---|---|
| MAERSK, ONE | D&D table embedded as PNG image |
| COSCO | JavaScript SPA — empty without JS |
| EVERGREEN, YANG MING | JavaScript-rendered content |
| WAN HAI LINES | DNS resolution failure |

See `docs/adr/0001-remove-shippingrates-and-dd-webscraper.md`.

---

### Searates — MEETING 4 JUN 2026 2PM MYT

Web: `https://www.searates.com/logistics-explorer/`
API: `https://www.searates.com/integrations/api-container-tracking/`

**Web test** (Dalian -> Laem Chabang, FCL 40'HC, June 2026):
Returned: TBN, SITC. Missing: DIMERCO, NNR, KWE, MAERSK.
Contracted forwarders do not participate in public spot marketplaces.

**Questions to assess at meeting:**
- Spot rate coverage for CN/CA/JP -> TH (cols M/N)?
- D&D free-time data available via API (cols X-AC)?
- Schedule data coverage and carrier match for our routes?
- API pricing, quota, and integration timeline?

To integrate: implement `fowarder/searates/client.py`, add `SearatesSource` adapter in
`fowarder/harness/adapters.py`, register in `fowarder/harness/registry.py`.

---

### Freightos — PIC NO-SHOW 2 JUN 2026, TO RESCHEDULE

Web: `https://ship.freightos.com/`
API Docs: `https://developers.freightos.com/apis`

Meeting scheduled 2 Jun 2026 2pm — PIC did not attend. To reschedule.

**Web test** (Dalian -> Laem Chabang, FCL 40'HC, June 2026):
Returned: Seabay only — none of our carriers present. Weakest coverage of evaluated spot platforms.

Potential value: spot rate benchmark for cols M/N once API access granted.

---

### Freightify — PENDING DEMO

Web: `https://www.freightify.com`
Note: "Freightify" here is an external vendor, distinct from this repository.

D&D candidate (cols X-AC) — coverage unknown until demo.

**Questions to assess at demo:**
- Rates for CN/CA/JP -> TH lanes? Which carriers?
- D&D free-time data (cols X-AC)?
- Contracted rate storage or spot only?
- Vessel schedule details (cols P-W)?
- API pricing and quota?

---

### Portcast — FOLLOW-UP REPLY RECEIVED, DATE 3 JUN 2026 2PM AWAITING CONFIRMATION

Web: `https://www.portcast.io/`

Follow-up reply received. Proposed date: 3 Jun 2026 2pm — awaiting confirmation.

AI-powered vessel schedule predictions and port intelligence. Potential overlap with
GoComet (cols P-W) and FreightPulse (col AD). Could complement or replace GoComet
(no 3-searches/month limit constraint).

**Questions to assess at demo:**
- CN/CA/JP -> TH lane coverage and configured carriers?
- Predictive vs real-time — how far ahead?
- Port congestion predictions vs FreightPulse?
- API pricing and quota?

---

### Xeneta — WAITING FOR API APPROVAL

Web: `https://www.xeneta.com`
API: `https://api.xeneta.com/v3.0` (auth: `X-Auth` header, max 31-day date range per request)

**`GET /ocean/market-rates`** -> cols K/L
Market benchmarks (low/median/high, USD/container). Covers all current routes.

**`GET /ocean/carrier-spread`** -> cols M/N
Carrier-specific mean rate. Confirmed carriers: MAERSK (`maersk_line`), ONE (`ocean_network_express`).
Not available: EVERGREEN, WAN HAI, COSCO, YANG MING, forwarders, OOCL, SITC, NYK.

**`GET /ocean/schedule-reliability`** -> col AE supplement
`reliability_percent` + `average_late_arrivals_in_days`. Confirmed: MAERSK, ONE, YANG MING.

---

### Cargorates.ai — WAITING FOR API APPROVAL

**Status:** Contacted — waiting for API approval. No demo or web test conducted. Coverage unknown.

---

## 6. Reference Links

| Platform | Link |
|---|---|
| FreightPulse | `https://freightpulsehq.com` |
| GoComet Port Lookup | `https://library.gocomet.com/api/v1/ports` |
| GoComet Vessel Schedules | `https://tracking.gocomet.com/api/v1/public/vessel-schedules` |
| Searates Web | `https://www.searates.com/logistics-explorer/` |
| Searates API | `https://www.searates.com/integrations/api-container-tracking/` |
| Freightos Web | `https://ship.freightos.com/` |
| Freightos API Docs | `https://developers.freightos.com/apis` |
| Freightify | `https://www.freightify.com` |
| Portcast | `https://www.portcast.io/` |
| Xeneta | `https://www.xeneta.com` |
| Xeneta API Docs | `https://help.xeneta.com/reference/api` |
| Cargorates.ai | `https://www.cargorates.ai/` |
| ShippingRates.org (removed) | `https://shippingrates.org` |
