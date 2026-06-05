"""
SeaRates freight-source coverage report.

Scope override (user): focus on SeaRates only. Rows = SeaRates API product
sections (from the spec-knowledge workbook), mapped to the reference Freight
Summary columns B-AH. Coverage is grounded in the actual OpenAPI spec response
bodies (Searates_Spec_Knowledge_*.xlsx), NOT web guessing.

Lane policy: the specs prove a data TYPE exists, but our specific lanes
(Dalian/Nansha/Shanghai CN, Vancouver CA, Tokyo JP -> Laemchabang TH) and the
12-carrier set are unverified until the live key (expected 2026-06-09). Such
columns are marked 'Not tested'. 'Partial' = provided but with a confirmed
limitation (estimated / derived / benchmark-only). 'No' = confirmed absent.

Reference workbook: fowarder/searates/output/Searates_Spec_Knowledge_20260605_1522.xlsx
ASCII-only console output (Windows cp1252).
"""

import os
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import column_index_from_string

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_DATE = "2026-06-05"
_OUT  = os.path.join(_ROOT, "output", "Coverage_Report_Searates_20260605.xlsx")

# ---------------------------------------------------------------------------
# COLUMN DEFINITIONS  (reference Freight Summary, cols B-AH)
# (letter, group, sub-header)
# ---------------------------------------------------------------------------
COLDEFS = [
    ("B",  "Route Identity",         "Port Of Loading"),
    ("C",  "Route Identity",         "Port Of Discharge"),
    ("D",  "Route Identity",         "Shipping Cal. Control"),
    ("E",  "Route Identity",         "WisE Route ID"),
    ("F",  "Route Identity",         "WisE Route Desc"),
    ("G",  "Route Identity",         "Forecast 6 months"),
    ("H",  "Route Identity",         "Port Of Loading (Ref)"),
    ("I",  "Route Identity",         "Port Of Discharge (Ref)"),
    ("J",  "Route Identity",         "Carriers"),
    ("K",  "Route Identity",         "Final Nominated Carrier"),
    ("L",  "Freight (All-in Rates)", "Current Selling 20ft"),
    ("M",  "Freight (All-in Rates)", "Current Selling 40ft"),
    ("N",  "Freight (All-in Rates)", "New Selling 20ft"),
    ("O",  "Freight (All-in Rates)", "New Selling 40ft"),
    ("P",  "Freight (All-in Rates)", "Freight condition"),
    ("Q",  "Shipping Detail",        "Transit day"),
    ("R",  "Shipping Detail",        "Frequency weekly"),
    ("S",  "Shipping Detail",        "Transshipment Port"),
    ("T",  "Shipping Detail",        "Other's Vessel/Service"),
    ("U",  "Shipping Detail",        "CY Closed"),
    ("V",  "Shipping Detail",        "Day of ETD fr POL"),
    ("W",  "Shipping Detail",        "Start Depart fr POL"),
    ("X",  "Shipping Detail",        "Duration POD to inland"),
    ("Y",  "Free Time",              "Demurrage (POL)"),
    ("Z",  "Free Time",              "Detention (POL)"),
    ("AA", "Free Time",              "Combined DEM+DET (POL)"),
    ("AB", "Free Time",              "Demurrage (POD)"),
    ("AC", "Free Time",              "Detention (POD)"),
    ("AD", "Free Time",              "Combined DEM+DET (POD)"),
    ("AE", "Remarks",                "Remarks"),
    ("AF", "TTAP Comment",           "TTAP Comment"),
    ("AG", "Importer Comment",       "Importer Comment"),
    ("AH", "Exporter Comment",       "Exporter Comment"),
]
LETTERS = [c[0] for c in COLDEFS]

# ---------------------------------------------------------------------------
# COVERAGE MATRIX  (status per SeaRates product per column)
# ---------------------------------------------------------------------------
# Common statuses applied to every product row:
#   Auto (config): route identity from config.py + hardcoded W=0
#   Blank: WisE internal (D/E/F/K) + manual stakeholder comments (AG/AH)
#   No (AF): no SeaRates spec product provides carrier on-time performance
COMMON = {}
for c in ("B", "C", "G", "H", "I", "J", "W"):
    COMMON[c] = "Auto (config)"
for c in ("D", "E", "F", "K", "AG", "AH"):
    COMMON[c] = "Blank"
COMMON["AF"] = "No"

# Per-product data-column overrides (grounded in spec response bodies):
PRODUCTS = [
    ("Ship Schedules", "schedules-v2-openapi.json (9 eps)", {
        "Q": "Not tested",   # transit_time field
        "R": "Not tested",   # derive count of sailings -> weekly frequency
        "S": "Not tested",   # legs[].departure.port_locode (transshipment)
        "T": "Not tested",   # legs[].vessel_name / service_name
        "U": "Partial",      # CY cutoff NOT in API -> estimated as ETD-2
        "V": "Not tested",   # origin.estimated_date -> ETD weekday
        "X": "Partial",      # POD arrival day only; no inland leg
    }),
    ("Freight Index", "freight-index-v1-openapi.json (9 eps)", {
        "L": "Partial",      # market benchmark index, not carrier selling rate
        "M": "Partial",
        "N": "Partial",
        "O": "Partial",
        "AE": "Not tested",  # market index -> Remarks commentary
    }),
    ("RMS (Rate Management)", "rms-v1-openapi.json (7 eps)", {
        "L": "Not tested",   # CRUD store can hold FCL 20/40 rates...
        "M": "Not tested",   # ...but it's a rate manager, not a market feed
        "N": "Not tested",
        "O": "Not tested",
        "P": "Not tested",   # rate record can carry surcharge/condition fields
    }),
    ("Demurrage & Storage", "demurrage-and-storage-v1-openapi.json (5 eps)", {
        "Y":  "Not tested",  # export (POL) demurrage free-day tiers
        "Z":  "Not tested",  # export (POL) detention
        "AA": "Partial",     # combined = derived sum, not native field
        "AB": "Not tested",  # import (POD) demurrage
        "AC": "Not tested",  # import (POD) detention
        "AD": "Partial",     # combined derived
    }),
]


def row_status(overrides):
    """Merge COMMON + this product's overrides -> {letter: status}."""
    merged = dict(COMMON)
    merged.update(overrides)
    return merged


# ---------------------------------------------------------------------------
# STYLING
# ---------------------------------------------------------------------------
STATUS_FILL = {
    "Active":        "C6EFCE",
    "Partial":       "FFEB9C",
    "Not tested":    "BDD7EE",
    "Unknown":       "D9D9D9",
    "No":            "FFC7CE",
    "Auto (config)": "FFFFFF",
    "Blank":         "FFFFFF",
    "":              "FFFFFF",
}
STATUS_ITALIC = {"Auto (config)"}

FILL_TITLE  = PatternFill("solid", fgColor="1F4E79")
FILL_GROUP  = PatternFill("solid", fgColor="D0E4F7")
FILL_LETTER = PatternFill("solid", fgColor="F2F2F2")

FONT_TITLE  = Font(bold=True, color="FFFFFF", size=14)
FONT_SCOPE  = Font(italic=True, size=10)
FONT_GROUP  = Font(bold=True, size=9)
FONT_LETTER = Font(italic=True, size=8)
FONT_SRC    = Font(bold=True, size=10)
FONT_CELL   = Font(size=9)
FONT_CELL_I = Font(size=9, italic=True)

C  = Alignment(horizontal="center", vertical="center", wrap_text=True)
CL = Alignment(horizontal="left",   vertical="center", wrap_text=True)
THIN = Side(style="thin", color="BFBFBF")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def _fill(status):
    return PatternFill("solid", fgColor=STATUS_FILL.get(status, "FFFFFF"))


# ---------------------------------------------------------------------------
# BUILD
# ---------------------------------------------------------------------------

def build():
    wb = Workbook()
    ws = wb.active
    ws.title = "Coverage Report"

    last_col = column_index_from_string("AH")  # 34
    col_for = {L: column_index_from_string(L) for L in LETTERS}

    # Row 1 -- title
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=last_col)
    t = ws.cell(row=1, column=1, value=f"Freight Source Coverage Report (SeaRates) -- {_DATE}")
    t.font, t.fill, t.alignment = FONT_TITLE, FILL_TITLE, CL
    ws.row_dimensions[1].height = 24

    # Row 2 -- scope
    scope = ("Scope: POL Dalian/Nansha/Shanghai (CN), Vancouver (CA), Tokyo (JP)  |  "
             "POD Laemchabang (TH)  |  Source: SeaRates OpenAPI specs (docs.searates.com)  |  "
             "grounded in Searates_Spec_Knowledge_20260605_1522.xlsx")
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=last_col)
    s2 = ws.cell(row=2, column=1, value=scope)
    s2.font, s2.alignment = FONT_SCOPE, CL
    ws.row_dimensions[2].height = 28

    # Col A header (merged rows 3-5)
    ws.merge_cells(start_row=3, start_column=1, end_row=5, end_column=1)
    a = ws.cell(row=3, column=1, value="Freight Source")
    a.font, a.fill, a.alignment, a.border = FONT_GROUP, FILL_GROUP, C, BORDER

    # Row 3 -- group headers (contiguous merged spans)
    groups = []
    start = 0
    for i in range(1, len(COLDEFS) + 1):
        if i == len(COLDEFS) or COLDEFS[i][1] != COLDEFS[start][1]:
            groups.append((COLDEFS[start][1], COLDEFS[start][0], COLDEFS[i - 1][0]))
            start = i
    for label, c0, c1 in groups:
        i0, i1 = col_for[c0], col_for[c1]
        if i0 != i1:
            ws.merge_cells(start_row=3, start_column=i0, end_row=3, end_column=i1)
        g = ws.cell(row=3, column=i0, value=label)
        g.font, g.alignment = FONT_GROUP, C
        for ci in range(i0, i1 + 1):
            ws.cell(row=3, column=ci).fill = FILL_GROUP
            ws.cell(row=3, column=ci).border = BORDER

    # Row 4 -- sub-headers ; Row 5 -- letter labels
    for letter, _grp, sub in COLDEFS:
        ci = col_for[letter]
        sc = ws.cell(row=4, column=ci, value=sub)
        sc.font, sc.fill, sc.alignment, sc.border = FONT_GROUP, FILL_GROUP, C, BORDER
        lc = ws.cell(row=5, column=ci, value=letter)
        lc.font, lc.fill, lc.alignment, lc.border = FONT_LETTER, FILL_LETTER, C, BORDER
    ws.row_dimensions[4].height = 42

    # Rows 6+ -- one row per SeaRates product
    counts = {}
    r = 6
    for name, _spec, overrides in PRODUCTS:
        src = ws.cell(row=r, column=1, value=name)
        src.font, src.fill, src.alignment, src.border = FONT_SRC, FILL_LETTER, CL, BORDER
        status_map = row_status(overrides)
        for letter, _g, _s in COLDEFS:
            ci = col_for[letter]
            st = status_map.get(letter, "")
            cell = ws.cell(row=r, column=ci, value=st)
            cell.fill = _fill(st)
            cell.font = FONT_CELL_I if st in STATUS_ITALIC else FONT_CELL
            cell.alignment, cell.border = C, BORDER
            counts[st] = counts.get(st, 0) + 1
        r += 1

    # Legend
    r += 1
    ws.cell(row=r, column=1, value="Legend").font = FONT_SRC
    r += 1
    legend = [
        ("Active",        "Provides this data for the target lanes/carriers (verified)"),
        ("Partial",       "Provided but limited: estimated, derived, or market-benchmark only"),
        ("Not tested",    "Spec proves the data type; our CN/CA/JP->TH lanes unverified (no live key yet)"),
        ("Unknown",       "Cannot determine from available evidence"),
        ("No",            "Confirmed not provided by any SeaRates spec product"),
        ("Auto (config)", "Filled from config.py / hardcoded, not from SeaRates"),
        ("Blank",         "WisE-internal or manual stakeholder field; no source"),
    ]
    for status, meaning in legend:
        sw = ws.cell(row=r, column=2, value=status)
        sw.fill = _fill(status)
        sw.font = FONT_CELL_I if status in STATUS_ITALIC else FONT_CELL
        sw.alignment, sw.border = C, BORDER
        ws.merge_cells(start_row=r, start_column=4, end_row=r, end_column=14)
        m = ws.cell(row=r, column=4, value=meaning)
        m.font, m.alignment = FONT_CELL, CL
        r += 1

    # Notes
    r += 1
    ws.cell(row=r, column=1,
            value="Research notes (grounded in OpenAPI spec response bodies)").font = FONT_SRC
    r += 1
    notes = [
        "Ship Schedules (cols Q-X): by-points returns transit_time, sailings list (-> weekly "
        "frequency), legs[] (transshipment port_locode + vessel_name/service_name), and "
        "origin/destination estimated_date (-> ETD/ETA weekday). CY Closed (U) is NOT in the API "
        "-> estimated as ETD-2 (Partial). Duration POD->inland (X) covers POD arrival only, no "
        "inland leg (Partial). Lanes unverified until live key (2026-06-09).",
        "Freight Index (cols L-O, AE): /calculate returns a market FREIGHT INDEX (USD per lane), "
        "NOT a carrier-specific selling rate -> L-O Partial (benchmark only); best mapped to "
        "Remarks (AE). Spec example statistics are placeholder zeros.",
        "RMS / Rate Management (cols L-O, P): a rate-store CRUD (index/add/show/update/delete) for "
        "YOUR OWN rates, with shipping-type + carrier dictionaries. It can hold FCL 20/40 rates "
        "and surcharge conditions, but does not SOURCE market/carrier quotes for our lanes -> Not "
        "tested. The true spot-rate product (Logistics Explorer GraphQL) is NOT in the OpenAPI "
        "spec set.",
        "Demurrage & Storage (cols Y-AD): get-demurrage-data returns demurrage + detention "
        "free-day tiers per portId + shippingLineId + containerId, type=import (POD) or export "
        "(POL). Combined DEM+DET (AA/AD) is a derived sum, not a native field (Partial). Carrier "
        "matched via SCAC.",
        "Carrier performance / TTAP (AF): NO SeaRates spec product provides carrier on-time "
        "performance, reliability score, or delay statistics -> No. (That is FreightPulse "
        "territory in this project.)",
        "Support APIs not mapped to Freight Summary columns: World Sea Ports + Geocoding "
        "(port/LOCODE -> ID resolution), Route Planner, and the tracking products (container, "
        "vessel, air/road/rail/parcel/terminal, flight schedules), Distance & Time, Load "
        "Calculator, Booking, AI. Used as ID-resolution helpers only.",
        "Rate access model: SeaRates uses X-API-KEY per product; FCL spot rates additionally need "
        "a Bearer token (SEARATES_API_KEY + SEARATES_PLATFORM_ID). Key expected 2026-06-09; all "
        "'Not tested' flip to Active/Partial/No after a live probe (client.py --probe).",
    ]
    for note in notes:
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=last_col)
        cell = ws.cell(row=r, column=1, value="- " + note)
        cell.font, cell.alignment = FONT_CELL, CL
        ws.row_dimensions[r].height = 46
        r += 1

    # Widths + freeze
    ws.column_dimensions["A"].width = 22
    for L in LETTERS:
        ws.column_dimensions[L].width = 12 if column_index_from_string(L) <= 11 else 14
    ws.freeze_panes = "B6"

    os.makedirs(os.path.dirname(_OUT), exist_ok=True)
    wb.save(_OUT)
    return counts


if __name__ == "__main__":
    counts = build()
    grid = sum(counts.values())
    auto_blank = counts.get("Auto (config)", 0) + counts.get("Blank", 0) + counts.get("", 0)
    print(f"Coverage Report written -> {os.path.relpath(_OUT, _ROOT)}")
    print(f"Sources: {len(PRODUCTS)} SeaRates product rows | Columns: B-AH (33 data columns) | grid cells: {grid}")
    print(
        f"Active: {counts.get('Active', 0)} | Partial: {counts.get('Partial', 0)} | "
        f"Not tested: {counts.get('Not tested', 0)} | Unknown: {counts.get('Unknown', 0)} | "
        f"No: {counts.get('No', 0)} | Auto/Blank/empty: {auto_blank}"
    )
    print()
    print("Per-product summary:")
    print("  Ship Schedules       -> Q-X schedule (transit/freq/transship/vessel/ETD); CY+inland estimated; no rates/D&D")
    print("  Freight Index        -> market benchmark index (AE remark); NOT carrier selling rate")
    print("  RMS (Rate Mgmt)      -> rate-store CRUD for own rates; not a market quote feed for our lanes")
    print("  Demurrage & Storage  -> Y-AD free-time tiers POL(export)+POD(import); combined cols derived")
