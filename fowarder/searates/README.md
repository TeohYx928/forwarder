# SeaRates source

SeaRates integration for the Freight Summary pipeline. Covers vessel schedules,
FCL spot rates, demurrage & detention (D&D), and a market freight index.

> **Status: STUB / pending live key.** API key expected **2026-06-09**
> (`SEARATES_API_KEY`, plus `SEARATES_PLATFORM_ID` for FCL rates). Until then the
> live endpoints return nothing; use `--demo` / `--api` (below) which need no key.

## Files

| File | Purpose |
|---|---|
| `client.py` | Live API client — schedule, FCL rates (GraphQL), D&D, freight index. Cache-first (file JSON, per-endpoint TTL). Plus `--probe` / `--demo` / `--api` entry points. |
| `demo_summary.py` | **`--demo`** — maps SeaRates OpenAPI spec *example* values into the reference Freight Summary column format (cols A–AG). No key. |
| `spec_knowledge.py` | **`--api`** — fetches every OpenAPI spec listed in `spec_url.xlsx`, extracts each endpoint's request + response body into a knowledge workbook. No key. |
| `spec_url.xlsx` | Index of SeaRates API sections → OpenAPI spec paths (19 sections, 66 endpoints). Prefix paths with `https://docs.searates.com`. |
| `output/` | Generated workbooks (`Searates_Demo_Summary_*.xlsx`, `Searates_Spec_Knowledge_*.xlsx`). |

## Commands

```powershell
# Demo Freight Summary — spec example values mapped to cols A-AG, 5 config routes
python -m fowarder.searates.client --demo
#   -> output/Searates_Demo_Summary_<YYYYMMDD_HHMM>.xlsx

# API knowledge workbook — all 66 endpoints + their request/response bodies
python -m fowarder.searates.client --api
#   -> output/Searates_Spec_Knowledge_<YYYYMMDD_HHMM>.xlsx

# Coverage map across config + extra routes (cache-first; live once key is set)
python -m fowarder.searates.client

# Raw live API probe, one route — run after the key arrives to verify shapes
python -m fowarder.searates.client --probe
```

Both `--demo` and `--api` fetch the public specs from `docs.searates.com` live
(no caching) and need **no API key**.

## Endpoints → Freight Summary columns

Column letters match the reference Excel / `config.COLUMNS` (`docs/column_reference.md`).

| SeaRates product (spec) | Endpoint | Columns | Notes |
|---|---|---|---|
| Ship Schedules (`schedules-v2`) | `GET /schedules/by-points` | P Q R S T U W | Transit, weekly frequency, transshipment, vessel/service, ETD/ETA day. **CY Closed (T) estimated as ETD−2.** |
| FCL Rates (Logistics Explorer) | `POST /graphql` | M N | Spot 20ft/40ft. **GraphQL — NOT in the OpenAPI specs.** Needs Bearer token. |
| Demurrage & Storage (`demurrage-and-storage-v1`) | `POST /container/get-demurrage-data` | X Y Z AA AB AC | Free-day tiers per port + line + container, import(POD)/export(POL). Combined cols derived. |
| Freight Index (`freight-index-v1`) | `POST /calculate` | AD (Remarks) | Market benchmark index per lane — **not** a carrier selling rate. |

See `output/Coverage_Report_Searates_*.xlsx` (built by
`scripts/generate_searates_coverage_report.py`) for the full per-product
coverage matrix.

## `--demo` design (decided 2026-06-05)

`demo_summary.py` takes the single canned example response embedded in each
public OpenAPI spec, runs it through the real `client.py` parsers, and maps the
result into the reference column format. Key choices:

- **Routes:** the 5 `config.ROUTES` only (extra coverage routes have no carriers).
- **Carrier attribution:** the schedule example carries only COSCO + MSC, so the
  single canonical (fastest) sailing is stamped onto **every shipping-line
  carrier** in a route. **Forwarders** (DIMERCO / NNR / KWE) stay blank — they
  never appear in public schedule APIs.
- **Date rebasing:** example sailing dates are in the past, so they are shifted
  forward to the current window — letting the real `_parse_schedules` (which
  drops past sailings) run unmodified.
- **D&D:** free-time days from the first `rate==0` tier → POD cols (AA/AB) only
  (example is `type=import`). POL and combined cols stay blank.
- **FCL rates (M/N):** blank — GraphQL product, no spec example exists.
- **Freight Index → Remarks (AD):** first row per route. TTAP (AE) blank
  (SeaRates has no carrier-performance metric).

## Cache (live mode)

File-based JSON in `cache/scrape/`, prefix `sr_*`. TTLs (hours): schedule 168,
rates 48, D&D 720, freight index 48, IDs 8760, token 23. Inspect via
`client.cache_status()`.

## After the key arrives (2026-06-09)

1. Set `SEARATES_API_KEY` (+ `SEARATES_PLATFORM_ID`) in `.env`.
2. Run `python -m fowarder.searates.client --probe` — dumps raw responses and the
   dictionary endpoints needed to fill the `TODO` constants in `client.py`
   (`_LOCODE_TO_POINT_ID`, `_FI_FCL_TYPE_ID`, `_FI_UNIT_TYPE_ID`, `_DD_CONTAINER_IDS`).
3. Promote the source: add a SeaRates adapter in `fowarder/harness/adapters.py`,
   flip its `status()` to `ACTIVE`, register it in `registry.py` (see the harness
   section of the root `CLAUDE.md`).
