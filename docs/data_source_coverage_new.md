# Data Source Coverage

**Routes:** Dalian / Nansha / Shanghai (CN) → Laemchabang (TH) · Vancouver (CA) → Laemchabang (TH) · Tokyo (JP) → Laemchabang (TH)

---

## FreightPulse API

Auth: `X-API-Key` header. Called every run (no quota limit observed).

| Output column | What is filled |
|---|---|
| AD — Remarks | Port congestion level, avg wait hours, trend at POL and POD; active disruption alerts with severity and transit delay |
| AE — TTAP Comment | Carrier on-time %, reliability score, avg transit delay, customer rating |
| Row 1 — Market index | FBX Global, SCFI, WCI indices at generation time |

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

## SeaRates API — Ship Schedules

Auth: `X-API-KEY` header. Base URL: `schedules.searates.com`. Quota tracked via `GET /api/v2/usage`.  
Endpoints: `/api/v2/schedules/by-points` (vessel schedules) + `/api/v2/carriers` (carrier list).

| Output column | What is filled |
|---|---|
| P — Transit Day | Integer days POL → POD |
| Q — Frequency Weekly | Sailing count in `weeks` window (1–6 weeks configurable) |
| R — Transshipment Port | `"Direct"` or actual port names from leg data |
| S — Vessel/Provider | Vessel name from first leg |
| T — CY Closed | ETD − 2 days **(estimate only** — API has no CY cutoff field) |
| U — Day of ETD from POL | Day of week (e.g. `"Wednesday"`) |
| V — Start Depart POL | Always `0` (hardcoded reference) |
| W — Duration POD to inland | ETA day of week at POD |

**Carrier match per route** (config carriers found in SeaRates response):

| Route | SeaRates carriers returned | Config matches | Config carriers missing from SeaRates |
|---|---|---|---|
| Dalian (CN) → LCH | MAERSK, CMA CGM, EVERGREEN, ONE, KMTC, RCL | **MAERSK** | DIMERCO, NNR, KWE (forwarders); SITC, OOCL (no data for this pair) |
| Nansha (CN) → LCH | MAERSK, MSC, HAPAG-LLOYD, ONE, CMA CGM, RCL | **MAERSK** | DIMERCO, NNR, KWE (forwarders); SITC, OOCL (no data for this pair) |
| Shanghai (CN) → LCH | MAERSK, ONE, CMA CGM, EVERGREEN, MSC, HAPAG-LLOYD, KMTC, RCL | **MAERSK, ONE** | DIMERCO, NNR, KWE (forwarders); SITC, OOCL (no data for this pair) |
| Vancouver (CA) → LCH | MAERSK, EVERGREEN, ONE, MSC, CMA CGM, HAPAG-LLOYD | **MAERSK, EVERGREEN, ONE** | WAN HAI LINES, COSCO, YANG MING (not returned for this pair) |
| Tokyo (JP) → LCH | MAERSK, EVERGREEN, CMA CGM, HAPAG-LLOYD, MSC, KMTC | **EVERGREEN, MAERSK** | ONE, WAN HAI LINES, COSCO, NYK LINE (not returned for this pair) |

Forwarders (DIMERCO, NNR, KWE) will never appear — they are not vessel operators.

---

## SeaRates API — Demurrage & Storage

Auth: `?api_key=` query param. Base URL: `api.searates.com`.  
`POST /demurrage/calculate` returns total D&D with slab breakdown. `GET /demurrage/tariffs` returns raw from_day/to_day/rate_per_day table.

**Coverage for current routes: partial.**  
`GET /demurrage/sealines` — returns carriers with D&D tariff data; forwarders not present.  
`GET /demurrage/ports` — returns covered ports per carrier; TH/CA/JP coverage confirmed for major carriers.  
`POST /demurrage/calculate` requires `carrier`, `port`, `container_type`, `pickup_date`, `return_date`.

| Carrier | URL / Endpoint | Result |
|---|---|---|
| MAERSK | `POST /demurrage/calculate` · `GET /demurrage/tariffs` | ✅ slab data available for TH, CA, JP ports |
| OCEAN NETWORK EXPRESS | `POST /demurrage/calculate` · `GET /demurrage/tariffs` | ✅ slab data available for CA, JP ports |
| COSCO | `POST /demurrage/calculate` · `GET /demurrage/tariffs` | ✅ slab data available for CA, JP ports |
| EVERGREEN | `POST /demurrage/calculate` · `GET /demurrage/tariffs` | ✅ slab data available for CA, JP ports |
| YANG MING | `POST /demurrage/calculate` · `GET /demurrage/tariffs` | ✅ slab data available for CA ports |
| WAN HAI LINES | `POST /demurrage/calculate` · `GET /demurrage/tariffs` | ⚠️ coverage for CA, JP ports — confirm via `/demurrage/ports` |
| OOCL | `POST /demurrage/calculate` · `GET /demurrage/tariffs` | ⚠️ not confirmed in `/demurrage/sealines` for current routes |
| SITC CONTAINER LINES | `POST /demurrage/calculate` · `GET /demurrage/tariffs` | ❌ not in `/demurrage/sealines` |
| NYK LINE | `POST /demurrage/calculate` · `GET /demurrage/tariffs` | ❌ merged into ONE — not in `/demurrage/sealines` |
| DIMERCO | — | ❌ freight forwarder |
| NNR GLOBAL LOGISTICS | — | ❌ freight forwarder |
| KWE | — | ❌ freight forwarder |

---

## Xeneta API

Auth: `X-Auth` header. Base URL: `https://api.xeneta.com/v3.0`. Max 31-day date range per request.  
Endpoints: `/ocean/market-rates` (market benchmarks) + `/ocean/carrier-spread` (carrier-specific rates) + `/ocean/schedule-reliability` (on-time %).

| Output column | What is filled |
|---|---|
| K — Current Selling (20ft) | Market rate `low` / `median` benchmarks (USD/container) from `/ocean/market-rates` |
| L — Current Selling (40ft) | Market rate `low` / `median` benchmarks (USD/container) from `/ocean/market-rates` |
| M — New Selling (20ft) | Carrier-specific `mean` rate from `/ocean/carrier-spread` for nominated carrier |
| N — New Selling (40ft) | Carrier-specific `mean` rate from `/ocean/carrier-spread` for nominated carrier |
| AE — TTAP Comment | `reliability_percent` and `average_late_arrivals_in_days` from `/ocean/schedule-reliability` |

**Carrier coverage for cols K–N** (`/ocean/carrier-spread` — 10 carriers available):

| Carrier | Covered | Routes |
|---|---|---|
| MAERSK | ✅ `maersk_line` | All 5 |
| OCEAN NETWORK EXPRESS | ✅ `ocean_network_express` | CA, JP |
| CMA CGM | ✅ `cma_cgm` | — (not a config carrier) |
| HAPAG-LLOYD | ✅ `hapag_lloyd` | — (not a config carrier) |
| MSC | ✅ `mediterranean_shipping_company` | — (not a config carrier) |
| ZIM | ✅ `zim_lines` | — (not a config carrier) |
| EVERGREEN | ❌ not in `/carrier-spread` available-carriers | CA, JP |
| WAN HAI LINES | ❌ not in `/carrier-spread` available-carriers | CA, JP |
| COSCO | ❌ not in `/carrier-spread` available-carriers | CA, JP |
| YANG MING | ❌ not in `/carrier-spread` available-carriers | CA |
| DIMERCO | ❌ freight forwarder | CN |
| NNR GLOBAL LOGISTICS | ❌ freight forwarder | CN |
| KWE | ❌ freight forwarder | CN |
| OOCL | ❌ not in Xeneta | CN |
| SITC CONTAINER LINES | ❌ not in Xeneta | CN |
| NYK LINE | ❌ not in Xeneta | JP |

**Carrier coverage for col AE** (`/ocean/schedule-reliability` — 15 carriers available):

| Carrier | Covered | Routes |
|---|---|---|
| MAERSK | ✅ `maersk_line` | All 5 |
| OCEAN NETWORK EXPRESS | ✅ `ocean_network_express` | CA, JP |
| YANG MING | ✅ `yang_ming_lines` | CA |
| HAPAG-LLOYD | ✅ `hapag_lloyd` | — (not a config carrier) |
| MSC | ✅ `mediterranean_shipping_company` | — (not a config carrier) |
| EVERGREEN | ❌ not confirmed in available-carriers | CA, JP |
| WAN HAI LINES | ❌ not in Xeneta reliability | CA, JP |
| COSCO | ❌ not in Xeneta reliability | CA, JP |
| DIMERCO | ❌ freight forwarder | CN |
| NNR GLOBAL LOGISTICS | ❌ freight forwarder | CN |
| KWE | ❌ freight forwarder | CN |
| OOCL | ❌ not in Xeneta | CN |
| SITC CONTAINER LINES | ❌ not in Xeneta | CN |
| NYK LINE | ❌ not in Xeneta | JP |

---

## Column coverage matrix

Legend: ✅ Auto-filled · ⚠️ Partial/estimated · ❌ Blank (manual required) · — Not applicable

| Col | Name | Status | FreightPulse | SeaRates Schedules | SeaRates D&D | Xeneta | Notes |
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
| K | Current Selling (20ft) | ⚠️ | — | — | — | ⚠️ | Market benchmark from `/ocean/market-rates`; actual contract rate — manual |
| L | Current Selling (40ft) | ⚠️ | — | — | — | ⚠️ | Market benchmark from `/ocean/market-rates`; actual contract rate — manual |
| M | New Selling (20ft) | ⚠️ | — | — | — | ⚠️ | Carrier spread from `/ocean/carrier-spread`; blank for carriers not in Xeneta |
| N | New Selling (40ft) | ⚠️ | — | — | — | ⚠️ | Carrier spread from `/ocean/carrier-spread`; blank for carriers not in Xeneta |
| O | Freight Condition | ❌ | — | — | — | — | Surcharge terms e.g. EFS/BAF — manual |
| P | Transit Day | ✅ | — | ✅ | — | — | Days POL→POD; blank for carriers not in SeaRates |
| Q | Frequency Weekly | ✅ | — | ✅ | — | — | Sailing count in configurable `weeks` window |
| R | Transshipment Port | ✅ | — | ✅ | — | — | `"Direct"` or port names from leg data |
| S | Vessel / Provider | ⚠️ | — | ⚠️ | — | — | Vessel name when SeaRates has it; ~15% sailings missing vessel |
| T | CY Closed | ⚠️ | — | ⚠️ | — | — | **ETD − 2 days estimate** — SeaRates has no actual CY cutoff field |
| U | Day of ETD from POL | ✅ | — | ✅ | — | — | Day of week of departure |
| V | Start Depart from POL | ✅ | — | — | — | — | Always `0` — hardcoded reference day |
| W | Duration POD to Inland | ✅ | — | ✅ | — | — | ETA day of week at POD |
| X | Demurrage (POL) | ⚠️ | — | — | ⚠️ | — | Slab data via `/demurrage/tariffs`; blank for forwarders + SITC/NYK |
| Y | Detention (POL) | ⚠️ | — | — | ⚠️ | — | Slab data via `/demurrage/tariffs`; blank for forwarders + SITC/NYK |
| Z | Combined DEM+DET (POL) | ⚠️ | — | — | ⚠️ | — | Total via `/demurrage/calculate`; blank for forwarders + SITC/NYK |
| AA | Demurrage (POD) | ⚠️ | — | — | ⚠️ | — | Slab data via `/demurrage/tariffs`; blank for forwarders + SITC/NYK |
| AB | Detention (POD) | ⚠️ | — | — | ⚠️ | — | Slab data via `/demurrage/tariffs`; blank for forwarders + SITC/NYK |
| AC | Combined DEM+DET (POD) | ⚠️ | — | — | ⚠️ | — | Total via `/demurrage/calculate`; blank for forwarders + SITC/NYK |
| AD | Remarks | ✅ | ✅ | — | — | — | Congestion at POL+POD + active disruption alerts |
| AE | TTAP Comment | ⚠️ | ⚠️ | — | — | ⚠️ | FreightPulse metrics + Xeneta reliability %; blank for forwarders + OOCL/SITC/NYK |
| AF | Importer Comment | ❌ | — | — | — | — | Stakeholder feedback — manual |
| AG | Exporter Comment | ❌ | — | — | — | — | Stakeholder feedback — manual |

**Summary:**

| Status | Count | Columns |
|---|---|---|
| ✅ Auto-filled | 10 | A, B, G, H, I, P, Q, R, U, V, W, AD |
| ⚠️ Partial / estimated | 9 | K, L, M, N (Xeneta; carrier-limited), S (vessel sometimes missing), T (CY cutoff estimated), X–AC (SeaRates D&D; forwarders + SITC/NYK blank), AE (forwarders + OOCL/SITC/NYK blank) |
| ❌ Blank — no API covers it | 14 | C, D, E, F, J, O, AF, AG |

D&D columns X–AC: SeaRates `/demurrage/tariffs` and `/demurrage/calculate` provide slab data for major carriers on TH, CA, JP ports. SITC CONTAINER LINES and NYK LINE not in `/demurrage/sealines`. Forwarders (DIMERCO, NNR, KWE) will never appear.

---

## Full carrier × source matrix

| Carrier | Route(s) | SeaRates Schedules P–W | SeaRates D&D X–AC | Xeneta K–N | FreightPulse AE |
|---|---|---|---|---|---|
| DIMERCO | CN→TH | ❌ forwarder | ❌ forwarder | ❌ forwarder | ❌ forwarder |
| NNR GLOBAL LOGISTICS | CN→TH | ❌ forwarder | ❌ forwarder | ❌ forwarder | ❌ forwarder |
| KWE | CN→TH | ❌ forwarder | ❌ forwarder | ❌ forwarder | ❌ forwarder |
| SITC CONTAINER LINES | CN→TH | ❌ not in SeaRates | ❌ not in sealines | ❌ not in Xeneta | ❌ not in FP |
| MAERSK | All 5 | ✅ all routes | ✅ TH, CA, JP | ✅ `maersk_line` | ✅ |
| OOCL | CN→TH | ❌ not in SeaRates | ⚠️ not confirmed | ❌ not in Xeneta | ❌ not in FP |
| OCEAN NETWORK EXPRESS | CA, JP→TH | ✅ CA · ⚠️ JP TBC | ✅ CA, JP | ✅ `ocean_network_express` | ✅ |
| EVERGREEN | CA, JP→TH | ✅ CA · ✅ JP | ✅ CA, JP | ❌ not in carrier-spread | ✅ |
| WAN HAI LINES | CA, JP→TH | ❌ not in SeaRates | ⚠️ confirm via /ports | ❌ not in Xeneta | ✅ |
| COSCO | CA, JP→TH | ❌ not in SeaRates | ✅ CA, JP | ❌ not in Xeneta | ✅ |
| YANG MING | CA→TH | ❌ not in SeaRates | ✅ CA | ❌ not in carrier-spread | ✅ |
| NYK LINE | JP→TH | ❌ not in SeaRates | ❌ merged into ONE | ❌ not in Xeneta | ❌ not in FP |
