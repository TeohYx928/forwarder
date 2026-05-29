# Freightify — Freight Summary Excel Generator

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
# Normal run (uses cache where available)
python main.py

# Force-refresh all API calls (burns GoComet free tier quota)
python main.py --refresh
```

Output file is written to `output/Freight_Summary_YYYYMMDD_HHMM.xlsx`.

## One-time / maintenance scripts

```bash
# Re-extract contracted D&D from reference Excel
python scripts/extract_dd.py

# Test D&D scraper in isolation
python freightify/dd_scraper.py CA TH --force
python freightify/dd_scraper.py JP TH

# Debug GoComet page rendering (requires Playwright)
python scripts/debug_gocomet.py
```

## Project structure

```
freightify/          Core Python package
scripts/             One-time and debug utilities
data/                Reference data files (committed)
  dd_contracted.json   Negotiated CN->TH D&D terms
  dd_standard.json     Published CA/JP->TH D&D tariffs
  dd_images/           Carrier tariff screenshots
docs/                Reference documentation
  column_reference.md  Full column A-AG spec
  API_Data_Summary.md  FreightPulse data mapping
tests/               Smoke tests
cache/               API cache (gitignored)
  scrape/              GoComet cache (TTL 30 days)
  sr/                  ShippingRates.org cache (TTL 7-24h)
output/              Generated Excel files (gitignored)
```

## Cache

Delete cache files to force refresh without `--refresh` flag:
- GoComet: `cache/scrape/sched_*.json` (costs 1 search/route from free tier)
- ShippingRates: `cache/sr/` (costs API quota)

## D&D data maintenance

- **CN->TH contracted terms**: edit `data/dd_contracted.json` directly
- **CA/JP->TH standard terms**: edit `data/dd_standard.json`
- See `CONTEXT.md` for domain glossary and `docs/column_reference.md` for column spec
