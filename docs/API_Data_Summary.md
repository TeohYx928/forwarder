# FreightPulse API Data Summary
**File:** `Freight_Summary_20260526_1848.xlsx`  
**Generated:** 2026-05-26 18:48  
**Total rows:** 30 data rows (5 routes × 6 carriers)

---

## What came from the FreightPulse API

### Row 1 — Market Index Banner
**Source:** `GET /api/v1/freight-rates?mode=ocean`  
**Content:**
```
FreightPulse Market Indices (2026-05-26 18:48)
FBX Global: 34 (week: -1.8%)  |  SCFI: 1876  |  WCI: 2034
```
Merged across all 33 columns. Gives market context at time of generation.

---

### Column AD — Remarks
**Source:** `GET /api/v1/port-congestion` + `GET /api/v1/disruptions`  
Appears on **first row of each route group only**.

| Route | Row | API Data Written |
|---|---|---|
| Dalian → Laemchabang | 3 | `POL Dalian (CNDLC): low congestion, avg wait 16h, trend improving \| POD Laem Chabang (THLCH): moderate congestion, avg wait 18h, trend stable \| [MEDIUM] Singapore Port Congestion (+2d transit)` |
| Nansha → Laemchabang | 10 | `POD Laem Chabang (THLCH): moderate congestion, avg wait 18h, trend stable \| [MEDIUM] Singapore Port Congestion (+2d transit)` *(POL Nansha/CNNSA absent from FreightPulse — only POD shown)* |
| Shanghai → Laemchabang | 17 | `POL Shanghai (CNSHA): moderate congestion, avg wait 16h, trend stable \| POD Laem Chabang (THLCH): moderate congestion, avg wait 18h, trend stable \| [MEDIUM] Singapore Port Congestion (+2d transit)` |
| Vancouver → Laemchabang | 24 | `POL Vancouver (CAVAN): moderate congestion, avg wait 24h, trend worsening \| POD Laem Chabang (THLCH): moderate congestion, avg wait 18h, trend stable \| [MEDIUM] Singapore Port Congestion (+2d transit)` |
| Tokyo → Laemchabang | 31 | `POL Tokyo (JPTYO): moderate congestion, avg wait 18h, trend stable \| POD Laem Chabang (THLCH): moderate congestion, avg wait 18h, trend stable \| [MEDIUM] Singapore Port Congestion (+2d transit)` |

**Port congestion fields used per port:**
- `congestion_level` (low / moderate / high)
- `avg_wait_time_hours`
- `trend` (improving / stable / worsening)

**Disruption fields used:**
- `severity` → shown as `[MEDIUM]` / `[HIGH]` tag
- `title`
- `impact.transit_delay_days` → shown as `(+Nd transit)`
- Filter: only alerts with `affected_regions` matching Asia, Southeast Asia, South Asia, or Asia-Pacific

---

### Column AE — TTAP Comment
**Source:** `GET /api/v1/carriers`  
Appears on **every row where the carrier is a known shipping line** (not freight forwarders).

| Carrier | Rows with data | API data written |
|---|---|---|
| MAERSK | 7, 14, 21, 28, 35 | `[FreightPulse] Maersk: on-time 67%, reliability 72/100, avg delay 22h, customer rating 3.6/5` |
| OCEAN NETWORK EXPRESS | 24, 31 | `[FreightPulse] ONE: on-time 74%, reliability 71/100, avg delay 23h, customer rating 3.5/5` |
| EVERGREEN | 25, 32 | `[FreightPulse] Evergreen: on-time 76%, reliability 73/100, avg delay 22h, customer rating 3.6/5` |
| WAN HAI LINES | 26, 33 | `[FreightPulse] Wan Hai: on-time 63%, reliability 66/100, avg delay 27h, customer rating 3.3/5` |
| COSCO | 27, 34 | `[FreightPulse] COSCO: on-time 63%, reliability 65/100, avg delay 28h, customer rating 3.3/5` |
| YANG MING | 29 | `[FreightPulse] Yang Ming: on-time 69%, reliability 67/100, avg delay 26h, customer rating 3.4/5` |

**Carrier fields used:**
- `on_time_performance` (%)
- `reliability_score` (/100)
- `avg_transit_delay_hours`
- `customer_rating` (/5)

**No AE data for these carriers** (freight forwarders — not in FreightPulse carrier database):
- DIMERCO, NNR GLOBAL LOGISTICS, KWE, SITC CONTAINER LINES, OOCL, NYK LINE

---

## What was NOT from the API (hardcoded config or blank)

| Column(s) | Status | Source |
|---|---|---|
| A, B, G, H — Port names | Filled | Hardcoded in `config.py` ROUTES |
| I — Carriers | Filled | Hardcoded carrier lists in `config.py` |
| V — Start Depart from POL | `0` (fixed) | Hardcoded constant |
| C — Shipping Calendar Control | **Blank** | Manual input needed |
| D — WisE Shipping Route ID | **Blank** | Manual input needed |
| E — WisE Shipping Route Desc | **Blank** | Manual input needed |
| F — Forecast for 6 months | **Blank** | Manual input needed |
| J — Final Nominated Carrier | **Blank** | Manual decision |
| K — Current Selling (20ft) | **Blank** | Copy from previous period |
| L — Current Selling (40ft) | **Blank** | Copy from previous period |
| M — New Selling (20ft) | **Blank** | Manual — from carrier quotes |
| N — New Selling (40ft) | **Blank** | Manual — from carrier quotes |
| O — Freight condition (Sales) | **Blank** | Manual — from carrier quotes |
| P — Transit day | **Blank** | Manual — from carrier quotes |
| Q — Frequency weekly | **Blank** | Manual — from carrier/schedule data |
| R — Transhipment Port | **Blank** | Manual — from carrier quotes |
| S — Other's Vessel/Provider | **Blank** | Manual — from vessel schedules |
| T — CY Closed | **Blank** | Manual — from vessel schedules |
| U — Day of ETD from POL | **Blank** | Manual — from vessel schedules |
| W — Duration POD to inland | **Blank** | Manual — from vessel schedules |
| X — Demurrage (POL) | **Blank** | Manual — from carrier DnD terms |
| Y — Detention (POL) | **Blank** | Manual — from carrier DnD terms |
| Z — Combined DEM+DET (POL) | **Blank** | Manual — from carrier DnD terms |
| AA — Demurrage (POD) | **Blank** | Manual — from carrier DnD terms |
| AB — Detention (POD) | **Blank** | Manual — from carrier DnD terms |
| AC — Combined DEM+DET (POD) | **Blank** | Manual — from carrier DnD terms |
| AF — Importer Comment | **Blank** | Manual input |
| AG — Exporter Comment | **Blank** | Manual input |

---

## Coverage summary

| Category | Columns | Auto-filled? |
|---|---|---|
| Market indices | Row 1 banner | Yes — `/api/v1/freight-rates` |
| Port congestion | AD (Remarks) | Yes — `/api/v1/port-congestion` |
| Disruption alerts | AD (Remarks) | Yes — `/api/v1/disruptions` |
| Carrier performance | AE (TTAP Comment) | Yes — `/api/v1/carriers` (shipping lines only) |
| Port/carrier identity | A, B, G, H, I | Config (not API) |
| All rate data | K, L, M, N, O | **Blank — manual** |
| All schedule data | P, Q, R, S, T, U, W | **Blank — manual** |
| All DnD free time | X–AC | **Blank — manual** |
| All comments | C, D, E, F, J, AF, AG | **Blank — manual** |

**API auto-fill rate: 4 out of 33 columns** (Row 1 + AD + AE)  
FreightPulse is a market intelligence API — it does not provide per-carrier quotes or vessel schedules for these routes.

---

## Known gap: Nansha (CNNSA)

FreightPulse port database does not contain UN/LOCODE `CNNSA` (Nansha).  
FreightPulse has `CNGZU` (Guangzhou) which is nearby but a different port code.  
**Effect:** Column AD for the Nansha route shows POD congestion only — no POL congestion.  
**Fix:** Add `"CNNSA": "CNGZU"` remapping in `config.py` if approximate Guangzhou data is acceptable.
