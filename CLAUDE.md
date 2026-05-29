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

# Generate Freight Summary Excel (uses cache where available)
python main.py

# Force-refresh all API calls (burns GoComet free tier quota)
python main.py --refresh

# Test D&D scraper in isolation
python freightify/dd_scraper.py CA TH --force
python freightify/dd_scraper.py JP TH

# Re-extract contracted D&D from reference Excel (one-time)
python scripts/extract_dd.py
```

Cache directories: `cache/scrape/` (GoComet, TTL 30 days), `cache/sr/` (ShippingRates.org, TTL 7–24h). Delete files to force refresh without `--refresh` flag.

Output files are written to `output/` (gitignored).

## Architecture

```
main.py                       orchestrates all steps -> calls generate_excel()
freightify/config.py          ROUTES, COLUMNS, CARRIER_TO_FP_CODE, FORWARDER_VESSEL_MAP
freightify/clients.py         FreightPulse API + ShippingRates.org API + D&D loaders
freightify/scrapers.py        GoComet public API (no auth needed)
freightify/excel_gen.py       openpyxl workbook builder; calls clients + scrapers per carrier row
freightify/dd_scraper.py      web-scrape published carrier D&D tariffs (CA/JP routes)
data/dd_contracted.json       negotiated D&D terms extracted from reference Excel
data/dd_standard.json         manually-maintained standard published tariffs
scripts/extract_dd.py         one-time script: reads reference Excel -> writes dd_contracted.json
scripts/debug_gocomet.py      debug utility: inspect GoComet page rendering
```

### Data flow per carrier row

```
GoComet API (scrapers.py)          → cols P Q R S T U W  (schedule)
ShippingRates.org (clients.py)     → cols P Q R S T U W  (SR fallback, rarely useful for these routes)
dd_contracted.json  ─┐
dd_standard.json    ─┤ priority    → cols X Y Z AA AB AC  (D&D free time)
dd_scraper.py       ─┘
FreightPulse API (clients.py)      → col AD (Remarks), col AE (TTAP Comment), Row 1 (market index)
```

### D&D priority chain (highest → lowest)

1. `dd_contracted.json` — negotiated terms extracted from reference Excel (CN routes)
2. `dd_standard.json` — manually-maintained published tariffs (CA/JP routes)
3. `dd_scraper.py` — auto-scraped (fallback; most carrier sites block text extraction)
4. Blank

`get_dd_for_carrier()` in `clients.py` implements this. Forwarders (DIMERCO, NNR, KWE) inherit D&D from their vessel carrier via `FORWARDER_VESSEL_MAP` in `config.py`. NYK LINE maps to ONE's tariff (merged 2018) via `_STD_CARRIER_ALIAS` in `dd_scraper.py`.

### Key constraints

- **Windows cp1252 console**: all `print()` output must use ASCII only — no Unicode arrows (`->`), no box-drawing chars. Use `->` and `|` instead.
- **GoComet free tier**: 3 searches/month. Schedule cache TTL is 720h (30 days). Clearing `cache/scrape/sched_*.json` costs one search per route.
- **GoComet Tokyo (JPTYO) -> 422**: GoComet has no data for JPTYO->THLCH. Returns `{}` — handled gracefully.
- **Column offset**: Reference Excel columns start at B (col A is blank spacer). Our output starts at A=1. Reference col B = our col A. See `docs/column_reference.md` for the full mapping.
- **Carrier column I vs forwarders**: config `carriers` list mixes ocean carriers (MAERSK, ONE...) and freight forwarders (DIMERCO, NNR, KWE). FreightPulse has no performance data for forwarders; GoComet never lists them in schedules. Their schedule cols (P-W) will always be blank unless a scraped source returns data for them.

## Configuration

All routes and carriers are in `freightify/config.py`:
- `ROUTES` — add/remove routes or carriers here
- `LOCODE_TO_COUNTRY` — add new ports (UN/LOCODE -> ISO-2)
- `FORWARDER_VESSEL_MAP` — per-route mapping of forwarder -> vessel carrier for D&D inheritance
- `CARRIER_TO_FP_CODE` — FreightPulse carrier codes (shipping lines only)

API key is loaded from the `FP_API_KEY` environment variable (set in `.env`).

## D&D data maintenance

**CN->TH contracted terms**: edit `data/dd_contracted.json` directly. Schema: `{route_key: {carrier: {dem_pol, det_pol, comb_pol, dem_pod, det_pod, comb_pod, vessel_carrier}}}`. `vessel_carrier` is informational only.

**CA/JP->TH standard terms**: edit `data/dd_standard.json`. Same numeric fields; omit or set `null` for unknowns. Entries where all six D&D fields are `null` are skipped by `load_standard_dd()`. Fields prefixed `_` (e.g. `_notes`, `_source`) are metadata and are ignored by the loader.

## Domain glossary

See `CONTEXT.md` for canonical term definitions (Route, POL, POD, Carrier, Final Nominated Carrier, etc.). The Freight Summary sheet is named `FCL V-V CIF`. Output columns A–AG (33 total) match `COLUMNS` list in `config.py`.
