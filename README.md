# Fowarder — Freight Summary Excel Generator

Generates a `FCL V-V CIF` Excel sheet for 5 routes x 6 carriers with auto-filled
schedule, D&D free-time, and market intelligence data.

## Setup

```bash
# 1. Clone and install dependencies
pip install -r requirements.txt

# 2. Optional: Playwright for JS-heavy carrier D&D pages
pip install playwright && playwright install chromium

# 3. Configure API key
cp .env.example .env
# Edit .env and set FP_API_KEY=fp_live_...
```

## Usage

```bash
# Excel output (default)
python main.py

# JSON output
python main.py --output json

# Both Excel and JSON in one run
python main.py --output both

# Force-refresh all API calls (burns GoComet free tier quota)
python main.py --refresh
python main.py --output json --refresh
```

Output: `output/Freight_Summary_YYYYMMDD_HHMM.xlsx` and/or `.json`

JSON shape: nested `route -> carrier -> auto-filled fields` (raw integers, no manual blank columns).
`dd_source` field indicates data origin: `contracted`, `std`, or `null`.

## Data pipeline

```
python main.py [--output excel|json|both] [--refresh]
        |
        |-- Step 1: Data Extraction
        |   |
        |   |-- 1.1 FreightPulse API -----------------------> cols AD, AE, Row 1
        |   |   fowarder/freightpulse/client.py               port congestion,
        |   |   GET /port-congestion                          carrier performance,
        |   |   GET /carriers                                 freight indices
        |   |   GET /disruptions
        |   |   GET /freight-rates
        |   |
        |   |-- 1.2 GoComet public API ---------------------> cols P Q R S T U W
        |   |   fowarder/gocomet/client.py                    transit, frequency,
        |   |   GET /api/v1/ports (UUID lookup)               transshipment, vessel,
        |   |   GET /api/v1/public/vessel-schedules           ETD/ETA day of week
        |   |                                                 cache: 30 days (3/month limit)
        |   |
        |   +-- 1.3 D&D loaders (JSON files) --------------> cols X Y Z AA AB AC
        |       fowarder/dd_scraper/loaders.py               priority chain:
        |       get_dd_for_carrier()                          1. data/dd_contracted.json
        |                                                     2. data/dd_standard.json
        |                                                     3. blank
        |
        +-- Step 2: Generate output
            fowarder/excel_gen.py -> output/Freight_Summary_YYYYMMDD_HHMM.xlsx
            fowarder/json_gen.py  -> output/Freight_Summary_YYYYMMDD_HHMM.json


Tried — no data returned for current routes (CN/CA/JP -> TH):

  [x] ShippingRates.org    POST /api/dd/compare            India-centric, returns {} for all current countries
  [x] ShippingRates.org    GET  /api/vessel-schedule-options  no sailings for any configured route pair
  [x] D&D web scraper      carrier websites (MAERSK, ONE,  all blocked: PNG images / JS SPAs / DNS failure
                           COSCO, EVERGREEN, YANG MING,    see docs/adr/0001-remove-shippingrates-and-dd-webscraper.md
                           WAN HAI LINES)

Pending — access request / demo not yet completed:

  [ ] Searates             fowarder/searates/client.py     API approval pending; target cols M/N (spot rates)
  [ ] Freightify           fowarder/freightify/client.py   Demo meeting booked; column coverage unknown
  [ ] Portcast             fowarder/portcast/client.py     Demo pending; target cols P-W (predictive schedules)
```

## Project structure

```
fowarder/                    Core package — one subfolder per data source
  freightpulse/client.py       FreightPulse API (cols AD, AE, Row 1 index)
  gocomet/client.py            GoComet public API (cols P-W schedules)
  dd_scraper/loaders.py        D&D JSON loaders + priority resolver
  searates/client.py           Stub — API approval pending (target: cols M/N spot rates)
  freightos/client.py          Stub — API approval pending (target: cols M/N spot rates)
  freightify/client.py         Stub — demo meeting pending (coverage unknown)
  portcast/client.py           Stub — demo pending (target: cols P-W predictive schedules)
  xeneta/client.py             Stub — research only, no API access (target: cols K-N, AE)
  cargorates/client.py         Stub — platform not found online
  config.py                    ROUTES, COLUMNS, carrier mappings
  excel_gen.py                 openpyxl workbook builder
scripts/                     One-time and debug utilities
  extract_dd.py                Re-extract contracted D&D from reference Excel
  debug_gocomet.py             Inspect GoComet page rendering (requires Playwright)
data/                        Reference data files (committed to git)
  dd_contracted.json           Negotiated CN->TH D&D terms
  dd_standard.json             Published CA/JP->TH D&D tariffs
  dd_images/                   Carrier tariff screenshots
docs/                        Reference documentation
  column_reference.md          Full column A-AG spec
  API_Data_Summary.md          FreightPulse data mapping
  platform_coverage.md         All 9 platforms — coverage matrix + integration status
tests/                       Smoke tests
cache/                       API response cache (gitignored)
  scrape/                      GoComet cache (TTL 30 days)
  sr/                          ShippingRates.org cache (TTL 7-24h)
output/                      Generated Excel files (gitignored)
```

## One-time / maintenance scripts

```bash
# Re-extract contracted D&D from reference Excel
python scripts/extract_dd.py

# Test D&D scraper in isolation
python fowarder/dd_scraper/scraper.py CA TH --force
python fowarder/dd_scraper/scraper.py JP TH

# Debug GoComet page rendering (requires Playwright)
python scripts/debug_gocomet.py
```

## Cache

Delete cache files to force refresh without `--refresh` flag:
- GoComet: `cache/scrape/sched_*.json` — costs 1 search/route (3/month free tier)
- ShippingRates: `cache/sr/` — costs API quota (25 req/month free tier)

## D&D data maintenance

- **CN->TH contracted terms**: edit `data/dd_contracted.json` directly
- **CA/JP->TH standard terms**: edit `data/dd_standard.json`
- See `CONTEXT.md` for domain glossary and `docs/column_reference.md` for column spec

## Adding a new data source

1. Create `fowarder/<platform>/` with `__init__.py` and `client.py`
2. Follow the cache pattern in `fowarder/gocomet/client.py`
3. Wire into `fowarder/excel_gen.py` for the target columns
4. See `docs/platform_coverage.md` for which columns each evaluated platform targets
