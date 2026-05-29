# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Running the project

```bash
# Install dependencies
pip install -r requirements.txt
# Optional (Playwright for JS-heavy carrier D&D pages):
pip install playwright && playwright install chromium

# Configure API key
cp .env.example .env   # then edit .env and set FP_API_KEY

# Generate Freight Summary Excel (default)
python main.py

# Generate JSON output
python main.py --output json

# Generate both Excel and JSON
python main.py --output both

# Force-refresh all API calls (burns GoComet free tier quota)
python main.py --refresh
python main.py --output json --refresh

# Test D&D scraper in isolation
python fowarder/dd_scraper/scraper.py CA TH --force
python fowarder/dd_scraper/scraper.py JP TH

# Re-extract contracted D&D from reference Excel (one-time)
python scripts/extract_dd.py
```

Cache directories: `cache/scrape/` (GoComet, TTL 30 days), `cache/sr/` (ShippingRates.org, TTL 7-24h). Delete files to force refresh without `--refresh` flag.

Output files are written to `output/` (gitignored).

## Architecture

```
main.py                                 orchestrates all steps -> calls generate_excel()
fowarder/config.py                      ROUTES, COLUMNS, CARRIER_TO_FP_CODE, FORWARDER_VESSEL_MAP
fowarder/excel_gen.py                   openpyxl workbook builder
fowarder/freightpulse/client.py         FreightPulse API (cols AD, AE, Row 1)
fowarder/gocomet/client.py              GoComet public API (cols P-W schedules)
fowarder/shippingrates/client.py        ShippingRates.org API (D&D + schedule fallback)
fowarder/dd_scraper/scraper.py          carrier website scraper + D&D JSON loaders + priority resolver
data/dd_contracted.json                 negotiated D&D terms extracted from reference Excel
data/dd_standard.json                   manually-maintained standard published tariffs
scripts/extract_dd.py                   one-time script: reads reference Excel -> writes dd_contracted.json
scripts/debug_gocomet.py               debug utility: inspect GoComet page rendering
```

### Source folder map (fowarder/)

| Folder | Status | Purpose |
|---|---|---|
| `freightpulse/` | Active | Port congestion, carrier performance, freight indices |
| `gocomet/` | Active | Vessel schedules (transit, frequency, ETD/ETA) |
| `shippingrates/` | Active | D&D free days + vessel schedules (India-centric) |
| `dd_scraper/` | Active | Web scraper for carrier D&D pages + JSON data loaders |
| `searates/` | Stub | Spot rates — API approval pending |
| `freightos/` | Stub | Spot rates — API approval pending |
| `freightify/` | Stub | Unknown coverage — demo meeting pending |
| `xeneta/` | Stub | Rate benchmarks — research only, no API access |
| `cargorates/` | Stub | Unknown — platform not found online |

Each stub has a `client.py` with a docstring describing the platform, target columns, and blocking reason. See `docs/platform_coverage.md` for full coverage matrix.

### Data flow per carrier row

```
GoComet API (gocomet/client.py)          -> cols P Q R S T U W  (schedule)
ShippingRates.org (shippingrates/)       -> cols P Q R S T U W  (SR fallback, no data for current routes)
dd_contracted.json  -|
dd_standard.json    -| priority          -> cols X Y Z AA AB AC  (D&D free time)
dd_scraper/scraper  -|
FreightPulse API (freightpulse/)         -> col AD (Remarks), col AE (TTAP Comment), Row 1 (market index)
```

### D&D priority chain (highest -> lowest)

1. `data/dd_contracted.json` — negotiated terms from reference Excel (CN routes)
2. `data/dd_standard.json` — manually-maintained published tariffs (CA/JP routes)
3. `fowarder/dd_scraper/scraper.py` — auto-scraped (fallback; all carrier sites currently blocked)
4. Blank

`get_dd_for_carrier()` in `fowarder/dd_scraper/scraper.py` implements this. Forwarders (DIMERCO, NNR, KWE) inherit D&D from their vessel carrier via `FORWARDER_VESSEL_MAP` in `config.py`. NYK LINE maps to ONE's tariff (merged 2018) via `_STD_CARRIER_ALIAS` in `dd_scraper/scraper.py`.

### Key constraints

- **Windows cp1252 console**: all `print()` output must use ASCII only — no Unicode arrows, no box-drawing chars. Use `->` and `|` instead.
- **GoComet free tier**: 3 searches/month. Schedule cache TTL is 720h (30 days). Clearing `cache/scrape/sched_*.json` costs one search per route.
- **GoComet Tokyo (JPTYO) -> 422**: GoComet has no data for JPTYO->THLCH. Returns `{}` — handled gracefully.
- **Column offset**: Reference Excel columns start at B (col A is blank spacer). Our output starts at A=1. See `docs/column_reference.md` for the full mapping.
- **Carrier column I vs forwarders**: `carriers` list mixes ocean carriers (MAERSK, ONE...) and freight forwarders (DIMERCO, NNR, KWE). FreightPulse has no performance data for forwarders; GoComet never lists them. Their schedule cols (P-W) will always be blank.

## Configuration

All routes and carriers are in `fowarder/config.py`:
- `ROUTES` — add/remove routes or carriers here
- `LOCODE_TO_COUNTRY` — add new ports (UN/LOCODE -> ISO-2)
- `FORWARDER_VESSEL_MAP` — per-route mapping of forwarder -> vessel carrier for D&D inheritance
- `CARRIER_TO_FP_CODE` — FreightPulse carrier codes (shipping lines only)

API key is loaded from the `FP_API_KEY` environment variable (set in `.env`).

## D&D data maintenance

**CN->TH contracted terms**: edit `data/dd_contracted.json` directly. Schema: `{route_key: {carrier: {dem_pol, det_pol, comb_pol, dem_pod, det_pod, comb_pod, vessel_carrier}}}`. `vessel_carrier` is informational only.

**CA/JP->TH standard terms**: edit `data/dd_standard.json`. Same numeric fields; omit or set `null` for unknowns. Entries where all six D&D fields are `null` are skipped by `load_standard_dd()`. Fields prefixed `_` (e.g. `_notes`, `_source`) are metadata and are ignored by the loader.

## Adding a new data source

1. Create `fowarder/<platform>/` with `__init__.py` and `client.py`
2. Implement client; follow the cache pattern in `gocomet/client.py` (file-based JSON, TTL)
3. Wire into `fowarder/excel_gen.py` for the target columns
4. Update the source folder map table above

## Domain glossary

See `CONTEXT.md` for canonical term definitions (Route, POL, POD, Carrier, Final Nominated Carrier, etc.). The Freight Summary sheet is named `FCL V-V CIF`. Output columns A-AG (33 total) match `COLUMNS` list in `fowarder/config.py`.
