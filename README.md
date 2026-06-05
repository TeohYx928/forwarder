# Fowarder — Freight Summary Generator

Generates a `FCL V-V CIF` sheet (Excel and/or JSON) for the configured routes ×
carriers, auto-filling vessel schedule and market-intelligence columns. All data
sources are driven through a uniform **harness layer** so adding a source is a
one-line registry change and the column mapping can be tested offline.

## Setup

```powershell
# 1. Create + activate a virtual environment (Windows PowerShell)
python -m venv .venv
.\.venv\Scripts\Activate.ps1          # if blocked: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned

# 2. Install dependencies
pip install -r requirements.txt
pip install pytest                     # dev-only (tests); not in requirements.txt

# 3. Configure API key
copy .env.example .env                 # then edit .env and set FP_API_KEY=fp_live_...
```

> **venv note**: if `import requests` fails right after install, the base
> interpreter is uv-managed and created a pip-less venv (deps leaked to base).
> Fix: `python -m ensurepip --upgrade` inside the venv, then reinstall.

## Executable scripts

Every runnable entry point in the repo:

```powershell
# --- Main pipeline -> output/Freight_Summary_YYYYMMDD_HHMM.{xlsx,json} ---
python main.py                         # Excel output (default)
python main.py --output json           # JSON output
python main.py --output both           # Excel + JSON in one run
python main.py --refresh               # force-refresh live APIs (burns GoComet quota)
python main.py --output both --refresh

# --- Cache management (do, then exit; no pipeline) ---
python main.py --cache-status                  # list cache files: age / TTL / fresh-or-stale
python main.py --clear-cache                   # delete schedules (default) — burns quota next run
python main.py --clear-cache ports             # delete port-UUID cache (free to refetch)
python main.py --clear-cache all               # delete everything

# --- Harness smoke run (REPLAY: reads GoComet cache, zero network, no quota burn) ---
python -m fowarder.harness.runner      # prints per-route carrier/cell counts

# --- Tests ---
python -m pytest tests -q              # all tests (config + harness contract)
python -m pytest tests/test_harness.py -q   # harness contract tests only
python -m pytest tests/test_config.py -q    # config tests only

# --- Debug utility (requires Playwright, not in requirements.txt) ---
pip install playwright && playwright install chromium
python scripts/debug_gocomet.py        # inspect GoComet page rendering
```

JSON shape: nested `route -> carrier -> auto-filled fields` (native ints, no manual
blank columns). D&D fields (`dem_*`, `det_*`, `comb_*`, `dd_source`) are `null`
pending a live D&D source.

## Architecture

```
main.py
   |
   |-- harness.collect(ROUTES, force=--refresh)         fowarder/harness/
   |      walks SOURCES, skips non-ACTIVE, returns:        base.py     contract (FreightSource, SourceStatus, RouteCtx)
   |      { route_key: { carrier: { col_letter: value } } }  adapters.py wraps each client (non-invasive)
   |                                                          registry.py SOURCES list (register here)
   |   sources:                                               runner.py   collect() + market_indices() + replay
   |     GoCometSource      -> cols P Q R S T U W   (gocomet/client.py)
   |     FreightPulseSource -> cols AD AE + Row 1   (freightpulse/client.py)
   |     DDScraperSource    -> cols X-AC  [STUB]    (dd_scraper/client.py)
   |
   +-- generate_excel(cellmap, indices, path)          fowarder/excel_gen.py -> .xlsx
   +-- generate_json(cellmap, indices, path)           fowarder/json_gen.py  -> .json
```

The generators consume the harness cell map and know nothing about any source.
`market_indices()` supplies the Row-1 banner (FBX/SCFI/WCI) — run-level, outside the
cell map.

### Replay mode

`collect(replay=True)` forbids network egress: GoComet returns only what is already
cached in `cache/scrape/`, FreightPulse is skipped. Use it (or `python -m
fowarder.harness.runner`) to exercise column mapping and output generation without
spending the 3-searches/month GoComet quota. `tests/test_harness.py` asserts zero
network calls in replay.

## Project structure

```
main.py                      Entry point (CLI: --output, --refresh)
fowarder/                    Core package
  harness/                     Uniform source contract + orchestrator
    base.py                      FreightSource Protocol, SourceStatus, RouteCtx
    adapters.py                  GoCometSource, FreightPulseSource, DDScraperSource
    registry.py                  SOURCES list — one place to register a source
    runner.py                    collect(), market_indices(), replay smoke demo
  config.py                    ROUTES, COLUMNS, carrier mappings
  excel_gen.py                 openpyxl workbook builder (consumes cell map)
  json_gen.py                  JSON export (consumes cell map)
  freightpulse/client.py       FreightPulse API (cols AD, AE, Row 1 index)  [ACTIVE]
  gocomet/client.py            GoComet public API (cols P-W schedules)      [ACTIVE]
  dd_scraper/client.py         D&D free time (cols X-AC)                     [STUB — pending live API]
  searates/  freightos/        Stubs — see source folder map in CLAUDE.md
  freightify/ portcast/
  xeneta/    cargorates/
scripts/
  debug_gocomet.py             Inspect GoComet page rendering (needs Playwright)
tests/
  test_config.py               Config sanity
  test_harness.py              Harness contract + replay (no-network) + stub-no-leak
data/                        Reference data files (committed)
docs/                        column_reference.md, ADRs, platform coverage
cache/scrape/                GoComet response cache (gitignored, TTL 30 days)
output/                      Generated Excel/JSON (gitignored)
```

## Adding a new data source

The generators never change — wiring is one line in the registry.

1. Create/complete `fowarder/<platform>/client.py` (cache pattern: see
   `fowarder/gocomet/client.py`).
2. Add an adapter in `fowarder/harness/adapters.py` implementing `FreightSource`
   (`name`, `target_columns`, `status()`, `cells()` -> `{col_letter: value}`).
   Call the client — do not rewrite it.
3. Register it in `fowarder/harness/registry.py` (`SOURCES`).
4. Extend `tests/test_harness.py`.

Promoting a stub to live: implement its `client.py`, flip the adapter's `status()` to
`SourceStatus.ACTIVE`, fill `cells()`. No other file changes.

## Cache

Inspect cache with `python main.py --cache-status`. Clear it with
`python main.py --clear-cache [schedules|ports|all]` (or delete files manually) to
force refresh without `--refresh`:
- `schedules` -> `cache/scrape/sched_*.json` — costs 1 search/route (3/month free tier).
- `ports` -> `cache/scrape/port_uuid_*.json` — free to refetch (UUID lookup, no quota).

## Constraints

- **Windows cp1252 console**: all `print()` output is ASCII only (`->`, `|`).
- **GoComet free tier**: 3 searches/month; schedule cache TTL 720h (30 days).
- **JPTYO -> THLCH**: GoComet has no data (HTTP 422) — handled as `{}`.
- **Forwarders** (DIMERCO, NNR, KWE): no schedule/performance data; cols P-W stay blank.

See `CLAUDE.md` for full guidance, `CONTEXT.md` for the domain glossary, and
`docs/column_reference.md` for the column A-AG spec.
