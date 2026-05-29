# FreightPulse API — Data Capability & Column Coverage Report

**Reference Excel:** `Freight Summary - Submission to Exp & Imp.xlsx`  
**Sheet:** FCL V-V CIF  
**Excel data rows:** ~329 rows, 27 effective columns (B–AH)  
**Report generated:** 2026-05-26  

---

## Part 1 — What FreightPulse API Provides

FreightPulse (`freightpulsehq.com`) is a **market intelligence platform**, not a carrier quote system. It has 4 usable endpoints.

---

### Endpoint 1: `GET /api/v1/freight-rates?mode=ocean`
**Purpose:** Market-level ocean freight rate indices

| Field | Type | Sample value |
|---|---|---|
| `route` | string | "Shanghai -> Los Angeles" |
| `route_code` | string | SHALA, SHAROT, SHANYC, ROTNYC, BUSLA |
| `rate_20ft` | USD | 1850 |
| `rate_40ft` | USD | 2450 |
| `rate_40hc` | USD | 2650 |
| `transit_days` | integer | 14 |
| `trend` | string | stable / declining / rising |
| `change_week` | % | -2.1 |
| `carrier_availability` | string | high / medium / low |
| `indices.fbx_global` | integer | 34 |
| `indices.fbx_change_week` | % | -1.8 |
| `indices.scfi` | integer | 1876 |
| `indices.wci` | integer | 2034 |

**Routes covered (5 only):**
- Shanghai → Los Angeles
- Shanghai → Rotterdam
- Shanghai → New York
- Rotterdam → New York
- Busan → Los Angeles

> **Critical gap:** None of the Excel's routes (CN→TH, CN→ID, CN→IN, CN→ZA, CN→PH) appear in this endpoint. Rate data exists but for the wrong trade lanes.

---

### Endpoint 2: `GET /api/v1/carriers`
**Purpose:** Global carrier performance database

| Field | Type | Sample value |
|---|---|---|
| `name` | string | Maersk |
| `code` | SCAC | MAEU |
| `fleet_teu` | integer | 4,300,000 |
| `vessels` | integer | 708 |
| `reliability_score` | /100 | 72 |
| `market_share` | % | 17.1 |
| `on_time_performance` | % | 69 |
| `avg_transit_delay_hours` | hours | 22 |
| `customer_rating` | /5 | 3.6 |

**Carriers available (12 ocean carriers):**

| FreightPulse name | In Excel? |
|---|---|
| Maersk | Yes (as "MAERSK") |
| MSC | No |
| CMA CGM | No |
| COSCO | Yes (as "COSCO") |
| Hapag-Lloyd | No |
| ONE | Yes (as "OCEAN NETWORK EXPRESS") |
| Evergreen | Yes (as "EVERGREEN") |
| HMM | No |
| Yang Ming | No |
| ZIM | No |
| Wan Hai | Yes (as "WAN HAI LINES") |
| PIL | No |

**Carriers in Excel NOT in FreightPulse (freight forwarders + niche carriers):**
DIMERCO, NNR GLOBAL LOGISTICS, KWE, SITC CONTAINER LINES, OOCL, MOL LOGISTICS, KMTC, RCL, KUEHNE + NAGEL, FREIGHT CONSOLIDATORS INTERNATIONAL, JSS, WHL, IAL, JINJIANG

> **Critical gap:** Majority of carriers in the Excel are freight forwarders (DIMERCO, NNR, KWE, MOL Logistics, etc.) — these do not exist in FreightPulse. Only 5 of ~18 unique carrier names in the Excel match FreightPulse records. Even matched carriers cannot be mapped to specific routes; FreightPulse has no route→carrier assignment.

---

### Endpoint 3: `GET /api/v1/port-congestion`
**Purpose:** Real-time congestion data for 114 global ports

| Field | Type | Sample value |
|---|---|---|
| `port` | string | Dalian |
| `port_code` | UN/LOCODE | CNDLC |
| `congestion_index` | 0–100 | 39 |
| `congestion_level` | string | low / moderate / high |
| `vessels_at_anchor` | integer | 6 |
| `vessels_at_berth` | integer | 29 |
| `avg_wait_time_hours` | hours | 16 |
| `avg_berth_time_hours` | hours | 56 |
| `container_dwell_days` | days | 2.8 |
| `trend` | string | improving / stable / worsening |
| `change_week` | integer | +4 |

**Coverage for Excel ports:**

| Port | UN/LOCODE | In FreightPulse? | Congestion level |
|---|---|---|---|
| Dalian (CN) | CNDLC | Yes | low, avg wait 16h, trend improving |
| Nansha (CN) | CNNSA | **NO** | — (FreightPulse has CNGZU/Guangzhou nearby) |
| Shanghai (CN) | CNSHA | Yes | moderate, avg wait 16h, trend stable |
| Laemchabang (TH) | THLCH | Yes | moderate, avg wait 18h, trend stable |
| Jakarta (ID) | IDJKT | Yes | moderate, avg wait 20h, trend stable |
| Chennai (IN) | INMAA | Yes | moderate, avg wait 23h, trend stable |
| Kattupalli (IN) | INKTP | **NO** | — (smaller Indian port) |
| Durban (ZA) | ZADUR | Yes | moderate, avg wait 18h, trend stable |
| Manila (PH) | PHMNL | Yes | moderate, avg wait 16h, trend stable |

> 7 of 9 Excel ports covered. Missing: Nansha (CNNSA) and Kattupalli (INKTP).

---

### Endpoint 4: `GET /api/v1/disruptions`
**Purpose:** Active supply chain alert events

| Field | Type |
|---|---|
| `type` | geopolitical / infrastructure / weather / labor |
| `severity` | high / medium / low |
| `title` | string |
| `description` | string |
| `affected_regions` | string array |
| `affected_routes` | route_code array |
| `impact.transit_delay_days` | integer |
| `impact.rate_increase_percent` | integer |
| `impact.capacity_reduction_percent` | integer |

**Active alerts (as of 2026-05-26):**

| Alert | Severity | Regions | Transit delay | Rate impact |
|---|---|---|---|---|
| Red Sea Shipping Disruption | HIGH | Middle East, Asia-Europe Trade | +10 days | +15% |
| Panama Canal Drought Restrictions | MEDIUM | Central America, Asia-US East Coast | +3 days | +5% |
| North Atlantic Winter Storms | LOW | North Atlantic, Northern Europe | +1 day | 0% |
| Singapore Port Congestion | MEDIUM | Southeast Asia, Singapore | +2 days | +3% |

> Relevant to Excel routes: **Singapore congestion** (affects all Asia transshipment). Red Sea not directly relevant to CN→TH/ID/IN routes. No alerts specific to CN–Southeast Asia direct sailings.

---

## Part 2 — Column-by-Column Coverage Analysis

**Coverage levels:**
- 🟢 **Full** — FreightPulse data directly fills the column
- 🟡 **Partial** — FreightPulse provides some data; gaps remain
- 🟠 **Context only** — FreightPulse adds supplementary intelligence, not the primary data
- 🔴 **None** — FreightPulse has no relevant data for this column
- ⚪ **Config** — data comes from internal config, not any API
- ⬜ **Fixed** — constant value, no API needed

| Col | Column Name | Excel filled rows | Coverage | FreightPulse data available | Gap / Notes |
|---|---|---|---|---|---|
| B | Port Of Loading | 58 | ⚪ Config | None | Port names from internal route config |
| C | Port Of Discharge | 58 | ⚪ Config | None | Port names from internal route config |
| D | Shipping Calendar Control | **0** | ⬜ N/A | None | Always blank in Excel; internal WisE field |
| E | WisE Shipping Route ID | 68 | 🔴 None | None | Internal IDs (SRCNTH001 etc.) — WisE system only |
| F | WisE Shipping Route Desc | 60 | 🔴 None | None | Internal route descriptions — WisE system only |
| G | Forecast for 6 months | 58 | 🔴 None | None | Volume forecast (e.g. "6x20ft / 21x40ft") — WisE only |
| H | Port Of Loading (Ref) | 58 | ⚪ Config | None | Repeat of B; same source |
| I | Port Of Discharge (Ref) | 58 | ⚪ Config | None | Repeat of C; same source |
| J | Carriers | 316 | 🔴 None | `/carriers` — 5/18 names match; no route mapping | FreightPulse cannot map carriers to specific routes. List must come from carrier negotiations. |
| K | Final Nominated Carrier | 48 | 🔴 None | None | Human decision after reviewing all carrier rows |
| L | Current Selling 20ft | 55 | 🔴 None | `/freight-rates` — wrong routes | FreightPulse rates cover SHA→LA/ROT/NYC only. CN→TH, CN→ID, CN→IN, CN→ZA, CN→PH have no data. |
| M | Current Selling 40ft | 55 | 🔴 None | `/freight-rates` — wrong routes | Same as L |
| N | New Selling 20ft | 260 | 🔴 None | `/freight-rates` — wrong routes | Same as L |
| O | New Selling 40ft | 260 | 🔴 None | `/freight-rates` — wrong routes | Same as L |
| P | Freight condition (Sales) | 276 | 🔴 None | None | Carrier-specific terms (EFS clauses, contract conditions). Not in any FreightPulse endpoint. |
| Q | Transit day | 317 | 🔴 None | `/freight-rates` — wrong routes | transit_days field exists but only for SHA→LA (14d), SHA→ROT (28d) etc. No CN→TH or CN→ID data. |
| R | Frequency weekly | 317 | 🔴 None | None | Sailing frequency not in any FreightPulse endpoint |
| S | Transhipment Port | 91 | 🔴 None | None | Not available. Examples: Qingdao, Tanjung Pelepas, Singapore — not in FreightPulse. |
| T | Other's Vessel/Provider | 317 | 🔴 None | `/carriers` — names only, no route mapping | FreightPulse has carrier names but cannot map vessel/service provider to a specific route |
| U | CY Closed | 317 | 🔴 None | None | CY cutoff day (Mon/Thu/Fri) — schedule data. FreightPulse has no vessel schedule endpoint. |
| V | Day of ETD from POL | 317 | 🔴 None | None | ETD day of week — no schedule endpoint in FreightPulse |
| W | Start Depart from POL | 317 | ⬜ Fixed = 0 | None | Always 0 in Excel — hardcoded constant, no API needed |
| X | Duration POD to inland | 261 | 🔴 None | None | ETA day at inland point — no schedule data in FreightPulse |
| Y | Demurrage (POL) | 167 | 🔴 None | None | DnD free days — carrier contract terms. Not in any FreightPulse endpoint. |
| Z | Detention (POL) | 219 | 🔴 None | None | Same as Y |
| AA | Combined DEM+DET (POL) | 87 | 🔴 None | None | Same as Y |
| AB | Demurrage (POD) | 74 | 🔴 None | None | Same as Y |
| AC | Detention (POD) | 81 | 🔴 None | None | Same as Y |
| AD | Combined DEM+DET (POD) | 231 | 🔴 None | None | Same as Y |
| AE | Remarks | 63 | 🟠 Context only | `/port-congestion` + `/disruptions` | Excel uses AE for internal route codes (e.g. "TPI", "CNNSA-(CIM)-IDJKT"). FreightPulse adds port wait times and disruption alerts — supplementary context, not a replacement. |
| AF | TTAP Comment | 87 | 🟠 Context only | `/carriers` — performance metrics | Excel has qualitative human recommendations. FreightPulse provides objective metrics (on-time %, reliability, avg delay) that can inform but not replace TTAP narrative. |
| AG | Importer Comment | 97 | 🔴 None | None | Manual importer feedback — no API equivalent |
| AH | Exporter Comment | 42 | 🔴 None | None | Manual exporter feedback — no API equivalent |

---

## Part 3 — Coverage Statistics

### By column count

| Coverage level | Columns | Column list |
|---|---|---|
| 🟠 Context only | 2 | AE (Remarks), AF (TTAP Comment) |
| ⚪ Config | 4 | B, C, H, I (port names) |
| ⬜ Fixed | 1 | W (always = 0) |
| 🔴 None | 21 | D\*, E, F, G, J, K, L, M, N, O, P, Q, R, S, T, U, V, X, Y–AD, AG, AH |

> \*Column D is always blank in the real Excel — no data source needed.

### By filled rows in the reference Excel

| Coverage | Rows affected | % of filled data |
|---|---|---|
| 🟠 Context-enriched (AE + AF) | ~150 rows | ~6% |
| ⚪ Config-filled (B, C, H, I) | ~232 rows | ~9% |
| ⬜ Fixed W column | 317 rows | ~12% |
| 🔴 Requires non-FreightPulse source | ~2,400+ rows | ~73% |

### Rate & schedule columns specifically (the core of the Excel)

| Column group | Columns | FreightPulse coverage |
|---|---|---|
| Freight rates (all-in) | L, M, N, O | **0%** — route mismatch (FreightPulse covers SHA→LA/ROT/NYC only) |
| Freight condition | P | **0%** — carrier contract terms not in FreightPulse |
| Shipping detail | Q, R, S, T, U, V, X | **0%** — no schedule/vessel endpoint in FreightPulse |
| DnD free time | Y, Z, AA, AB, AC, AD | **0%** — no DnD endpoint in FreightPulse |

---

## Part 4 — What Would Fill the Gaps

| Data type | Missing columns | Recommended source |
|---|---|---|
| Per-carrier quotes (specific routes) | L, M, N, O | Freightify API (`/v1/prices`) or direct carrier rate files |
| Carrier DnD terms | Y–AD | Freightify API (`dndConditions`) or carrier contract PDFs |
| Vessel schedules (ETD, CY cutoff, ETA) | Q, R, S, T, U, V, X | Freightify API (`/v1/schedules`) or Searates / Portcast |
| Route→carrier mapping | J | Internal carrier nomination records or Freightify API offers |
| WisE internal fields | D, E, F, G, K | WisE system export |
| Human decisions | J, K, AF, AG, AH | Manual input — no API equivalent |

---

## Summary

FreightPulse is a **market monitoring tool** — it provides global rate benchmarks, port health, carrier reliability, and disruption intelligence. It does **not** provide:

- Route-specific carrier quotes for the trade lanes in this Excel (CN→SE Asia, CN→India, CN→Africa)
- Vessel schedules (ETD, ETA, CY cutoffs, sailing frequency)
- Demurrage/detention free time per carrier
- Carrier-to-route mappings

**Net coverage of the reference Excel: ~6% of column data meaningfully enriched by FreightPulse API.**

The two columns where FreightPulse adds genuine value are **AE (Remarks)** — port congestion context and disruption alerts — and **AF (TTAP Comment)** — carrier performance metrics to support nomination decisions.

To reach high automation coverage, the Freightify API (separate product with OAuth2 + route-specific quote endpoints) would be needed alongside FreightPulse.
