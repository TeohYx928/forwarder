# Changelog

---

## 2026-05-29

### Removed
- **ShippingRates.org client** (`fowarder/shippingrates/`) — India-centric API, returns no data for CN/CA/JP->TH routes. Every call consumed free-tier quota (25 req/month) with zero return.
- **D&D web scraper** (web scraping code from `fowarder/dd_scraper/scraper.py`) — All carrier sites block text extraction. MAERSK and ONE embed D&D tables as PNG images; COSCO/EVERGREEN/YANG MING are JS SPAs; WAN HAI has DNS failure.

See `docs/adr/0001-remove-shippingrates-and-dd-webscraper.md` for full technical details.

### Added
- **`fowarder/dd_scraper/loaders.py`** — Replaces scraper.py. JSON file loaders only (`load_contracted_dd`, `load_standard_dd`, `get_dd_for_carrier`, `fmt_dd_cell`). No HTTP code.
- **`fowarder/portcast/`** — Stub for Portcast AI-powered vessel schedule predictions. Demo / access request pending.
- **`docs/adr/0001-remove-shippingrates-and-dd-webscraper.md`** — Architecture decision record for the removal.
- **`--output` flag** — `main.py` now accepts `--output excel|json|both` (default: `excel`). JSON output is nested by route -> carrier, auto-filled columns only.
- **`fowarder/json_gen.py`** — JSON generator parallel to `excel_gen.py`.

### Changed
- **`main.py`** — Migrated from `sys.argv` raw checks to `argparse`. Pipeline simplified from 7 steps to 2 (Data Extraction -> Generate Output).
- **`fowarder/excel_gen.py`** and **`fowarder/json_gen.py`** — Simplified signatures; removed `dd_by_country`, `raw_schedules`, `standard_dd` params.
- **Repository structure** — Renamed package `freightify/` -> `fowarder/`. Each data source now has its own subfolder.
- **`docs/platform_coverage.md`** — Updated to reflect active/removed/pending platform tiers; added Portcast; removed ShippingRates and web scraper from active section.

---

## 2026-05-28 (initial commit)

### Added
- Initial repository structure with enterprise layout:
  - `fowarder/` package with one subfolder per data source
  - `data/` for reference JSON and Excel files
  - `docs/` for reference documentation
  - `tests/` with smoke tests
  - `cache/` (gitignored) for API response caching
  - `output/` (gitignored) for generated files
  - `.env` + `.env.example` for API key management
  - `.gitignore` excluding cache, output, Claude Code tooling
- Active integrations: FreightPulse API, GoComet public API, D&D JSON loaders
- Evaluated platform stubs: Searates, Freightos, Freightify, Xeneta, Cargorates.ai
