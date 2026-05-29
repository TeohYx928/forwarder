# Remove manually-sourced D&D data — cols X-AC left blank pending live API

D&D free-time data (cols X-AC) was previously populated from two manually-maintained
JSON files: `dd_contracted.json` (extracted from the reference Excel via `extract_dd.py`)
and `dd_standard.json` (hand-edited published tariffs). Both were removed so that
cols X-AC are only ever filled by live data sources — APIs or web scraping.

## Why

The JSON files were sourced from the reference Excel, which is owned and updated by
the logistics team outside this tool. Pulling from it creates a hidden dependency:
the tool silently serves stale data whenever the reference Excel changes without
a corresponding `extract_dd.py` re-run. Relying on manually-maintained files also
defeats the purpose of automation.

## Considered options

- Keep JSON loaders as the authoritative D&D source (rejected — manual coupling)
- Keep JSON as fallback behind live API (rejected — fallback to stale data is worse
  than blank; blank makes the gap visible and actionable)
- Leave cols X-AC blank until a live source is integrated (accepted)

## Consequences

Cols X-AC are blank in all output until a live D&D API is wired in.
`fowarder/dd_scraper/` remains as a stub marking where that client belongs.
Candidates: Freightify (demo pending), Searates (meeting 4 Jun 2026), Xeneta (API pending).
