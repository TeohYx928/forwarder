"""
Excel generator — multi-platform Freight Summary
"""

from datetime import datetime
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

from freightify.config import COLUMNS, ROUTES, CARRIER_TO_SR_SLUG, LOCODE_TO_COUNTRY
from freightify.clients import (
    build_fp_remarks, build_fp_ttap_comment, build_fp_index_note,
    parse_sr_schedule_for_carrier,
    load_contracted_dd, get_dd_for_carrier, fmt_dd_cell,
)
from freightify.scrapers import get_schedule_for_carrier

# Optional: standard D&D scraper (may not exist yet)
try:
    from freightify.dd_scraper import fetch_standard_dd as _fetch_std_dd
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

# Columns that get center alignment (numeric/short fields)
CENTER_COLS = {11, 12, 13, 14, 16, 17, 20, 21, 22, 24, 25, 26, 27, 28, 29}

COLUMN_WIDTHS = {
    1: 20,   # A  Port Of Loading
    2: 20,   # B  Port Of Discharge
    3: 15,   # C  Shipping Calendar Control
    4: 18,   # D  WisE Route ID
    5: 30,   # E  WisE Route Desc
    6: 20,   # F  Forecast
    7: 20,   # G  POL Ref
    8: 20,   # H  POD Ref
    9: 28,   # I  Carriers
    10: 22,  # J  Final Nominated Carrier
    11: 16,  # K  Current Selling 20ft
    12: 16,  # L  Current Selling 40ft
    13: 16,  # M  New Selling 20ft
    14: 16,  # N  New Selling 40ft
    15: 35,  # O  Freight condition
    16: 13,  # P  Transit day
    17: 13,  # Q  Frequency
    18: 22,  # R  Transhipment Port
    19: 28,  # S  Other's Vessel/Provider
    20: 14,  # T  CY Closed
    21: 14,  # U  Day of ETD
    22: 16,  # V  Start Depart from POL
    23: 22,  # W  Duration POD to inland
    24: 15,  # X  Demurrage POL
    25: 15,  # Y  Detention POL
    26: 20,  # Z  Combined DEM+DET POL
    27: 15,  # AA Demurrage POD
    28: 15,  # AB Detention POD
    29: 20,  # AC Combined DEM+DET POD
    30: 70,  # AD Remarks
    31: 55,  # AE TTAP Comment
    32: 22,  # AF Importer Comment
    33: 22,  # AG Exporter Comment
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
    """standard_dd: {route_key: {carrier: {dem_pol,...,source}}} from dd_scraper"""
    generated_at = datetime.now().strftime("%Y-%m-%d %H:%M")
    contracted_dd = load_contracted_dd()

    wb = Workbook()
    ws = wb.active
    ws.title = "FCL V-V CIF"

    # ---- Row 1: column headers ----
    for col_idx, col_name in enumerate(COLUMNS, start=1):
        cell = ws.cell(row=1, column=col_idx, value=col_name)
        cell.font = FONT_HEADER
        cell.fill = FILL_HEADER
        cell.alignment = ALIGN_CENTER
    ws.row_dimensions[1].height = 30

    # ---- Data rows ----
    row_idx = 2

    for route in ROUTES:
        pol_code = route["pol_code"]
        pod_code = route["pod_code"]
        pol_name = route["pol_name"]
        pod_name = route["pod_name"]
        carriers = route["carriers"]

        pol_country = LOCODE_TO_COUNTRY.get(pol_code, "")
        pod_country = LOCODE_TO_COUNTRY.get(pod_code, "")

        pol_dd = dd_by_country.get(pol_country, {})  # {slug: free_days}
        pod_dd = dd_by_country.get(pod_country, {})

        route_key = f"{pol_code}->{pod_code}"
        raw_sched = raw_schedules.get(route_key, {})
        scraped_sched = scraped_schedules.get(route_key, {})

        # Build FP remarks once per route
        fp_remarks = build_fp_remarks(pol_code, pod_code, disruptions, congestion)

        for i, carrier in enumerate(carriers):
            is_first = (i == 0)
            fill = FILL_ROUTE if is_first else (FILL_ALT if row_idx % 2 == 0 else FILL_NONE)

            carrier_upper = carrier.upper()
            sr_slug = CARRIER_TO_SR_SLUG.get(carrier_upper, "")

            # Schedule data: SR API first, scraped fallback, empty last
            sched = parse_sr_schedule_for_carrier(raw_sched, carrier)
            if not sched:
                sched = get_schedule_for_carrier(scraped_sched, carrier)
            # sched = {} if no data from any source

            # D&D: contracted first, then standard scraped, then blank
            dd = get_dd_for_carrier(route_key, carrier, contracted_dd, standard_dd)
            dd_src = dd.get("source", "") if dd else ""

            dem_pol_str  = fmt_dd_cell(dd.get("dem_pol")  if dd else None, dd_src)
            det_pol_str  = fmt_dd_cell(dd.get("det_pol")  if dd else None, dd_src)
            comb_pol_str = fmt_dd_cell(dd.get("comb_pol") if dd else None, dd_src)
            dem_pod_str  = fmt_dd_cell(dd.get("dem_pod")  if dd else None, dd_src)
            det_pod_str  = fmt_dd_cell(dd.get("det_pod")  if dd else None, dd_src)
            comb_pod_str = fmt_dd_cell(dd.get("comb_pod") if dd else None, dd_src)

            # TTAP comment (AE)
            ttap = build_fp_ttap_comment(carrier, carriers_perf)

            row_data = [
                pol_name if is_first else "",       # A  Port Of Loading
                pod_name if is_first else "",       # B  Port Of Discharge
                "",                                 # C  Shipping Calendar Control
                "",                                 # D  WisE Shipping Route ID
                "",                                 # E  WisE Shipping Route Desc
                "",                                 # F  Forecast for 6 months
                pol_name,                           # G  Port Of Loading (Ref)
                pod_name,                           # H  Port Of Discharge (Ref)
                carrier,                            # I  Carriers
                "",                                 # J  Final Nominated Carrier
                "",                                 # K  Current Selling (20ft)     <- manual
                "",                                 # L  Current Selling (40ft)     <- manual
                "",                                 # M  New Selling (20ft)         <- manual
                "",                                 # N  New Selling (40ft)         <- manual
                "",                                 # O  Freight condition          <- manual
                sched.get("transit_days", ""),      # P  Transit day               <- SR
                sched.get("frequency", ""),         # Q  Frequency weekly          <- SR
                sched.get("transshipment", ""),     # R  Transhipment Port         <- SR
                sched.get("vessel", ""),            # S  Other's Vessel/Provider   <- SR
                sched.get("cy_cutoff_day", ""),     # T  CY Closed                 <- SR / ETD-2
                sched.get("etd_day", ""),           # U  Day of ETD from POL       <- SR
                0,                                  # V  Start Depart from POL     (always 0)
                sched.get("eta_day", ""),           # W  Duration POD to inland    <- SR
                dem_pol_str,                        # X  Demurrage (POL)
                det_pol_str,                        # Y  Detention (POL)
                comb_pol_str,                       # Z  Combined DEM+DET (POL)
                dem_pod_str,                        # AA Demurrage (POD)
                det_pod_str,                        # AB Detention (POD)
                comb_pod_str,                       # AC Combined DEM+DET (POD)
                fp_remarks if is_first else "",     # AD Remarks                   <- FreightPulse
                ttap,                               # AE TTAP Comment              <- FreightPulse
                "",                                 # AF Importer Comment          <- manual
                "",                                 # AG Exporter Comment          <- manual
            ]

            for col_idx, value in enumerate(row_data, start=1):
                cell = ws.cell(row=row_idx, column=col_idx, value=value)
                cell.font = FONT_DEFAULT
                cell.fill = fill
                cell.alignment = ALIGN_TOP_C if col_idx in CENTER_COLS else ALIGN_TOP

            row_idx += 1

        # blank separator row
        row_idx += 1

    # ---- Insert title banner row above headers ----
    ws.insert_rows(1)
    note = build_fp_index_note(indices, generated_at)
    note_cell = ws.cell(row=1, column=1, value=note)
    note_cell.font = FONT_INDEX
    note_cell.fill = FILL_INDEX
    note_cell.alignment = Alignment(horizontal="left", vertical="center")
    ws.merge_cells(
        start_row=1, start_column=1,
        end_row=1, end_column=len(COLUMNS),
    )
    ws.row_dimensions[1].height = 22

    # ---- Column widths ----
    for col_idx, width in COLUMN_WIDTHS.items():
        ws.column_dimensions[get_column_letter(col_idx)].width = width

    # ---- Freeze: title + headers visible while scrolling ----
    ws.freeze_panes = "A3"

    wb.save(output_path)
    return output_path
