# API Specification — Freight Summary Generator

Endpoint contracts for all integrated and evaluated platforms.
Coverage mapping: see `docs/platform_coverage_<MMDD>.md` (latest snapshot).

---

## FreightPulse

**Base URL:** `https://freightpulsehq.com`  
**Auth:** `X-API-Key` header (env: `FP_API_KEY`)  
**Quota:** No limit observed  
**Cache:** None — called every run  
**Harness adapter:** `FreightPulseSource`

---

### `GET /api/v1/port-congestion`

**Output cols:** AD (Remarks)

**Response fields used:**

| Field path | Type | Used for |
|---|---|---|
| `data.data.ports[].port_code` | string | Match to route POL/POD |
| `data.data.ports[].port` | string | Display name |
| `data.data.ports[].congestion_level` | string | Congestion label |
| `data.data.ports[].avg_wait_time_hours` | float | Wait time in hours |
| `data.data.ports[].trend` | string | Trend direction |

**Example response:**

```json
{
  "success": true,
  "data": {
    "data": {
      "ports": [
        {
          "port_code": "CNDLC",
          "port": "Dalian",
          "congestion_level": "Low",
          "avg_wait_time_hours": 6.5,
          "trend": "stable"
        },
        {
          "port_code": "THLCH",
          "port": "Laem Chabang",
          "congestion_level": "Moderate",
          "avg_wait_time_hours": 18.2,
          "trend": "increasing"
        }
      ]
    }
  }
}
```

---

### `GET /api/v1/carriers`

**Output cols:** AE (TTAP Comment)

**Response fields used:**

| Field path | Type | Used for |
|---|---|---|
| `data.data.ocean[].code` | string | SCAC code — match to carrier config |
| `data.data.ocean[].name` | string | Carrier display name |
| `data.data.ocean[].on_time_performance` | float | On-time % |
| `data.data.ocean[].reliability_score` | float | Reliability score |
| `data.data.ocean[].avg_transit_delay_hours` | float | Average delay in hours |
| `data.data.ocean[].customer_rating` | float | Customer rating |

**SCAC mapping (configured):** MAEU (MAERSK), ONEY (ONE), EGLV (EVERGREEN), WHLC (WAN HAI), COSU (COSCO), YMLU (YANG MING).  
DIMERCO / NNR / KWE / OOCL / SITC / NYK have no SCAC mapping — col AE blank for these.

**Example response:**

```json
{
  "success": true,
  "data": {
    "data": {
      "ocean": [
        {
          "code": "MAEU",
          "name": "Maersk",
          "on_time_performance": 72.4,
          "reliability_score": 68,
          "avg_transit_delay_hours": 14.5,
          "customer_rating": 3.8
        },
        {
          "code": "ONEY",
          "name": "Ocean Network Express",
          "on_time_performance": 68.1,
          "reliability_score": 64,
          "avg_transit_delay_hours": 19.2,
          "customer_rating": 3.5
        }
      ]
    }
  }
}
```

---

### `GET /api/v1/disruptions`

**Output cols:** AD (Remarks)  
**Filter:** `affected_regions` includes Asia / Southeast Asia / South Asia / Asia-Pacific

**Response fields used:**

| Field path | Type | Used for |
|---|---|---|
| `data.data.alerts[].severity` | string | Alert severity |
| `data.data.alerts[].title` | string | Alert title |
| `data.data.alerts[].affected_regions[]` | string[] | Region filter |
| `data.data.alerts[].impact.transit_delay_days` | float | Delay impact |

**Example response:**

```json
{
  "success": true,
  "data": {
    "data": {
      "alerts": [
        {
          "severity": "high",
          "title": "Port congestion at Singapore — vessel bunching",
          "affected_regions": ["Southeast Asia", "Asia-Pacific"],
          "impact": {
            "transit_delay_days": 3
          }
        },
        {
          "severity": "low",
          "title": "Minor delays at Port Klang — berth maintenance",
          "affected_regions": ["Southeast Asia"],
          "impact": {
            "transit_delay_days": 0
          }
        }
      ]
    }
  }
}
```

---

### `GET /api/v1/freight-rates?mode=ocean`

**Output:** Row 1 market index banner only (via `market_indices()`, not in cell map)

**Query parameters:**

| Parameter | Type | Description |
|---|---|---|
| `mode` | string | `"ocean"` |

**Response fields used:**

| Field path | Type | Used for |
|---|---|---|
| `data.data.ocean.indices.fbx_global` | float | FBX Global index |
| `data.data.ocean.indices.fbx_change_week` | float | FBX weekly change |
| `data.data.ocean.indices.scfi` | float | SCFI index |
| `data.data.ocean.indices.wci` | float | WCI index |

**Example response:**

```json
{
  "success": true,
  "data": {
    "data": {
      "ocean": {
        "indices": {
          "fbx_global": 1842.0,
          "fbx_change_week": -2.3,
          "scfi": 1124.5,
          "wci": 2310.0
        }
      }
    }
  }
}
```

---

## GoComet Public API

**Auth:** None  
**Quota:** 3 searches/month (free tier)  
**Cache:** `cache/scrape/sched_*.json` — TTL 720h (30 days); `cache/scrape/port_uuid_*.json` — TTL 2160h (90 days)  
**Harness adapter:** `GoCometSource`

Cache management via `main.py`: `--cache-status`, `--clear-cache schedules|ports|all`

---

### `GET https://library.gocomet.com/api/v1/ports`

**Purpose:** Resolve port name -> internal UUID

**Query parameters:**

| Parameter | Type | Description |
|---|---|---|
| `search_query[keyword]` | string | Port name (e.g. `"Dalian"`) |

**Response fields used:**

| Field path | Type | Used for |
|---|---|---|
| `ports[].code` | string | Prefer exact LOCODE match (prevents Shanghai -> Pudong mismatch) |
| `ports[].id` | string | Internal UUID for schedule lookup |

**Example response:**

```json
{
  "ports": [
    {
      "id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
      "code": "CNSHA",
      "name": "Shanghai"
    },
    {
      "id": "b2c3d4e5-f6a7-8901-bcde-f12345678901",
      "code": "CNSHK",
      "name": "Shanghai (Pudong)"
    }
  ]
}
```

> Client prefers `code == "CNSHA"` (exact LOCODE match) to avoid selecting Pudong instead of main port.

---

### `GET https://tracking.gocomet.com/api/v1/public/vessel-schedules`

**Query parameters:**

| Parameter | Type | Description |
|---|---|---|
| `schedule[pol_id]` | string | POL internal UUID |
| `schedule[pod_id]` | string | POD internal UUID |

**Response fields used:**

| Field path | Type | Output col | Notes |
|---|---|---|---|
| `carrier_name` | string | — | Match to config carrier |
| `transit` | float | P — Transit Day | Fall back to `(eta - etd).days` |
| `transshipment` | int | — | Transshipment count |
| `etd` | YYYY-MM-DD | U — Day of ETD from POL; T — CY Closed | T = ETD - 2 days (estimated; free tier has no actual cutoff) |
| `eta` | YYYY-MM-DD | W — Duration POD to Inland | ETA day of week |
| `leg[].vessel_name` | string | S — Vessel / Provider | First leg vessel |
| `leg[].pod.name` | string | R — Transshipment Port | All legs except last, joined with ` / ` |
| `usage_info.used_count` | int | — | Quota tracking (logged only) |
| `usage_info.limit` | int | — | Quota limit (logged only) |

**Example response:**

```json
{
  "data": [
    {
      "carrier_name": "Maersk",
      "transit": 14,
      "transshipment": 1,
      "etd": "2026-06-10",
      "eta": "2026-06-24",
      "leg": [
        {
          "vessel_name": "MAERSK ELBA",
          "service_name": "AEX",
          "voyage_number": "123W",
          "pod": { "name": "Singapore" }
        },
        {
          "vessel_name": "MAERSK KURE",
          "service_name": "AEX2",
          "voyage_number": "456E",
          "pod": { "name": "Laem Chabang" }
        }
      ]
    },
    {
      "carrier_name": "Evergreen",
      "transit": 17,
      "transshipment": 0,
      "etd": "2026-06-12",
      "eta": "2026-06-29",
      "leg": [
        {
          "vessel_name": "EVER LIBRA",
          "service_name": "CES",
          "voyage_number": "0789-003W",
          "pod": { "name": "Laem Chabang" }
        }
      ]
    }
  ],
  "usage_info": {
    "used_count": 1,
    "limit": 3
  }
}
```

> Client parses `data[]` (top-level list), not `data.data[]`. `leg[:-1][].pod.name` = transshipment ports; last leg's pod is the final POD (excluded from col R).

**Aggregation:** Sailings aggregated per carrier — earliest departure in 56-day window. Frequency = count in window.  
**Known error:** JPTYO -> THLCH returns HTTP 422 (no GoComet data for this pair). Handled gracefully as `{}`, cached to avoid retrying.

**Output column summary:**

| Output col | Fields used |
|---|---|
| P — Transit Day | `transit` or `(eta - etd).days` |
| Q — Frequency Weekly | count of sailings in 56-day window |
| R — Transshipment Port | `leg[:-1][].pod.name` joined with ` / ` |
| S — Vessel / Provider | `leg[0].vessel_name` |
| T — CY Closed | `etd - 2 days` (estimated) |
| U — Day of ETD from POL | `etd` -> day of week |
| V — Start Depart POL | Hardcoded `0` |
| W — Duration POD to Inland | `eta` -> day of week |

---

## Xeneta — WAITING FOR API APPROVAL

**Base URL:** `https://api.xeneta.com/v3.0`  
**Auth:** `X-Auth` header  
**Constraint:** Max 31-day date range per request  
**Status:** API approval pending

---

### `GET /ocean/market-rates`

**Output cols:** K (Current Selling 20ft), L (Current Selling 40ft)

Returns market benchmarks: low / median / high (USD/container). Covers all current project routes.

**Example response** (shape inferred from Xeneta API docs — not yet integrated):

```json
{
  "low": 850,
  "median": 1120,
  "high": 1450,
  "currency": "USD",
  "container_type": "40HC",
  "origin": "CNSHA",
  "destination": "THLCH",
  "date_range": {
    "from": "2026-06-01",
    "to": "2026-06-30"
  }
}
```

---

### `GET /ocean/carrier-spread`

**Output cols:** M (New Selling 20ft), N (New Selling 40ft)

Carrier-specific mean rate.

**Confirmed carriers:**

| Carrier | Xeneta ID |
|---|---|
| MAERSK | `maersk_line` |
| ONE | `ocean_network_express` |
| YANG MING | `yang_ming_lines` |

Not available: EVERGREEN, WAN HAI, COSCO, forwarders, OOCL, SITC, NYK.

**Example response** (shape inferred from Xeneta API docs — not yet integrated):

```json
{
  "carrier": "maersk_line",
  "mean_rate": 1230,
  "currency": "USD",
  "container_type": "40HC",
  "origin": "CNSHA",
  "destination": "THLCH",
  "date_range": {
    "from": "2026-06-01",
    "to": "2026-06-30"
  }
}
```

---

### `GET /ocean/schedule-reliability`

**Output cols:** AE (supplement)

**Response fields used:**

| Field | Used for |
|---|---|
| `reliability_percent` | On-time reliability |
| `average_late_arrivals_in_days` | Average delay |

**Confirmed carriers:** MAERSK, ONE, YANG MING.

**Example response** (shape inferred from Xeneta API docs — not yet integrated):

```json
{
  "carrier": "maersk_line",
  "reliability_percent": 72.4,
  "average_late_arrivals_in_days": 3.1,
  "origin": "CNSHA",
  "destination": "THLCH",
  "date_range": {
    "from": "2026-06-01",
    "to": "2026-06-30"
  }
}
```

---

## Portcast — API KEY PENDING SCOPE DEFINITION

**Web:** `https://www.portcast.io/`  
**Auth:** API key (not yet issued — pending test scope definition)  
**Status:** Demo completed 3 Jun 2026 — API key pending

API-first platform. All features (tracking, planning, rate/D&D management) available via API.
Full endpoint spec TBD once API key issued and test scope defined.

**Target output cols:** P, Q, R, S, U, W, AD (tracking/planning — no condition); K-N, X-AC (rate/D&D — conditional on Toyota data input).

---

## Searates — MEETING 4 JUN 2026 2PM MYT

**Web:** `https://www.searates.com/logistics-explorer/`  
**API Docs:** `https://www.searates.com/integrations/api-container-tracking/`  
**Auth:** API key (pending)  
**Status:** WebUI tested; API not yet integrated

Full endpoint spec TBD pending meeting outcome and API access grant.

**Target output cols:** K-N (spot rates — partial CN->TH coverage confirmed via WebUI). X-AC (D&D — TBD at meeting).

---

## Freightos — PIC NO-SHOW 2 JUN 2026, TO RESCHEDULE

**API Docs:** `https://developers.freightos.com/apis`  
**Auth:** API key (pending)  
**Status:** Meeting 2 Jun 2026 — PIC no-show; to reschedule

Full endpoint spec TBD pending API access.

**Target output cols:** M/N (spot rate benchmark).

---

## Freightify — PENDING DEMO

**Web:** `https://www.freightify.com`  
**Auth:** Unknown  
**Status:** Demo booked — awaiting confirmation

Full endpoint spec TBD pending demo.

**Target output cols:** X-AC (D&D candidate — unconfirmed).

---

## Cargorates.ai — WAITING FOR API APPROVAL

**Web:** `https://www.cargorates.ai/`  
**Auth:** Unknown  
**Status:** Contacted — waiting for API approval

No demo or web test conducted. Coverage unknown.

---

## Removed Platforms

### ShippingRates.org — REMOVED 2026-05-29

India-centric — returns `{}` for CN, TH, CA, JP on all endpoints.
`cache/sr/` files orphaned — safe to delete.
See `docs/adr/0001-remove-shippingrates-and-dd-webscraper.md`.

### D&D Web Scraper — REMOVED 2026-05-29

All carrier sites block text extraction.

| Carrier | Blocker |
|---|---|
| MAERSK, ONE | D&D table embedded as PNG image |
| COSCO | JavaScript SPA — empty without JS |
| EVERGREEN, YANG MING | JavaScript-rendered content |
| WAN HAI LINES | DNS resolution failure |

See `docs/adr/0001-remove-shippingrates-and-dd-webscraper.md`.
