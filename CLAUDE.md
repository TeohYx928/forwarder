# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Running the project

```powershell
# Create + activate venv (Windows PowerShell)
python -m venv .venv
.\.venv\Scripts\Activate.ps1          # if blocked: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned

# Install dependencies
pip install -r requirements.txt
pip install pytest                     # dev-only, not in requirements.txt

# Configure API key
copy .env.example .env                 # then edit .env and set FP_API_KEY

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

> **venv note**: this machine's base Python is uv-managed and creates pip-less venvs.
> If `import requests` fails after install, the deps leaked to the base interpreter —
> re-seed pip into the venv with `python -m ensurepip --upgrade`, then reinstall.

### Executable scripts

| Command | Purpose |
|---|---|
| `python main.py [--output excel\|json\|both] [--refresh]` | Full pipeline -> `output/Freight_Summary_*.{xlsx,json}` |
| `python main.py --cache-status` | List GoComet cache files (age / TTL / fresh-or-stale), then exit. |
| `python main.py --clear-cache [schedules\|ports\|all]` | Delete cached files then exit (default `schedules`). Clearing schedules burns quota next run. |
| `python -m fowarder.harness.runner` | Harness smoke run in **replay mode** (reads GoComet cache, zero network, no quota burn). Prints per-route carrier/cell counts. |
| `python -m pytest tests -q` | Run all tests (config + harness contract). |
| `python -m pytest tests/test_harness.py -q` | Harness contract tests only. |
| `python scripts/debug_gocomet.py` | Inspect GoComet page rendering. Requires Playwright (`pip install playwright && playwright install chromium`) — not in requirements.txt. |

Cache directory: `cache/scrape/` (GoComet, TTL 30 days). Inspect with `--cache-status`;
delete with `--clear-cache` (or remove files manually) to force refresh without `--refresh`.

Output files are written to `output/` (gitignored).

## Architecture

```
main.py                                 entry point -> harness.collect() -> generate_excel() / generate_json()
fowarder/config.py                      ROUTES, COLUMNS, CARRIER_TO_FP_CODE, FORWARDER_VESSEL_MAP
fowarder/harness/                       HARNESS LAYER — uniform contract over all sources
  base.py                                 FreightSource Protocol, SourceStatus, RouteCtx
  adapters.py                             wraps each client behind the contract (NON-INVASIVE)
  registry.py                             SOURCES list — the one place to register a source
  runner.py                               collect() orchestrator + market_indices() + replay
fowarder/excel_gen.py                   openpyxl builder — consumes harness cell map
fowarder/json_gen.py                    JSON export — consumes harness cell map
fowarder/freightpulse/client.py         FreightPulse API (cols AD, AE, Row 1)
fowarder/gocomet/client.py              GoComet public API (cols P-W schedules)
fowarder/dd_scraper/client.py           Stub — D&D live API pending (cols X-AC blank)
scripts/debug_gocomet.py               debug utility: inspect GoComet page rendering
```

### Harness layer

`collect(routes, replay=False, force=False)` walks `registry.SOURCES`, skips any source
whose `status()` is not `ACTIVE`, and returns a nested cell map:

```
{ "CNDLC->THLCH": { "MAERSK": { "P": 29, "Q": 8, "AD": "...", "AE": "..." }, ... }, ... }
```

Keys are column letters (matching the reference Excel / `COLUMNS`). `excel_gen` and
`json_gen` read this map and know nothing about any source. Adapters are non-invasive:
they call the existing `*/client.py` functions unchanged. `market_indices()` returns the
Row-1 banner data (FBX/SCFI/WCI) — run-level, so it sits outside the cell map.

**Replay mode** (`collect(replay=True)`): forbids network egress. GoComet returns only
what is already in `cache/scrape/`; FreightPulse is skipped (no cache layer). Lets you
test column mapping + output generation without burning the 3-searches/month quota.
`tests/test_harness.py` asserts zero network calls in replay.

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

Each stub has a `client.py` documenting the platform, target columns, and blocking reason. See `docs/platform_coverage_0603.md` for full coverage matrix (previous snapshot: `docs/platform_coverage_0602.md`).

### Data flow per carrier row

All sources are driven through the harness (`collect()`); generators read the cell map.

```
GoCometSource     (gocomet/client.py)     -> cols P Q R S T U W  (schedule)
FreightPulseSource (freightpulse/)        -> col AD (Remarks), col AE (TTAP Comment); market_indices() -> Row 1
DDScraperSource   (dd_scraper/client.py)  -> cols X Y Z AA AB AC  -> BLANK (status STUB, skipped)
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

With the harness, the generators never change — wiring is one line in the registry.

1. Create/complete `fowarder/<platform>/client.py` (follow the cache pattern in
   `fowarder/gocomet/client.py` — file-based JSON, TTL).
2. Add an adapter class in `fowarder/harness/adapters.py` implementing the
   `FreightSource` contract: set `name`, `target_columns`, `status()`, and map the
   client output to `{column_letter: value}` in `cells()`. Keep it non-invasive —
   call the client, don't rewrite it.
3. Register the adapter in `fowarder/harness/registry.py` (`SOURCES` list).
4. Update the source folder map table above and add/extend a test in
   `tests/test_harness.py`.

Promoting a stub to live: implement its `client.py`, flip the adapter's `status()`
to `SourceStatus.ACTIVE`, fill `cells()`. Nothing in `main.py` / `excel_gen` / `json_gen`
changes.

## Domain glossary

See `CONTEXT.md` for canonical term definitions (Route, POL, POD, Carrier, Final Nominated Carrier, etc.). The Freight Summary sheet is named `FCL V-V CIF`. Output columns A-AG (33 total) match `COLUMNS` list in `fowarder/config.py`.
