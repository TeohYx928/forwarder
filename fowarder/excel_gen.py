"""
Excel generator — multi-platform Freight Summary
"""

from datetime import datetime
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

from fowarder.config import COLUMNS, ROUTES


def _market_banner(market, generated_at):
    """Row 1 Market Index Row banner string from the run-level market dict."""
    if not market:
        return f"Freight Summary (multi-platform) -- generated {generated_at}"
    fbx = market.get("fbx_global", "N/A")
    fbx_chg = market.get("fbx_change_week", 0)
    scfi = market.get("scfi", "N/A")
    wci = market.get("wci", "N/A")
    sign = "+" if fbx_chg >= 0 else ""
    return (
        f"FreightPulse Market Indices ({generated_at})  |  "
        f"FBX Global: {fbx} (week: {sign}{fbx_chg}%)  |  "
        f"SCFI: {scfi}  |  WCI: {wci}"
    )

# ---------------------------------------------------------------------------
# STYLES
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


# ---------------------------------------------------------------------------
# MAIN GENERATOR
# ---------------------------------------------------------------------------

def generate_excel(cellmap, indices, output_path):
    """cellmap: {route_key: {carrier: {column_letter: value}}} from harness.collect()."""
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
        pol_code      = route["pol_code"]
        pod_code      = route["pod_code"]
        pol_name      = route["pol_name"]
        pod_name      = route["pod_name"]
        route_key     = f"{pol_code}->{pod_code}"
        carrier_cells = cellmap.get(route_key, {})

        for i, carrier in enumerate(route["carriers"]):
            is_first = (i == 0)
            fill = FILL_ROUTE if is_first else (FILL_ALT if row_idx % 2 == 0 else FILL_NONE)

            c = carrier_cells.get(carrier, {})   # {column_letter: value}

            row_data = [
                pol_name if is_first else "",   # A
                pod_name if is_first else "",   # B
                "", "", "", "",                  # C D E F
                pol_name, pod_name,              # G H
                carrier, "",                     # I J
                "", "", "", "", "",              # K L M N O
                c.get("P", ""),                  # P  transit days
                c.get("Q", ""),                  # Q  frequency
                c.get("R", ""),                  # R  transshipment
                c.get("S", ""),                  # S  vessel
                c.get("T", ""),                  # T  CY cutoff
                c.get("U", ""),                  # U  ETD day
                0,                               # V (always 0)
                c.get("W", ""),                  # W  ETA day
                c.get("X", ""), c.get("Y", ""), c.get("Z", ""),     # X Y Z  D&D POL
                c.get("AA", ""), c.get("AB", ""), c.get("AC", ""),  # AA AB AC  D&D POD
                (c.get("AD", "") if is_first else ""),  # AD  remarks (route-level, first row only)
                c.get("AE", ""),                 # AE  TTAP comment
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
    note_cell = ws.cell(row=1, column=1, value=_market_banner(indices, generated_at))
    note_cell.font      = FONT_INDEX
    note_cell.fill      = FILL_INDEX
    note_cell.alignment = Alignment(horizontal="left", vertical="center")
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(COLUMNS))
    ws.row_dimensions[1].height = 22

    for col_idx, width in COLUMN_WIDTHS.items():
        ws.column_dimensions[get_column_letter(col_idx)].width = width

    ws.freeze_panes = "A3"
    wb.save(output_path)
    return output_path
