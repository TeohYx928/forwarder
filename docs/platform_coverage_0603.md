# Data Platform Coverage — Freight Summary Generator

**Routes:** Dalian / Nansha / Shanghai (CN) -> Laemchabang (TH) · Vancouver (CA) -> Laemchabang (TH) · Tokyo (JP) -> Laemchabang (TH)

**Last updated:** 2026-06-03 (Portcast demo completed 3 Jun 2026; Searates WebUI carrier coverage analysed from Excel — SITC/CMA CGM/TBN for CN->TH; MAERSK/ONE/EVERGREEN/WAN HAI/COSCO/YANG MING absent; CA/JP routes not found)

**Previous snapshot:** `docs/platform_coverage_0602.md`

---

## Changes since 2026-06-02

### Portcast — demo completed 3 Jun 2026

Demo held 3 Jun 2026 (Maxime Reau / Portcast; Yi Yang, Reca, Yee Xian / project team).

**Capabilities confirmed:**

- **Tracking** (cols P-W, AD): Automated milestone tracking from POL -> transshipment -> POD with predictive ETAs. Aggregates carrier, port, terminal, vessel schedule, satellite, and delay data. Covers cols P Q R S U W and likely AD.
- **Planning / schedules** (cols P-W): Carrier and vessel options per lane — transit days, direct vs. transshipment, service level/voyage number for comparison.
- **Rate management / D&D** (cols K-N, X-AC): Can integrate Toyota Tsusho's negotiated rates and D&D terms via Excel upload or dedicated email inbox scraping. **Conditional** — requires Toyota to provide proprietary contracted rate/D&D data. Portcast does not have this data independently.
- **API-first**: All features available via API ("you give input, we give output"). Platform customizable to requirements.

**Constraints noted:**

- D&D and rate management depend entirely on Toyota-provided data (not publicly available on carrier sites).
- API key will be issued once test scope is defined.
- Pricing: tracking = per-container fee based on annual tracked volume. D&D/rate management = no quote yet; scope must be defined first.
- Portcast is already a Toyota Tsusho customer/partner — mentioning Portcast to Toyota is safe and may strengthen the team's position.

**Next steps (as of 3 Jun 2026):**

1. Portcast to email scoping questions for the team to check with Toyota Tsusho.
2. Portcast to provide presentation with screenshots + recorded demo (if available).
3. API key to be issued once test scope is clear.
4. Optional follow-up call to debrief answers, then detailed demo and API integration / quotation discussion.

---

### Searates — carrier coverage analysed from WebUI Excel (pre-meeting)

Data source: `data/Searates Carrier Excel.xlsx` — WebUI searches capturing carrier/container-size availability.

**Carriers found for our routes (CN -> Laemchabang TH):**

| POL | Carrier | 20'ST | 40'ST | 40'HC | 45'HC |
|---|---|---|---|---|---|
| Dalian (CN) | SITC | — | — | Yes | — |
| Dalian (CN) | Carrier TBN | Yes | Yes | Yes | Yes |
| Nansha (CN) | CMA CGM | — | Yes | — | — |
| Nansha (CN) | Carrier TBN | — | Yes | — | Yes |
| Shanghai (CN) | SITC | Yes | Yes | Yes | — |
| Shanghai (CN) | Carrier TBN | Yes | Yes | Yes | Yes |

Vancouver (CA) -> Laemchabang: not found. Tokyo (JP) -> Laemchabang: not found.
Tracked carriers absent for all CN->TH routes: MAERSK, ONE, EVERGREEN, WAN HAI, COSCO, YANG MING, OOCL, NYK.
CMA CGM (not a tracked carrier) present for Nansha and Shanghai. Forwarders absent (expected — spot marketplace only).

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
| Xeneta | Rate benchmarks + schedule reliability | Contacted — waiting for API approval |
| Cargorates.ai | Freight rate platform — scope unknown | Contacted — waiting for API approval |

### Demo completed — integration pending

| Platform | Purpose | Status |
|---|---|---|
| Portcast | AI-powered vessel tracking + schedules + conditional rate/D&D management | Demo completed 3 Jun 2026 — API key pending scope definition; scoping questions from Portcast awaited |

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
| Portcast | REST API (demo shown) | API key (pending test scope definition) | Tracking: per-container volume fee; D&D/rates: TBD (needs scope) | Demo completed 3 Jun 2026 — API key pending |
| Xeneta | REST API | `X-Auth` header | Unknown | Waiting for API approval |
| Cargorates.ai | Unknown | Unknown | Unknown | Waiting for API approval |

---

## 3. Column Coverage Matrix

Legend: Auto-filled · Partial/estimated · Blank (no data) · Cond.* = conditional on Toyota data input · — Not applicable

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
| K | Current Selling (20ft) | Blank | — | — | Partial† | not tested | unknown | Cond.* | — | unknown |
| L | Current Selling (40ft) | Blank | — | — | Partial† | not tested | unknown | Cond.* | — | unknown |
| M | New Selling (20ft) | Blank | — | — | Partial† | not tested | unknown | Cond.* | — | unknown |
| N | New Selling (40ft) | Blank | — | — | Partial† | not tested | unknown | Cond.* | — | unknown |
| O | Freight Condition | Blank | — | — | — | — | unknown | — | — | unknown |
| P | Transit Day | Auto | — | Auto | not tested | not tested | unknown | Yes | No | unknown |
| Q | Frequency Weekly | Auto | — | Auto | not tested | not tested | unknown | Likely | No | unknown |
| R | Transshipment Port | Auto | — | Auto | not tested | not tested | unknown | Yes | No | unknown |
| S | Vessel / Provider | Partial | — | Partial | not tested | not tested | unknown | Yes | No | unknown |
| T | CY Closed | Partial | — | Partial | not tested | not tested | unknown | unknown | No | unknown |
| U | Day of ETD from POL | Auto | — | Auto | not tested | not tested | unknown | Yes | No | unknown |
| V | Start Depart from POL | Auto | — | — | — | — | — | — | — | — |
| W | Duration POD to Inland | Auto | — | Auto | not tested | not tested | unknown | Yes | No | unknown |
| X | Demurrage (POL) | Blank | — | — | not tested | not tested | unknown | Cond.* | No | unknown |
| Y | Detention (POL) | Blank | — | — | not tested | not tested | unknown | Cond.* | No | unknown |
| Z | Combined DEM+DET (POL) | Blank | — | — | not tested | not tested | unknown | Cond.* | No | unknown |
| AA | Demurrage (POD) | Blank | — | — | not tested | not tested | unknown | Cond.* | No | unknown |
| AB | Detention (POD) | Blank | — | — | not tested | not tested | unknown | Cond.* | No | unknown |
| AC | Combined DEM+DET (POD) | Blank | — | — | not tested | not tested | unknown | Cond.* | No | unknown |
| AD | Remarks | Auto | Auto | — | — | — | — | Likely | — | unknown |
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
- Cols K-N (selling rates): Searates/Freightos/Xeneta API pending. Xeneta provides market benchmark (K/L) and carrier-spread (M/N) for MAERSK and ONE only. Portcast can show contracted rates but only if Toyota provides them.
- Cols X-AC (D&D): Portcast confirmed capable of showing D&D per lane/carrier, but requires Toyota Tsusho's contracted D&D terms as input. Blank until Toyota data supply chain is confirmed.
- Col AE (TTAP Comment): FreightPulse only. Forwarders (DIMERCO/NNR/KWE) and lines (OOCL/SITC/NYK) blank — no SCAC mapping.
- Portcast cols P-W: confirmed at demo (tracking + planning features). T (CY Closed) not specifically confirmed.
- Portcast col AD: Likely — aggregates port, terminal, vessel schedule, satellite and delay data; to be confirmed at API integration.
- Portcast Cond.*: Conditional on Toyota Tsusho providing contracted rate/D&D data (Excel upload or email inbox). Portcast does not source this independently.
- Searates Partial†: CN->TH (Dalian/Nansha/Shanghai) only. Carriers confirmed via WebUI: SITC, CMA CGM, Carrier TBN. Tracked carriers MAERSK/ONE/EVERGREEN/WAN HAI/COSCO/YANG MING/OOCL/NYK not found for CN->TH. CA->TH (Vancouver) and JP->TH (Tokyo) routes not in Searates data. API not yet integrated — to confirm at 4 Jun 2026 meeting.
- V always `0` — hardcoded reference, not a data gap.

---

## 4. Full Carrier x Source Matrix

| Carrier | Route(s) | GoComet | FreightPulse | Searates (rates) | Freightos (rates) | Freightify | Portcast | Xeneta | Cargorates.ai |
|---|---|---|---|---|---|---|---|---|---|
| DIMERCO | CN->TH | No (forwarder) | No (forwarder) | No (forwarder) | No (forwarder) | unknown | No (forwarder) | No (forwarder) | unknown |
| NNR GLOBAL LOGISTICS | CN->TH | No (forwarder) | No (forwarder) | No (forwarder) | No (forwarder) | unknown | No (forwarder) | No (forwarder) | unknown |
| KWE | CN->TH | No (forwarder) | No (forwarder) | No (forwarder) | No (forwarder) | unknown | No (forwarder) | No (forwarder) | unknown |
| SITC CONTAINER LINES | CN->TH | No | No | Yes (Dalian: 40'HC; Shanghai: 20'/40'ST/40'HC; WebUI) | No | unknown | unknown | No | unknown |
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

Full endpoint contracts: see `docs/api_spec_coverage.md`.

---

### FreightPulse API — ACTIVE

**Base URL:** `https://freightpulsehq.com` | **Auth:** `X-API-Key` header (`FP_API_KEY` env var) | **Quota:** None observed  
**Harness adapter:** `FreightPulseSource`

4 endpoints used: `/api/v1/port-congestion` (col AD), `/api/v1/carriers` (col AE), `/api/v1/disruptions` (col AD), `/api/v1/freight-rates` (Row 1 market index).
SCAC codes configured: MAEU, ONEY, EGLV, WHLC, COSU, YMLU. Forwarders DIMERCO/NNR/KWE and lines OOCL/SITC/NYK have no SCAC — col AE blank for these.

---

### GoComet Public API — ACTIVE

**Auth:** None | **Quota:** 3 searches/month (free tier) | **Cache:** `cache/scrape/` — schedules 30 days, port UUIDs 90 days  
**Harness adapter:** `GoCometSource`

2 endpoints: port UUID lookup + vessel schedules. Sailings aggregated per carrier in 56-day window.
CY cutoff = ETD - 2 days (free tier has no actual cutoff). JPTYO->THLCH returns 422 — handled gracefully.
Cache management: `--cache-status`, `--clear-cache schedules|ports|all`.

---

### ShippingRates.org — REMOVED 2026-05-29

India-centric — returns `{}` for all current route countries. `cache/sr/` orphaned — safe to delete.
See `docs/adr/0001-remove-shippingrates-and-dd-webscraper.md`.

---

### D&D Web Scraper — REMOVED 2026-05-29

All carrier sites block text extraction (PNG images, JS SPAs, DNS failure).
See `docs/adr/0001-remove-shippingrates-and-dd-webscraper.md`.

---

### Searates — MEETING 4 JUN 2026 2PM MYT

**Web:** `https://www.searates.com/logistics-explorer/` | **API:** `https://www.searates.com/integrations/api-container-tracking/`

WebUI coverage confirmed (from `data/Searates Carrier Excel.xlsx`): SITC + Carrier TBN for CN->TH (Dalian/Nansha/Shanghai). MAERSK/ONE/EVERGREEN/WAN HAI/COSCO/YANG MING/OOCL/NYK absent for all CN->TH. CA->TH and JP->TH not found.

Questions for meeting: why are tracked carriers absent? D&D via API (cols X-AC)? API vs WebUI carrier parity? CA/JP route coverage?

To integrate: `fowarder/searates/client.py` -> `SearatesSource` adapter -> register in `fowarder/harness/registry.py`.

---

### Freightos — PIC NO-SHOW 2 JUN 2026, TO RESCHEDULE

**Web:** `https://ship.freightos.com/` | **API Docs:** `https://developers.freightos.com/apis`

WebUI test (Dalian -> Laem Chabang, FCL 40'HC): Seabay only — none of tracked carriers present. Weakest coverage of evaluated spot platforms.
Potential value: spot rate benchmark for cols M/N.

---

### Freightify — PENDING DEMO

**Web:** `https://www.freightify.com`  
Note: "Freightify" here is an external vendor, distinct from this repository.

D&D candidate (cols X-AC) — coverage unknown until demo. Questions: CN/CA/JP->TH rate coverage? D&D terms? Contracted vs spot? Cols P-W?

---

### Portcast — DEMO COMPLETED 3 JUN 2026, API KEY PENDING SCOPE

**Web:** `https://www.portcast.io/`

Demo 3 Jun 2026 (Maxime Reau / Portcast; Yi Yang, Reca, Yee Xian). Portcast is existing Toyota Tsusho customer/partner.

**Tracking** (cols P Q R S U W, likely AD): container/BL input only — no Toyota data needed. Predictive ETAs. Per-container pricing.  
**Planning** (cols P Q R S U W): carrier/vessel options per lane, transit days, direct vs. transshipment.  
**Rate/D&D management** (cols K-N, X-AC — **CONDITIONAL**): requires Toyota Tsusho to supply contracted rate/D&D data via Excel upload or email inbox. Portcast does not source this independently.

Next steps: Portcast to email scoping questions -> team checks with Toyota -> API key issued -> follow-up call.

| Output col | Feature | Condition |
|---|---|---|
| P, Q, R, S, U, W | Tracking + Planning | None |
| T — CY Closed | Not confirmed at demo | TBD |
| AD — Remarks | Tracking (delay/port data) | Likely — confirm at API |
| K-N — Selling rates | Rate management | Requires Toyota contracted rate data |
| X-AC — D&D | Contract allocation | Requires Toyota D&D term data |

---

### Xeneta — WAITING FOR API APPROVAL

**Web:** `https://www.xeneta.com` | **API:** `https://api.xeneta.com/v3.0` | **Auth:** `X-Auth` header

3 endpoints targeting cols K/L (market benchmarks), M/N (carrier-specific rates — MAERSK/ONE/YANG MING confirmed), AE supplement (schedule reliability). Max 31-day date range per request.

---

### Cargorates.ai — WAITING FOR API APPROVAL

**Web:** `https://www.cargorates.ai/`

Contacted — waiting for API approval. No demo or web test. Coverage unknown.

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
