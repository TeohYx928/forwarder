"""
Searates demo Freight Summary (demo mode).

Takes the canned example response bodies embedded in the public Searates
OpenAPI specs (docs.searates.com), runs them through the real client.py
parsers, and maps the parsed values into the reference Freight Summary column
format (cols A-AG, sheet 'FCL V-V CIF') for the 5 config routes.

This is what `python -m fowarder.searates.client --demo` now runs.
(The old spec-info extraction workbook moved to `--api`, see spec_knowledge.py.)

Design (decided via grill-with-docs session 2026-06-05):
- Routes: the 5 config.ROUTES only (extra coverage routes have no carriers).
- Schedule example carriers are COSCO+MSC only; per decision the single
  canonical (fastest) sailing is stamped onto EVERY shipping-line carrier in a
  route. Forwarders (DIMERCO / NNR / KWE) stay blank (never in schedule APIs).
- Example sailing dates are in the past -> rebased to the current window so the
  real _parse_schedules runs unmodified.
- D&D: free-time days from the first rate==0 tier -> POD cols AA/AB only
  (example is type=import). POL (X/Y) and combined (Z/AC) blank.
- FCL rates (M/N): GraphQL, not in the OpenAPI specs -> blank.
- Freight Index: route-level statistics -> Remarks (AD), first row per route.
  TTAP (AE) blank (Searates has no carrier-performance metric).

ASCII-only output (Windows cp1252 console): use -> and | , no Unicode.
"""

import os
from datetime import datetime, timedelta

import requests
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

from fowarder.config import COLUMNS, ROUTES
from fowarder.searates import client as _sr

_THIS_DIR   = os.path.dirname(os.path.abspath(__file__))
_OUTPUT_DIR = os.path.join(_THIS_DIR, "output")
_SPEC_BASE  = "https://docs.searates.com"

# Forwarders never appear in schedule / D&D marketplaces -> always blank P-AC.
_FORWARDERS = {"DIMERCO", "NNR GLOBAL LOGISTICS", "KWE"}

# Spec endpoints whose example bodies feed the demo.
_SCHED_SPEC = ("/spec/schedules-v2-openapi.json",          "/schedules/by-points",        "get")
_DD_SPEC    = ("/spec/demurrage-and-storage-v1-openapi.json", "/container/get-demurrage-data", "post")
_FI_SPEC    = ("/spec/freight-index-v1-openapi.json",      "/calculate",                  "post")


# ---------------------------------------------------------------------------
# SPEC EXAMPLE FETCH
# ---------------------------------------------------------------------------

def _fetch_example(spec_path, path, method, code="200"):
    """Pull the 200 response-body example for one endpoint from its OpenAPI spec."""
    url = _SPEC_BASE + spec_path
    spec = requests.get(url, timeout=30).json()
    op = spec["paths"][path][method]
    content = op["responses"][code]["content"]["application/json"]
    examples = content.get("examples")
    if isinstance(examples, dict) and examples:
        first = next(iter(examples.values()))
        return first.get("value") if isinstance(first, dict) else first
    return content.get("example")


# ---------------------------------------------------------------------------
# SCHEDULE  -> P Q R S T U W
# ---------------------------------------------------------------------------

def _rebase_schedule_items(items):
    """
    Shift every sailing's example dates forward so the earliest ETD lands one
    day after today. Lets the real _parse_schedules (which drops past sailings)
    emit data unchanged. Preserves transit length and day-of-week deltas.
    """
    etds = []
    for it in items:
        dt = _sr._parse_dt((it.get("origin") or {}).get("estimated_date"))
        if dt:
            etds.append(dt)
    if not etds:
        return items
    delta = (datetime.now() + timedelta(days=1)) - min(etds)

    def _shift(node, key):
        if not isinstance(node, dict):
            return
        dt = _sr._parse_dt(node.get(key))
        if dt:
            node[key] = (dt + delta).isoformat()

    for it in items:
        _shift(it.get("origin"), "estimated_date")
        _shift(it.get("destination"), "estimated_date")
        for leg in (it.get("legs") or []):
            _shift(leg.get("departure"), "estimated_date")
            _shift(leg.get("arrival"), "estimated_date")
    return items


def _canonical_schedule(sched_example):
    """
    Parse the rebased schedule example and return ONE canonical schedule dict
    (the fastest sailing) to stamp onto every shipping-line carrier.
    Returns {} if the example yields nothing.
    """
    items = (sched_example or {}).get("data", {}).get("schedules", [])
    items = _rebase_schedule_items(items)
    parsed = _sr._parse_schedules(items)   # {CARRIER: sched_dict}
    if not parsed:
        return {}

    def _transit(entry):
        t = entry.get("transit_days")
        return t if isinstance(t, int) else 9999

    carrier = min(parsed, key=lambda c: (_transit(parsed[c]), c))
    return parsed[carrier]


def _schedule_cells(sched):
    """Map a parsed schedule dict to our column letters P Q R S T U W."""
    if not sched:
        return {}
    return {
        "P": sched.get("transit_days", ""),
        "Q": sched.get("frequency", ""),
        "R": sched.get("transshipment", ""),
        "S": sched.get("vessel", ""),
        "T": sched.get("cy_cutoff_day", ""),
        "U": sched.get("etd_day", ""),
        "W": sched.get("eta_day", ""),
    }


# ---------------------------------------------------------------------------
# D&D  -> AA AB  (POD free-time days)
# ---------------------------------------------------------------------------

def _free_days(tiers):
    """First rate==0 tier -> its untilDay (free-time days). 0 if none."""
    for t in (tiers or []):
        if (t.get("rate", 0) or 0) == 0:
            return t.get("untilDay") if t.get("untilDay") is not None else t.get("sinceDay", 0)
    return 0


def _dd_cells(dd_example):
    """Map the D&D example to POD demurrage/detention free days -> AA, AB."""
    data = (dd_example or {}).get("data", {}) or {}
    dem = _free_days(data.get("demurrage"))
    det = _free_days(data.get("detention"))
    cells = {}
    if dem:
        cells["AA"] = dem
    if det:
        cells["AB"] = det
    return cells


# ---------------------------------------------------------------------------
# FREIGHT INDEX  -> AD  (Remarks, first row per route)
# ---------------------------------------------------------------------------

def _fi_remark(fi_example):
    """One-line Searates Freight Index summary for the Remarks column."""
    data = (fi_example or {}).get("data", {}) or {}
    stats = data.get("statistics", {}) or {}
    title = data.get("title", "FCL index")
    return f"SeaRates FI [{title}]: last ${stats.get('last', 'N/A')}, avg ${stats.get('average', 'N/A')}"


# ---------------------------------------------------------------------------
# CELL MAP
# ---------------------------------------------------------------------------

def build_cellmap():
    """
    Fetch the 3 spec examples live, derive canonical demo cells, and build
    {route_key: {carrier: {col_letter: value}}} for the 5 config routes.
    Also returns the FI remark string (banner / col AD).
    """
    print("  [searates] fetching spec examples (schedule, D&D, freight index) ...")
    sched_ex = _fetch_example(*_SCHED_SPEC)
    dd_ex    = _fetch_example(*_DD_SPEC)
    fi_ex    = _fetch_example(*_FI_SPEC)

    sched_cells = _schedule_cells(_canonical_schedule(sched_ex))
    dd_cells    = _dd_cells(dd_ex)
    fi_remark   = _fi_remark(fi_ex)

    print(f"  [searates] canonical schedule cells: {sched_cells or '(none)'}")
    print(f"  [searates] D&D POD free-time cells:   {dd_cells or '(none)'}")
    print(f"  [searates] freight index remark:      {fi_remark}")

    cellmap = {}
    for route in ROUTES:
        route_key = f"{route['pol_code']}->{route['pod_code']}"
        carrier_map = {}
        for i, carrier in enumerate(route["carriers"]):
            cells = {}
            if carrier.upper() not in _FORWARDERS:
                cells.update(sched_cells)   # P-W
                cells.update(dd_cells)      # AA AB
            if i == 0:
                cells["AD"] = fi_remark     # Remarks on first row only
            carrier_map[carrier] = cells
        cellmap[route_key] = carrier_map
    return cellmap, fi_remark


# ---------------------------------------------------------------------------
# EXCEL OUTPUT  (mirrors fowarder/excel_gen.py styling)
# ---------------------------------------------------------------------------
FILL_INDEX  = PatternFill(start_color="FFF2CC", end_color="FFF2CC", fill_type="solid")
FILL_HEADER = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
FILL_ROUTE  = PatternFill(start_color="BDD7EE", end_color="BDD7EE", fill_type="solid")
FILL_ALT    = PatternFill(start_color="DCE6F1", end_color="DCE6F1", fill_type="solid")
FILL_NONE   = PatternFill(fill_type=None)

FONT_INDEX   = Font(bold=True, italic=True, color="1F4E79", size=10)
FONT_HEADER  = Font(bold=True, color="FFFFFF", size=10)
FONT_DEFAULT = Font(size=10)

ALIGN_CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
ALIGN_TOP    = Alignment(vertical="top", wrap_text=True)
ALIGN_TOP_C  = Alignment(horizontal="center", vertical="top", wrap_text=True)

CENTER_COLS = {11, 12, 13, 14, 16, 17, 20, 21, 22, 24, 25, 26, 27, 28, 29}
COLUMN_WIDTHS = {
    1: 20, 2: 20, 3: 15, 4: 18, 5: 30, 6: 20, 7: 20, 8: 20, 9: 28, 10: 22,
    11: 16, 12: 16, 13: 16, 14: 16, 15: 35, 16: 13, 17: 13, 18: 22, 19: 28,
    20: 14, 21: 14, 22: 16, 23: 22, 24: 15, 25: 15, 26: 20, 27: 15, 28: 15,
    29: 20, 30: 70, 31: 55, 32: 22, 33: 22,
}


def generate_excel(cellmap, banner, output_path):
    """Build the demo Freight Summary (sheet FCL V-V CIF) for config ROUTES."""
    generated_at = datetime.now().strftime("%Y-%m-%d %H:%M")
    wb = Workbook()
    ws = wb.active
    ws.title = "FCL V-V CIF"

    for col_idx, col_name in enumerate(COLUMNS, start=1):
        cell = ws.cell(row=1, column=col_idx, value=col_name)
        cell.font, cell.fill, cell.alignment = FONT_HEADER, FILL_HEADER, ALIGN_CENTER
    ws.row_dimensions[1].height = 30

    row_idx = 2
    for route in ROUTES:
        pol_name  = route["pol_name"]
        pod_name  = route["pod_name"]
        route_key = f"{route['pol_code']}->{route['pod_code']}"
        carrier_cells = cellmap.get(route_key, {})

        for i, carrier in enumerate(route["carriers"]):
            is_first = (i == 0)
            fill = FILL_ROUTE if is_first else (FILL_ALT if row_idx % 2 == 0 else FILL_NONE)
            c = carrier_cells.get(carrier, {})

            row_data = [
                pol_name if is_first else "",   # A
                pod_name if is_first else "",   # B
                "", "", "", "",                  # C D E F
                pol_name, pod_name,              # G H
                carrier, "",                     # I J
                "", "", "", "", "",              # K L M N O
                c.get("P", ""), c.get("Q", ""), c.get("R", ""),     # P Q R
                c.get("S", ""), c.get("T", ""), c.get("U", ""),     # S T U
                0,                               # V (always 0)
                c.get("W", ""),                  # W
                c.get("X", ""), c.get("Y", ""), c.get("Z", ""),     # X Y Z  D&D POL
                c.get("AA", ""), c.get("AB", ""), c.get("AC", ""),  # AA AB AC  D&D POD
                (c.get("AD", "") if is_first else ""),  # AD Remarks (first row)
                c.get("AE", ""),                 # AE TTAP (blank)
                "", "",                          # AF AG
            ]
            for col_idx, value in enumerate(row_data, start=1):
                cell = ws.cell(row=row_idx, column=col_idx, value=value)
                cell.font = FONT_DEFAULT
                cell.fill = fill
                cell.alignment = ALIGN_TOP_C if col_idx in CENTER_COLS else ALIGN_TOP
            row_idx += 1
        row_idx += 1  # blank separator

    ws.insert_rows(1)
    note = ws.cell(row=1, column=1, value=banner)
    note.font, note.fill = FONT_INDEX, FILL_INDEX
    note.alignment = Alignment(horizontal="left", vertical="center")
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(COLUMNS))
    ws.row_dimensions[1].height = 22

    for col_idx, width in COLUMN_WIDTHS.items():
        ws.column_dimensions[get_column_letter(col_idx)].width = width

    ws.freeze_panes = "A3"
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    wb.save(output_path)
    return output_path


# ---------------------------------------------------------------------------
# ENTRY
# ---------------------------------------------------------------------------

def run(output_dir=_OUTPUT_DIR):
    """Demo pipeline: spec examples -> Freight Summary Excel. Returns path."""
    print()
    print("[DEMO MODE]  Searates demo Freight Summary (spec example values, no API key)")
    print(f"             routes: {len(ROUTES)} config routes | source: {_SPEC_BASE}/spec/*.json")

    cellmap, fi_remark = build_cellmap()
    banner = (f"SeaRates DEMO  |  data from OpenAPI spec examples ({_SPEC_BASE})  |  "
              f"generated {datetime.now().strftime('%Y-%m-%d %H:%M')}  |  {fi_remark}")

    stamp = datetime.now().strftime("%Y%m%d_%H%M")
    output_path = os.path.join(output_dir, f"Searates_Demo_Summary_{stamp}.xlsx")
    generate_excel(cellmap, banner, output_path)

    print()
    print(f"  [searates] demo Freight Summary -> {output_path}")
    return output_path


if __name__ == "__main__":
    run()
