# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Running the project

```bash
# Install dependencies
pip install -r requirements.txt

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
```

Cache directory: `cache/scrape/` (GoComet, TTL 30 days). Delete files to force refresh without `--refresh` flag.

Output files are written to `output/` (gitignored).

## Architecture

```
main.py                                 orchestrates all steps -> calls generate_excel() / generate_json()
fowarder/config.py                      ROUTES, COLUMNS, CARRIER_TO_FP_CODE, FORWARDER_VESSEL_MAP
fowarder/excel_gen.py                   openpyxl workbook builder
fowarder/json_gen.py                    JSON export (nested route->carrier)
fowarder/freightpulse/client.py         FreightPulse API (cols AD, AE, Row 1)
fowarder/gocomet/client.py              GoComet public API (cols P-W schedules)
fowarder/dd_scraper/client.py           Stub — D&D live API pending (cols X-AC blank)
scripts/debug_gocomet.py               debug utility: inspect GoComet page rendering
```

### Source folder map (fowarder/)

| Folder | Status | Purpose |
|---|---|---|
| `freightpulse/` | Active | Port congestion, carrier performance, freight indices |
| `gocomet/` | Active | Vessel schedules (transit, frequency, ETD/ETA) |
| `dd_scraper/` | Stub — pending | D&D free time (cols X-AC) — blank until live API integrated |
| `searates/` | Stub — meeting 4 Jun 2026 2pm MYT | Spot rates |
| `freightos/` | Stub — API approval pending | Spot rates |
| `freightify/` | Stub — demo pending | Unknown coverage |
| `portcast/` | Stub — internal confirmation pending | Predictive schedules |
| `xeneta/` | Stub — API approval pending | Rate benchmarks |
| `cargorates/` | Stub — API approval pending | Unknown coverage |

Each stub has a `client.py` documenting the platform, target columns, and blocking reason. See `docs/platform_coverage_0529.md` for full coverage matrix.

### Data flow per carrier row

```
GoComet API (gocomet/client.py)      -> cols P Q R S T U W  (schedule)
FreightPulse API (freightpulse/)     -> col AD (Remarks), col AE (TTAP Comment), Row 1 (market index)
cols X Y Z AA AB AC                  -> BLANK — D&D pending live API (see fowarder/dd_scraper/client.py)
```

### D&D cols X-AC — blank pending live source

Manual JSON sources (`dd_contracted.json`, `dd_standard.json`) removed 2026-05-29 because
they relied on manual updates to the reference Excel outside this tool.
See `docs/adr/0002-remove-manual-dd-data.md`.

Cols X-AC will remain blank until one of these is integrated:
- `fowarder/dd_scraper/client.py` — implement here once live source confirmed
- Candidates: Freightify (demo pending), Searates (meeting 4 Jun 2026 2pm MYT), Xeneta (API pending)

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

## Adding a new data source

1. Create `fowarder/<platform>/` with `__init__.py` and `client.py`
2. Implement client; follow the cache pattern in `fowarder/gocomet/client.py` (file-based JSON, TTL)
3. Wire into `fowarder/excel_gen.py` and `fowarder/json_gen.py` for the target columns
4. Update the source folder map table above

## Domain glossary

See `CONTEXT.md` for canonical term definitions (Route, POL, POD, Carrier, Final Nominated Carrier, etc.). The Freight Summary sheet is named `FCL V-V CIF`. Output columns A-AG (33 total) match `COLUMNS` list in `fowarder/config.py`.
