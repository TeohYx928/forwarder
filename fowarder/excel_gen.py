"""
Excel generator — multi-platform Freight Summary
"""

from datetime import datetime
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

from fowarder.config import COLUMNS, ROUTES, CARRIER_TO_SR_SLUG, LOCODE_TO_COUNTRY
from fowarder.freightpulse.client import (
    build_fp_remarks, build_fp_ttap_comment, build_fp_index_note,
)
from fowarder.shippingrates.client import parse_sr_schedule_for_carrier
from fowarder.gocomet.client import get_schedule_for_carrier
from fowarder.dd_scraper.scraper import load_contracted_dd, get_dd_for_carrier, fmt_dd_cell

try:
    from fowarder.dd_scraper.scraper import fetch_standard_dd as _fetch_std_dd
    _HAS_DD_SCRAPER = True
except ImportError:
    _HAS_DD_SCRAPER = False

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

def generate_excel(
    congestion, carriers_perf, disruptions, indices,
    dd_by_country, raw_schedules, scraped_schedules,
    output_path,
    standard_dd=None,
):
    generated_at  = datetime.now().strftime("%Y-%m-%d %H:%M")
    contracted_dd = load_contracted_dd()

    wb = Workbook()
    ws = wb.active
    ws.title = "FCL V-V CIF"

    for col_idx, col_name in enumerate(COLUMNS, start=1):
        cell = ws.cell(row=1, column=col_idx, value=col_name)
        cell.font, cell.fill, cell.alignment = FONT_HEADER, FILL_HEADER, ALIGN_CENTER
    ws.row_dimensions[1].height = 30

    row_idx = 2
    for route in ROUTES:
        pol_code = route["pol_code"]
        pod_code = route["pod_code"]
        pol_name = route["pol_name"]
        pod_name = route["pod_name"]
        route_key    = f"{pol_code}->{pod_code}"
        raw_sched    = raw_schedules.get(route_key, {})
        scraped_sched = scraped_schedules.get(route_key, {})
        fp_remarks   = build_fp_remarks(pol_code, pod_code, disruptions, congestion)

        for i, carrier in enumerate(route["carriers"]):
            is_first = (i == 0)
            fill = FILL_ROUTE if is_first else (FILL_ALT if row_idx % 2 == 0 else FILL_NONE)

            sched = parse_sr_schedule_for_carrier(raw_sched, carrier)
            if not sched:
                sched = get_schedule_for_carrier(scraped_sched, carrier)

            dd     = get_dd_for_carrier(route_key, carrier, contracted_dd, standard_dd)
            dd_src = dd.get("source", "") if dd else ""

            row_data = [
                pol_name if is_first else "",
                pod_name if is_first else "",
                "", "", "", "",
                pol_name, pod_name,
                carrier, "",
                "", "", "", "", "",
                sched.get("transit_days", ""),
                sched.get("frequency", ""),
                sched.get("transshipment", ""),
                sched.get("vessel", ""),
                sched.get("cy_cutoff_day", ""),
                sched.get("etd_day", ""),
                0,
                sched.get("eta_day", ""),
                fmt_dd_cell(dd.get("dem_pol")  if dd else None, dd_src),
                fmt_dd_cell(dd.get("det_pol")  if dd else None, dd_src),
                fmt_dd_cell(dd.get("comb_pol") if dd else None, dd_src),
                fmt_dd_cell(dd.get("dem_pod")  if dd else None, dd_src),
                fmt_dd_cell(dd.get("det_pod")  if dd else None, dd_src),
                fmt_dd_cell(dd.get("comb_pod") if dd else None, dd_src),
                fp_remarks if is_first else "",
                build_fp_ttap_comment(carrier, carriers_perf),
                "", "",
            ]

            for col_idx, value in enumerate(row_data, start=1):
                cell = ws.cell(row=row_idx, column=col_idx, value=value)
                cell.font = FONT_DEFAULT
                cell.fill = fill
                cell.alignment = ALIGN_TOP_C if col_idx in CENTER_COLS else ALIGN_TOP

            row_idx += 1
        row_idx += 1  # blank separator

    ws.insert_rows(1)
    note_cell = ws.cell(row=1, column=1, value=build_fp_index_note(indices, generated_at))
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
