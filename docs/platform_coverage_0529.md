# Data Platform Coverage — Freight Summary Generator

**Routes:** Dalian / Nansha / Shanghai (CN) -> Laemchabang (TH) · Vancouver (CA) -> Laemchabang (TH) · Tokyo (JP) -> Laemchabang (TH)

**Last updated:** 2026-05-29 (status update: Searates, Portcast, Xeneta, Cargorates.ai)

> **Superseded by `docs/platform_coverage_0602.md`** — see that file for current state.
> This snapshot preserved for reference. Changes made after 2026-05-29:
>
> - Harness layer added (`fowarder/harness/`) — uniform `FreightSource` Protocol contract
>   over all sources; `collect()` runner returns cell map `{route: {carrier: {col: value}}}`;
>   `excel_gen` + `json_gen` + `main.py` no longer import any source client directly.
> - `DDScraperSource` stub registered (cols X-AC, STUB status — skipped by runner).
> - Replay mode added: `collect(replay=True)` — zero network, reads GoComet cache only.
> - Cache management flags: `main.py --cache-status` and `--clear-cache [schedules|ports|all]`.
> - `cache/sr/` confirmed orphaned (ShippingRates.org removed 2026-05-29; all files dead).
> - No new data sources integrated. Searates meeting 4 Jun 2026 2pm MYT is next action.
> - Freightos: meeting 2 Jun 2026 2pm — PIC no-show; to reschedule.
> - Portcast: follow-up reply received; date proposed 3 Jun 2026 2pm, awaiting confirmation.

---

## 1. Overview

### Active — integrated and producing data

| Platform | Purpose |
|---|---|
| FreightPulse API | Market intelligence — port congestion, carrier performance, disruption alerts, freight indices |
| GoComet Public API | Vessel schedules — transit days, frequency, transshipment ports, ETD/ETA days |

### Tried — integrated but removed (yielded no data)

| Platform | Reason removed |
|---|---|
| ShippingRates.org API | India-centric — returns `{}` for CN, TH, CA, JP on all endpoints |
| D&D web scraper | All carrier sites block text extraction (PNG images / JS SPAs / DNS failure) |

See `docs/adr/0001-remove-shippingrates-and-dd-webscraper.md` for full details.

### Pending — access request / demo not yet completed

| Platform | Purpose | Status |
|---|---|---|
| Searates | Spot freight rate comparison | Meeting scheduled 4 Jun 2026 2pm MYT |
| Freightos | Spot freight rate comparison | Web UI tested; API approval pending |
| Freightify | Freight rate platform — scope TBD | Demo meeting booked; awaiting confirmation |
| Portcast | AI-powered vessel schedule predictions + port intelligence | Replied — pending their internal confirmation |
| Xeneta | Rate benchmarks + schedule reliability | Contacted — waiting for API approval |
| Cargorates.ai | Freight rate platform — scope unknown | Contacted — waiting for API approval |

Searates and Freightos were tested via web UI against the Dalian -> Laem Chabang lane. Neither returned nominated carriers. Both are candidates for spot rate benchmarking once API access is granted — not replacements for contracted rates. Searates meeting booked 4 Jun 2026 2pm MYT. Freightify has not yet been demoed; column coverage and carrier support unknown pending the meeting. Portcast replied to access request — pending their internal confirmation before granting API access. Portcast offers AI-predicted ETD/ETA and port congestion intelligence — potential overlap with GoComet (cols P-W) and FreightPulse (col AD). Xeneta and Cargorates.ai have been contacted — both waiting for API approval.

---

## 2. Current Access Status

| Platform | Type | Auth | Quota | Status |
|---|---|---|---|---|
| FreightPulse | REST API | `X-API-Key` header | No limit observed | ✅ Active |
| GoComet | Public REST API | None | 3 searches/month (free tier) | ✅ Active |
| ShippingRates.org | REST API | None | 25 req/month (free tier) | ❌ Removed — India-only, no data for current routes |
| D&D web scraper | HTTP requests + Playwright | None | No limit | ❌ Removed — all carriers block text extraction |
| Searates | Web UI tested; API not yet integrated | API key (pending) | Unknown | 📅 Meeting 4 Jun 2026 2pm MYT |
| Freightos | Web UI tested; API not yet integrated | API key (pending) | Unknown | ⏳ Pending API approval |
| Freightify | Not yet accessed | Unknown | Unknown | 📅 Demo booked — awaiting confirmation |
| Portcast | Not yet accessed | Unknown | Unknown | 📬 Replied — pending internal confirmation |
| Xeneta | REST API | `X-Auth` header | Unknown | ⏳ Waiting for API approval |
| Cargorates.ai | Unknown | Unknown | Unknown | ⏳ Waiting for API approval |

---

## 3. Column Coverage Matrix

Legend: ✅ Auto-filled · ⚠️ Partial/estimated · ❌ Blank (no data) · — Not applicable

| Col | Name | Status | FreightPulse | GoComet | Searates | Freightos | Freightify | Portcast | Xeneta | Cargorates.ai |
|---|---|---|---|---|---|---|---|---|---|---|
| A | Port Of Loading | ✅ | — | — | — | — | — | — | — | — |
| B | Port Of Discharge | ✅ | — | — | — | — | — | — | — | — |
| C | Shipping Calendar Control | ❌ | — | — | — | — | — | — | — | — |
| D | WisE Shipping Route ID | ❌ | — | — | — | — | — | — | — | — |
| E | WisE Shipping Route Desc | ❌ | — | — | — | — | — | — | — | — |
| F | Forecast for 6 Months | ❌ | — | — | — | — | — | — | — | — |
| G | Port Of Loading (Ref) | ✅ | — | — | — | — | — | — | — | — |
| H | Port Of Discharge (Ref) | ✅ | — | — | — | — | — | — | — | — |
| I | Carriers | ✅ | — | — | — | — | — | — | — | — |
| J | Final Nominated Carrier | ❌ | — | — | — | — | — | — | — | — |
| K | Current Selling (20ft) | ❌ | — | — | ❌ not tested | ❌ not tested | ❓ unknown | — | ❓ unknown | ❓ unknown |
| L | Current Selling (40ft) | ❌ | — | — | ❌ not tested | ❌ not tested | ❓ unknown | — | ❓ unknown | ❓ unknown |
| M | New Selling (20ft) | ❌ | — | — | ❌ not tested | ❌ not tested | ❓ unknown | — | — | ❓ unknown |
| N | New Selling (40ft) | ❌ | — | — | ❌ not tested | ❌ not tested | ❓ unknown | — | — | ❓ unknown |
| O | Freight Condition | ❌ | — | — | — | — | ❓ unknown | — | — | ❓ unknown |
| P | Transit Day | ✅ | — | ✅ | ❌ not tested | ❌ not tested | ❓ unknown | ❓ unknown | ❌ | ❓ unknown |
| Q | Frequency Weekly | ✅ | — | ✅ | ❌ not tested | ❌ not tested | ❓ unknown | ❓ unknown | ❌ | ❓ unknown |
| R | Transshipment Port | ✅ | — | ✅ | ❌ not tested | ❌ not tested | ❓ unknown | ❓ unknown | ❌ | ❓ unknown |
| S | Vessel / Provider | ⚠️ | — | ⚠️ | ❌ not tested | ❌ not tested | ❓ unknown | ❓ unknown | ❌ | ❓ unknown |
| T | CY Closed | ⚠️ | — | ⚠️ | ❌ not tested | ❌ not tested | ❓ unknown | ❓ unknown | ❌ | ❓ unknown |
| U | Day of ETD from POL | ✅ | — | ✅ | ❌ not tested | ❌ not tested | ❓ unknown | ❓ unknown | ❌ | ❓ unknown |
| V | Start Depart from POL | ✅ | — | — | — | — | — | — | — | — |
| W | Duration POD to Inland | ✅ | — | ✅ | ❌ not tested | ❌ not tested | ❓ unknown | ❓ unknown | ❌ | ❓ unknown |
| X | Demurrage (POL) | ❌ | — | — | ❌ not tested | ❌ not tested | ❓ unknown | — | ❌ | ❓ unknown |
| Y | Detention (POL) | ❌ | — | — | ❌ not tested | ❌ not tested | ❓ unknown | — | ❌ | ❓ unknown |
| Z | Combined DEM+DET (POL) | ❌ | — | — | ❌ not tested | ❌ not tested | ❓ unknown | — | ❌ | ❓ unknown |
| AA | Demurrage (POD) | ❌ | — | — | ❌ not tested | ❌ not tested | ❓ unknown | — | ❌ | ❓ unknown |
| AB | Detention (POD) | ❌ | — | — | ❌ not tested | ❌ not tested | ❓ unknown | — | ❌ | ❓ unknown |
| AC | Combined DEM+DET (POD) | ❌ | — | — | ❌ not tested | ❌ not tested | ❓ unknown | — | ❌ | ❓ unknown |
| AD | Remarks | ✅ | ✅ | — | — | — | — | ❓ unknown | — | ❓ unknown |
| AE | TTAP Comment | ⚠️ | ⚠️ | — | — | — | — | — | - | ❓ unknown |
| AF | Importer Comment | ❌ | — | — | — | — | — | — | — | — |
| AG | Exporter Comment | ❌ | — | — | — | — | — | — | — | — |

**Summary:**

| Status | Count | Columns |
|---|---|---|
| ✅ Auto-filled | 11 | A, B, G, H, I, P, Q, R, U, V, W, AD |
| ⚠️ Partial / estimated | 3 | S (vessel sometimes missing), T (CY cutoff estimated), AE (forwarders blank) |
| ❌ Blank — no active source covers it | 19 | C, D, E, F, J, K, L, M, N, O, X, Y, Z, AA, AB, AC, AF, AG |

**Notes:**
- Cols K-N (selling rates): Searates/Freightos API pending. Xeneta provides market benchmark (K/L) and carrier-spread (M/N) for MAERSK and ONE only.
- Cols X-AC (D&D): ShippingRates.org removed (India-only). Web scraper removed (blocked). Data now from JSON files only.
- Col AE (TTAP Comment): Xeneta provides `schedule_reliability` % + avg late arrivals for MAERSK, ONE, YANG MING.
- Portcast cols P-W and AD: potential coverage — to be assessed at demo.
- V always `0` — hardcoded reference, not a data gap.

---

## 4. Full Carrier x Source Matrix

| Carrier | Route(s) | GoComet | FreightPulse | Searates (rates) | Freightos (rates) | Freightify | Portcast | Xeneta | Cargorates.ai |
|---|---|---|---|---|---|---|---|---|---|
| DIMERCO | CN->TH | ❌ forwarder | ❌ forwarder | ❌ not returned | ❌ not returned | ❓ unknown | ❓ unknown | ❌ forwarder | ❓ unknown |
| NNR GLOBAL LOGISTICS | CN->TH | ❌ forwarder | ❌ forwarder | ❌ not returned | ❌ not returned | ❓ unknown | ❓ unknown | ❌ forwarder | ❓ unknown |
| KWE | CN->TH | ❌ forwarder | ❌ forwarder | ❌ not returned | ❌ not returned | ❓ unknown | ❓ unknown | ❌ forwarder | ❓ unknown |
| SITC CONTAINER LINES | CN->TH | ❌ not in GoComet | ❌ not in FP | ✅ returned (web test) | ❌ not returned | ❓ unknown | ❓ unknown | ❌ not in Xeneta | ❓ unknown |
| MAERSK | All 5 | ✅ all routes | ✅ | ❌ not returned | ❌ not returned | ❓ unknown | ❓ unknown | ✅ maersk_line | ❓ unknown |
| OOCL | CN->TH | ❌ not in GoComet | ❌ not in FP | ❌ not returned | ❌ not returned | ❓ unknown | ❓ unknown | ❌ not in Xeneta | ❓ unknown |
| OCEAN NETWORK EXPRESS | CA, JP->TH | ✅ CA · ❌ JP | ✅ | ❌ not returned | ❌ not returned | ❓ unknown | ❓ unknown | ✅ ocean_network_express | ❓ unknown |
| EVERGREEN | CA, JP->TH | ✅ CA · ✅ JP | ✅ | ❌ not returned | ❌ not returned | ❓ unknown | ❓ unknown | ❌ not in carrier-spread | ❓ unknown |
| WAN HAI LINES | CA, JP->TH | ❌ not in GoComet | ✅ | ❌ not returned | ❌ not returned | ❓ unknown | ❓ unknown | ❌ not in Xeneta | ❓ unknown |
| COSCO | CA, JP->TH | ❌ not in GoComet | ✅ | ❌ not returned | ❌ not returned | ❓ unknown | ❓ unknown | ❌ not in Xeneta | ❓ unknown |
| YANG MING | CA->TH | ❌ not in GoComet | ✅ | ❌ not returned | ❌ not returned | ❓ unknown | ❓ unknown | ✅ yang_ming_lines | ❓ unknown |
| NYK LINE | JP->TH | ❌ not in GoComet | ❌ not in FP | ❌ not returned | ❌ not returned | ❓ unknown | ❓ unknown | ❌ not in Xeneta |❓ unknown |

**Searates/Freightos web test** (Dalian -> Laem Chabang, FCL 40'HC, June 2026):
- Searates returned: TBN, SITC — SITC is a config carrier but has no contracted rate; all nominated carriers missing
- Freightos returned: Seabay only — none of our carriers present
- Both platforms surface **spot market rates from carriers with open digital distribution** — contracted forwarders (DIMERCO, NNR, KWE) do not participate in spot marketplaces

---

## 5. Platform Details

---

### FreightPulse API

Base URL: `https://freightpulsehq.com`
Auth: `X-API-Key` header (set via `FP_API_KEY` env var). Called every run.

**`GET /api/v1/port-congestion`**

Response fields used: `data.data.ports[]` -> `port_code`, `port`, `congestion_level`, `avg_wait_time_hours`, `trend`
Keyed by UN/LOCODE. Used to build col AD Remarks for POL and POD.

**`GET /api/v1/carriers`**

Response fields used: `data.data.ocean[]` -> `code` (SCAC), `name`, `on_time_performance`, `reliability_score`, `avg_transit_delay_hours`, `customer_rating`
Keyed by SCAC (e.g. `MAEU`, `ONEY`, `EGLV`). Used to build col AE TTAP Comment.

**`GET /api/v1/disruptions`**

Response fields used: `data.data.alerts[]` -> `severity`, `title`, `affected_regions[]`, `impact.transit_delay_days`
Filtered to Asia / Southeast Asia / South Asia / Asia-Pacific. Used in col AD Remarks.

**`GET /api/v1/freight-rates?mode=ocean`**

Response fields used: `data.data.ocean.indices` -> `fbx_global`, `fbx_change_week`, `scfi`, `wci`
Used in Row 1 market index banner only.

| Output column | Endpoint | Fields used |
|---|---|---|
| AD — Remarks | `/api/v1/port-congestion` + `/api/v1/disruptions` | congestion_level, avg_wait_time_hours, trend; severity, title, transit_delay_days |
| AE — TTAP Comment | `/api/v1/carriers` | on_time_performance, reliability_score, avg_transit_delay_hours, customer_rating |
| Row 1 — Market index | `/api/v1/freight-rates` | fbx_global, fbx_change_week, scfi, wci |

SCAC codes configured: MAEU (MAERSK), ONEY (ONE), EGLV (EVERGREEN), WHLC (WAN HAI), COSU (COSCO), YMLU (YANG MING). Forwarders DIMERCO/NNR/KWE and lines OOCL/SITC/NYK have no SCAC mapping — col AE blank for these.

---

### GoComet Public API

No auth. Free tier: **3 searches/month**. Cache TTL: 30 days (`cache/scrape/sched_*.json`).

**`GET https://library.gocomet.com/api/v1/ports?search_query[keyword]=<name>`**

Resolves port name -> internal UUID. Response: `ports[]` -> `id` (UUID), `code` (UN/LOCODE).
Prefers port where `code` matches LOCODE exactly (prevents Shanghai -> Pudong mismatch).
Cache TTL: 90 days (`cache/scrape/port_uuid_<LOCODE>.json`).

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
JPTYO->THLCH returns 422 (no GoComet data for this pair) — handled gracefully as `{}`.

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

### ShippingRates.org API ❌ REMOVED

**Removed 2026-05-29.** India-centric platform — returns `{}` for all current route countries (CN, TH, CA, JP).

- `POST /api/dd/compare` — D&D free days: India only, empty for all configured routes
- `GET /api/vessel-schedule-options` — schedules: no sailings for any CN/CA/JP->TH pair

Would return data if India routes (INMAA, IDJKT) are added to `ROUTES`.
See `docs/adr/0001-remove-shippingrates-and-dd-webscraper.md`.

---

### D&D Web Scraper ❌ REMOVED

**Removed 2026-05-29.** All carrier sites block text extraction.

| Carrier | Blocker |
|---|---|
| MAERSK, ONE | D&D table embedded as PNG image — text regex 0 hits |
| COSCO | JavaScript SPA — page body empty without JS |
| EVERGREEN, YANG MING | JavaScript-rendered content |
| WAN HAI LINES | DNS resolution failure |

Playwright fallback handles JS rendering but cannot read text inside PNG images.
See `docs/adr/0001-remove-shippingrates-and-dd-webscraper.md`.

---

### Searates 📅 MEETING SCHEDULED

Web: `https://www.searates.com/logistics-explorer/`
API: `https://www.searates.com/integrations/api-container-tracking/`
**Meeting: 4 Jun 2026, 2:00 PM MYT (UTC+8)**

**Web test** (Dalian -> Laem Chabang, FCL 40'HC, June 2026):
Returned: TBN, SITC. Missing: DIMERCO, NNR GLOBAL LOGISTICS, KWE, MAERSK (all nominated carriers).

Contracted forwarders do not participate in public spot marketplaces.

**Potential value once API access granted:**
- Cols M/N (New Selling rates) — spot rate as market benchmark
- Schedule cols P-W — coverage for current routes unknown until tested

---

### Freightos ⏳ PENDING

Web: `https://ship.freightos.com/`
API: `https://developers.freightos.com/apis` — **pending approval**

**Web test** (Dalian -> Laem Chabang, FCL 40'HC, June 2026):
Returned: Seabay only — none of our carriers present.

Weakest coverage of the two evaluated spot platforms for current trade lanes.

**Potential value once API access granted:**
- Same as Searates — spot rate benchmark for cols M/N

---

### Freightify 📅 PENDING DEMO

Web: `https://www.freightify.com`
**Status: Demo meeting booked, awaiting confirmation**

Note: "Freightify" here is an external vendor, distinct from this repository.

**Questions to assess at the demo:**
- Does it return rates for CN/CA/JP -> TH lanes?
- Which carriers — DIMERCO, NNR, KWE, MAERSK, ONE, EVERGREEN?
- Contracted rate storage or spot rates only?
- D&D free time days available via API?
- Vessel schedule details (transit days, transshipment, ETD/ETA)?
- API pricing and quota?

---

### Portcast 📬 REPLIED — PENDING INTERNAL CONFIRMATION

Web: `https://www.portcast.io/`
**Status: Replied to access request — awaiting their internal confirmation before granting API access**

AI-powered vessel schedule predictions and port intelligence. Potential overlap with:
- GoComet cols P-W (schedule) — Portcast offers predictive ETD/ETA vs GoComet's reported
- FreightPulse col AD (port congestion) — Portcast offers AI-predicted delay probabilities

**Questions to assess at the demo:**
- Does it cover CN/CA/JP -> TH lanes and our configured carriers?
- Predictive vs real-time schedule data — how far ahead?
- Port congestion predictions — same data as FreightPulse or complementary?
- API pricing and quota?
- Would it replace GoComet or complement it?

---

### Xeneta ⏳ WAITING FOR API APPROVAL

Web: `https://www.xeneta.com`
API Docs: `https://help.xeneta.com/reference/api`
Auth: `X-Auth` header. Base URL: `https://api.xeneta.com/v3.0`. Max 31-day date range per request.
**Status: Contacted — waiting for API approval**

**`GET /ocean/market-rates`** -> cols K/L
Returns `low` / `median` / `high` benchmarks (USD/container) for a trade lane + date range. Covers all current routes.

**`GET /ocean/carrier-spread`** -> cols M/N
Returns carrier-specific `mean` rate. Config carriers confirmed: MAERSK (`maersk_line`), ONE (`ocean_network_express`). Not available: EVERGREEN, WAN HAI LINES, COSCO, YANG MING, DIMERCO, NNR, KWE, OOCL, SITC, NYK LINE.

**`GET /ocean/schedule-reliability`** -> col AE
Returns `reliability_percent` + `average_late_arrivals_in_days`. Config carriers confirmed: MAERSK, ONE, YANG MING (`yang_ming_lines`). Not confirmed: EVERGREEN, WAN HAI LINES, COSCO.

---

### Cargorates.ai ⏳ WAITING FOR API APPROVAL

**Status: Contacted — waiting for API approval**

No demo or web test conducted yet. Column coverage unknown pending access.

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
| ONE Thailand D&D (scraper target, removed) | `https://th.one-line.com/standard-page/detention-and-demurrage-charges` |
| Maersk Thailand (scraper target, removed) | `https://www.maersk.com/local-information/asia-pacific/thailand` |
