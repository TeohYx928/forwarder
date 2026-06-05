"""
Freight-source coverage report — research-based matrix (2026-06-02).

Sources researched:
  FreightPulse  https://freightpulsehq.com
  GoComet       https://www.gocomet.com / https://apidocs.gocomet.com
  Freightify    https://freightify.com/products/api-product
  Freightos     https://developers.freightos.com/freight-tools
  Portcast      https://www.portcast.io/ocean-vessel-tracking-api
  Searates      https://docs.searates.com
  Xeneta        https://www.xeneta.com/products/api
  CargoRates.ai https://www.cargorates.ai/platform/API
"""
import os
from openpyxl import Workbook
from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
from openpyxl.utils import get_column_letter

TODAY        = "20260602"
TODAY_DISPLAY = "2026-06-02"

SOURCES = [
    "FreightPulse",
    "GoComet",
    "Freightify",
    "Freightos",
    "Portcast",
    "Searates",
    "Xeneta",
    "CargoRates.ai",
]

def fill(hex_color):
    return PatternFill("solid", fgColor=hex_color)

FILLS = {
    "Active":        fill("C6EFCE"),
    "Partial":       fill("FFEB9C"),
    "Not tested":    fill("BDD7EE"),
    "Unknown":       fill("D9D9D9"),
    "No":            fill("FFC7CE"),
    "Auto (config)": fill("FFFFFF"),
    "Blank":         fill("FFFFFF"),
}

HEADER_FILL = fill("D0E4F7")
REF_ROW_FILL = fill("F2F2F2")
TITLE_FILL   = fill("1F4E79")
SCOPE_FILL   = fill("D6E4F0")
LEGEND_HDR   = fill("E2EFDA")

def _auto():
    return {s: "Auto (config)" for s in SOURCES}

def _blank():
    return {s: "Blank" for s in SOURCES}

def _row(fp, gc, fy, fo, pc, sr, xe, cr):
    return dict(zip(SOURCES, [fp, gc, fy, fo, pc, sr, xe, cr]))

# ---------------------------------------------------------------------------
# Coverage matrix — derived from live web research (2026-06-02)
# Key:
#   Active      = platform demonstrably provides this data for target lanes/carriers
#   Partial     = provides data with confirmed limitations (carrier subset, estimated values)
#   Not tested  = platform offers this data type per docs/marketing; lane coverage unverified
#   Unknown     = insufficient public info to assess
#   No          = confirmed not available from this source
#   Auto (config) = filled from local config, not from any freight source
#   Blank       = no source covers it
# ---------------------------------------------------------------------------
COVERAGE = {
    # Structural / config — same for all sources
    "B":  _auto(),   # Port Of Loading
    "C":  _auto(),   # Port Of Discharge
    "D":  _blank(),  # Shipping Calendar Control (internal WisE field)
    "E":  _blank(),  # WisE Shipping Route ID (internal)
    "F":  _blank(),  # WisE Shipping Route Desc (internal)
    "G":  _auto(),   # Forecast for 6 months
    "H":  _auto(),   # Port Of Loading (Ref)
    "I":  _auto(),   # Port Of Discharge (Ref)
    "J":  _auto(),   # Carriers
    "K":  _blank(),  # Final Nominated Carrier (internal operational)

    # Freight rates (Current/New Selling 20ft/40ft)
    # FreightPulse: provides FBX/SCFI/WCI market indices only — no lane-specific FCL rates
    # GoComet:      sailing schedule tool, no freight rate API
    # Freightify:   30+ FCL carriers API confirmed; CN/CA/JP->TH lane coverage unverified
    # Freightos:    FCL rate API (beta); web test showed weak carrier match for our lanes
    # Portcast:     vessel visibility only, no freight rates
    # Searates:     Logistics Explorer API has FCL rates 190+ countries; lane coverage unverified
    # Xeneta:       market benchmarks (L/M: all-carrier median/low/high); carrier spread for
    #               MAERSK + ONE only (N/O) — informed pricing, not contracted selling rates
    # CargoRates.ai: spot + contract FCL rates from Maersk/Evergreen etc; lane coverage unverified
    "L":  _row("No","No","Not tested","Not tested","No","Not tested","Partial","Not tested"),
    "M":  _row("No","No","Not tested","Not tested","No","Not tested","Partial","Not tested"),
    "N":  _row("No","No","Not tested","Not tested","No","Not tested","Partial","Not tested"),
    "O":  _row("No","No","Not tested","Not tested","No","Not tested","Partial","Not tested"),

    # Freight condition / surcharges
    # FreightPulse: disruption alerts with delay impact but not carrier surcharge schedules
    # Freightify:   surcharges included in quotes (API not confirmed to expose separately)
    # Searates:     Rate Management System includes surcharges; not confirmed for this col
    "P":  _row("No","No","Not tested","No","No","Not tested","No","No"),

    # Vessel schedule detail — transit days
    # FreightPulse: no schedule data
    # GoComet:      Active (transit field in vessel-schedules API, confirmed in production)
    # Freightify:   has sailing schedules with transit info; CN->TH coverage unverified
    # Freightos:    schedules available alongside rates; carrier coverage weak for our lanes
    # Portcast:     Active — carrier-reported transit times, predictive up to 6-8 weeks
    # Searates:     transit_time field confirmed in schedule API; lane coverage unverified
    # Xeneta:       Partial — average transit delay from schedule reliability + eeSea data;
    #               aggregate stats, not per-sailing schedule ETD
    # CargoRates.ai: has vessel schedules; specific data fields unverified
    "Q":  _row("No","Active","Not tested","Not tested","Active","Not tested","Partial","Not tested"),

    # Frequency weekly
    # GoComet: Active — count of sailings in 56-day window
    # Portcast: Unknown — 6-8 week schedules available but frequency aggregation not confirmed
    # Xeneta: No — reliability stats, not frequency data
    # Searates: Not tested — multiple sailings in schedule response; derivable but not explicit
    "R":  _row("No","Active","Not tested","Not tested","Unknown","Not tested","No","Not tested"),

    # Transshipment port
    # GoComet: Active — intermediate port names extracted from leg[:-1] in schedule
    # Portcast: Not tested — port sequence data in vessel route (multi-leg likely)
    # Searates: Not tested — multi-leg journey with intermediate port sequences confirmed in docs
    "S":  _row("No","Active","Not tested","Not tested","Not tested","Not tested","No","Not tested"),

    # Vessel / provider name
    # GoComet: Partial — first-leg vessel name; multi-leg routes may differ; sometimes missing
    # Portcast: Active — vessel_name and vessel_imo confirmed in API response
    # Searates: Not tested — vessel_name field confirmed in schedule API docs
    "T":  _row("No","Partial","Not tested","Not tested","Active","Not tested","No","Not tested"),

    # CY closed (CY cutoff date)
    # GoComet: Partial — estimated as ETD − 2 days; free tier does not expose actual cutoff
    # Portcast: Unknown — ETD confirmed; CY cutoff not mentioned in public docs
    # Searates: Unknown — ETD timestamps present; CY cutoff not explicitly in schedule response
    # Freightify: Unknown — schedule data available; CY cutoff inclusion unverified
    "U":  _row("No","Partial","Unknown","Unknown","Unknown","Unknown","No","Unknown"),

    # Day of ETD from origin POL
    # GoComet: Active — ETD date in schedule; day of week derivable
    # Portcast: Active — carrier-reported ETD for all ports in voyage
    # Searates: Not tested — ETD timestamps in schedule API response confirmed
    # Freightify: Not tested — sailing schedules with departure dates
    # Freightos: Not tested — schedules available alongside rates
    "V":  _row("No","Active","Not tested","Not tested","Active","Not tested","No","Not tested"),

    # Start depart from POL — hardcoded 0 in all scenarios (not a real data field)
    "W":  _auto(),

    # Duration POD to inland
    # GoComet: Active — ETA at POD; day-of-week for inland arrival derivable
    # Portcast: Active — ETA at all ports including POD confirmed in API
    # Searates: Not tested — ETA at POD in schedule response; Distance & Time API also available
    "X":  _row("No","Active","Not tested","Not tested","Active","Not tested","No","Not tested"),

    # D&D Free Time — Demurrage / Detention / Combined at POL and POD
    # FreightPulse: No — market intelligence only, no D&D tariff data
    # GoComet:      Unknown — paid plans include "D&D monitoring" (alerts, not published tariffs)
    # Freightify:   Not tested — D&D included in quote logic; API may expose carrier tariffs
    # Freightos:    No — not mentioned in any documentation
    # Portcast:     No — container visibility platform, no D&D tariff data
    # Searates:     Active — dedicated Demurrage & Storage API confirmed: carrier-specific
    #               tiered rates (per day by range), POL/POD distinction, real tariff data
    # Xeneta:       No — rate benchmarks and reliability; no D&D data
    # CargoRates.ai: Unknown — not confirmed from any source
    "Y":  _row("No","Unknown","Not tested","No","No","Active","No","Unknown"),
    "Z":  _row("No","Unknown","Not tested","No","No","Active","No","Unknown"),
    "AA": _row("No","Unknown","Not tested","No","No","Active","No","Unknown"),
    "AB": _row("No","Unknown","Not tested","No","No","Active","No","Unknown"),
    "AC": _row("No","Unknown","Not tested","No","No","Active","No","Unknown"),
    "AD": _row("No","Unknown","Not tested","No","No","Active","No","Unknown"),

    # Remarks — port congestion, disruption alerts, market commentary
    # FreightPulse: Active — port congestion (200+ ports: congestion level, avg wait times,
    #               trend) + disruption alerts (severity, title, regions, transit impact)
    # GoComet:      Partial — port congestion API available (enterprise); no disruption alerts
    # Freightify:   No — rate management system; no market intelligence or congestion data
    # Freightos:    No
    # Portcast:     Active — port congestion API confirmed (LOW/MEDIUM/HIGH/LONG-TAIL,
    #               weekly analytics, historical up to 2 years, 600+ ports)
    # Searates:     Unknown — has terminal & vessel tracking; dedicated congestion API unclear
    # Xeneta:       Partial — congestion and waiting times as part of reliability context;
    #               not standalone disruption/alert feed
    # CargoRates.ai: No — rate management platform; no congestion or intelligence data
    "AE": _row("Active","Partial","No","No","Active","Unknown","Partial","No"),

    # TTAP Comment — carrier on-time performance, reliability scores, delay statistics
    # FreightPulse: Partial — on-time performance, reliability_score, avg_transit_delay
    #               confirmed; limited to carriers with SCAC mapping
    # GoComet:      Partial — carrier reliability ratings in sailing schedule tool; not
    #               confirmed as separate SCAC-keyed API endpoint
    # Freightify:   No — rate management, no carrier performance data
    # Freightos:    No
    # Portcast:     Active — head-to-head carrier comparison, on-time arrival rates,
    #               cancellation rates, root-cause analysis at carrier/lane/port level
    # Searates:     No — no carrier performance data mentioned in any documentation
    # Xeneta:       Active — comprehensive schedule reliability: on-time arrivals (±24h of
    #               planned ETA), cancellation rates, blank sailings; 400+ corridors, all
    #               major carriers and alliances; updated daily from 7,000+ vessels
    # CargoRates.ai: No — no carrier performance data confirmed
    "AF": _row("Partial","Partial","No","No","Active","No","Active","No"),

    # Importer/Exporter Comment — manual internal fields; no external source covers these
    "AG": _blank(),
    "AH": _blank(),
}

COLUMNS = [
    ("B",  "Port Of Loading",                   None,                          True),
    ("C",  "Port Of Discharge",                 None,                          True),
    ("D",  "Shipping Calendar Control",         None,                          True),
    ("E",  "WisE Shipping Route ID",            None,                          True),
    ("F",  "WisE Shipping Route Desc",          None,                          True),
    ("G",  "Forecast for 6 Months",             None,                          True),
    ("H",  "Port Of Loading (Ref)",             None,                          True),
    ("I",  "Port Of Discharge (Ref)",           None,                          True),
    ("J",  "Carriers",                          None,                          True),
    ("K",  "Final Nominated Carrier",           None,                          True),
    ("L",  "Freight (All-in Rates)",            "Current Selling 20ft",        True),
    ("M",  None,                                "Current Selling 40ft",        False),
    ("N",  None,                                "New Selling 20ft",            False),
    ("O",  None,                                "New Selling 40ft",            False),
    ("P",  None,                                "Freight Condition (Sales)",   False),
    ("Q",  "Shipping Detail",                   "Transit Day",                 True),
    ("R",  None,                                "Frequency Weekly",            False),
    ("S",  None,                                "Transshipment Port",          False),
    ("T",  None,                                "Vessel / Provider",           False),
    ("U",  None,                                "CY Closed",                   False),
    ("V",  None,                                "Day of ETD fr Origin POL",    False),
    ("W",  None,                                "Start Depart fr Origin POL",  False),
    ("X",  None,                                "Duration POD to Inland",      False),
    ("Y",  "Free Time",                         "Demurrage (POL)",             True),
    ("Z",  None,                                "Detention (POL)",             False),
    ("AA", None,                                "Combined DEM+DET (POL)",      False),
    ("AB", None,                                "Demurrage (POD)",             False),
    ("AC", None,                                "Detention (POD)",             False),
    ("AD", None,                                "Combined DEM+DET (POD)",      False),
    ("AE", "Remarks",                           None,                          True),
    ("AF", "TTAP Comment",                      None,                          True),
    ("AG", "Importer Comment",                  None,                          True),
    ("AH", "Exporter Comment",                  None,                          True),
]

LEGEND = [
    ("Active",        "C6EFCE", "Platform demonstrably provides this data for target lanes/carriers"),
    ("Partial",       "FFEB9C", "Provides data but with confirmed limitations (carrier subset, estimated values, lane gaps)"),
    ("Not tested",    "BDD7EE", "Platform offers this data type per docs/marketing; coverage for CN/CA/JP->TH lanes unverified"),
    ("Unknown",       "D9D9D9", "Insufficient public documentation to assess coverage"),
    ("No",            "FFC7CE", "Confirmed not available from this source"),
    ("Auto (config)", "FFFFFF", "Filled from local config, not from any freight source"),
    ("Blank",         "FFFFFF", "No source in this report covers this column"),
]

NOTES = [
    # Research sources
    "Research basis: official API docs, feature pages, developer portals fetched 2026-06-02. No internal assumptions used.",
    # FreightPulse
    "FreightPulse (AE Active): /api/v1/port-congestion returns congestion_level, avg_wait_time_hours, trend for 200+ ports.",
    "FreightPulse (AE Active): /api/v1/disruptions returns severity, title, affected_regions, transit_delay_days.",
    "FreightPulse (AF Partial): /api/v1/carriers returns on_time_performance, reliability_score, avg_transit_delay_hours. SCAC mapping required; forwarders and some lines have no SCAC.",
    "FreightPulse (L-O No): /api/v1/freight-rates returns FBX/SCFI/WCI market indices only -- no lane-specific FCL selling rates.",
    # GoComet
    "GoComet (Q-X Active/Partial): public vessel-schedules API confirmed in production for Dalian/Nansha/Shanghai/Vancouver->Laemchabang.",
    "GoComet (U Partial): CY cutoff estimated as ETD-2 days. Free tier does not expose actual carrier CY cutoff dates.",
    "GoComet (T Partial): first-leg vessel name only; JPTYO->THLCH returns 422 (no data); GoComet free tier: 3 searches/month.",
    "GoComet (Y-AD Unknown): paid plans include D&D monitoring (alerts when fees accrue), not carrier-published free time tariff tables.",
    "GoComet (AE Partial): port congestion API available in enterprise plans; disruption alerts not confirmed.",
    # Freightify
    "Freightify (L-O Not tested): 30+ ocean carrier FCL rates confirmed via API; CN/CA/JP->TH lane coverage not independently verified.",
    "Freightify (Y-AD Not tested): D&D logic confirmed in RMS platform (tariffs, free-time rules); API exposure of raw carrier tariffs unverified.",
    # Freightos
    "Freightos (L-O Not tested): FCL rate API exists (beta quality, as-is); web test Dalian->LCH returned Seabay only -- carrier coverage weak.",
    # Portcast
    "Portcast (Q,V,X Active): carrier-reported ETD/ETA for all ports in voyage; 6-8 week horizon. 600+ seaports, 5000+ vessels.",
    "Portcast (T Active): vessel_name and vessel_imo confirmed in API. Carrier coverage: 95%+ ocean carriers; Yang Ming / Wan Hai / SITC not explicitly listed.",
    "Portcast (AE Active): port congestion API -- LOW/MEDIUM/HIGH/LONG-TAIL categories, weekly analytics, 2-year history.",
    "Portcast (AF Active): head-to-head carrier comparison, on-time arrival rates, cancellation rates, root-cause at carrier/lane/port level.",
    "Portcast (R Unknown): 6-8 week schedules available but weekly frequency aggregation not confirmed in public docs.",
    # Searates
    "Searates (Y-AD Active): dedicated Demurrage & Storage API confirmed -- carrier-specific, tiered day-range rates, POL/POD distinction.",
    "Searates (Q,T,V Not tested): Ship Schedules API returns transit_time, vessel_name, ETD/ETA timestamps; CN/CA/JP->TH lane coverage unverified.",
    "Searates (L-O Not tested): Logistics Explorer API covers FCL rates across 190+ countries; our specific lane coverage unverified.",
    # Xeneta
    "Xeneta (L-M Partial): 700M+ rate data points; market benchmark (low/median/high) for ocean freight. Strong Asia-SE Asia coverage. Not contracted selling rates.",
    "Xeneta (N-O Partial): /ocean/carrier-spread provides carrier-specific mean rates. Confirmed: MAERSK, ONE only. Other carriers in our scope not covered.",
    "Xeneta (AF Active): schedule reliability -- on-time arrivals (+-24h ETA), cancellation rates, blank sailings. 400+ corridors, all major carriers. Daily updates.",
    "Xeneta (Q Partial): average transit delay included in reliability metrics + eeSea acquisition adds schedule data. Not per-sailing ETD schedules.",
    # CargoRates.ai
    "CargoRates.ai (L-O Not tested): spot + contract FCL rates from Maersk, Sealand, Evergreen, others. CN/CA/JP->TH lane coverage not independently verified.",
    "CargoRates.ai (Q-X Not tested): live sailing schedules listed as feature. Specific data fields (transit, frequency, CY cutoff, transshipment) not documented publicly.",
]

def col_num(letter):
    result = 0
    for ch in letter.upper():
        result = result * 26 + (ord(ch) - ord('A') + 1)
    return result

def thin_border():
    s = Side(style="thin", color="BBBBBB")
    return Border(left=s, right=s, top=s, bottom=s)

def build_report():
    wb = Workbook()
    ws = wb.active
    ws.title = "Coverage Report"

    total_cols = col_num("AH")  # 34
    wrap_center = Alignment(horizontal="center", vertical="center", wrap_text=True)
    wrap_left   = Alignment(horizontal="left",   vertical="center", wrap_text=True)
    center      = Alignment(horizontal="center", vertical="center")

    # Row 1: Title
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=total_cols)
    c = ws.cell(row=1, column=1)
    c.value = f"Freight Source Coverage Report  --  {TODAY_DISPLAY}  (research-based)"
    c.font  = Font(bold=True, size=13, color="FFFFFF")
    c.fill  = TITLE_FILL
    c.alignment = center
    ws.row_dimensions[1].height = 22

    # Row 2: Scope
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=total_cols)
    c = ws.cell(row=2, column=1)
    c.value = ("Scope: POL: Dalian / Nansha / Shanghai (CN), Vancouver (CA), Tokyo (JP)"
               "   |   POD: Laemchabang (TH)   |   8 freight platforms assessed via live web research")
    c.font  = Font(italic=True, size=9, color="1F4E79")
    c.fill  = SCOPE_FILL
    c.alignment = wrap_left
    ws.row_dimensions[2].height = 15

    # Merge col A rows 3-5 for "Freight Source" label
    ws.merge_cells(start_row=3, start_column=1, end_row=5, end_column=1)
    ca = ws.cell(row=3, column=1)
    ca.value = "Freight Source"
    ca.font  = Font(bold=True, size=10)
    ca.fill  = HEADER_FILL
    ca.alignment = center
    ca.border = thin_border()

    # Row 3: Group headers
    i = 0
    while i < len(COLUMNS):
        letter, group, sub, is_start = COLUMNS[i]
        cn = col_num(letter)
        if group and is_start:
            # find how far this group spans
            end_cn = cn
            j = i + 1
            while j < len(COLUMNS):
                nl, ng, ns, ns2 = COLUMNS[j]
                if ng and ns2:
                    break
                end_cn = col_num(nl)
                j += 1
            if end_cn > cn:
                ws.merge_cells(start_row=3, start_column=cn, end_row=3, end_column=end_cn)
            c = ws.cell(row=3, column=cn)
            c.value = group
            c.font  = Font(bold=True, size=9)
            c.fill  = HEADER_FILL
            c.alignment = wrap_center
            c.border = thin_border()
        elif not group:
            c = ws.cell(row=3, column=cn)
            c.fill  = HEADER_FILL
            c.border = thin_border()
        i += 1
    ws.row_dimensions[3].height = 32

    # Row 4: Sub-headers
    for letter, group, sub, is_start in COLUMNS:
        cn = col_num(letter)
        label = sub if sub else (group if group and is_start else "")
        c = ws.cell(row=4, column=cn)
        c.value = label
        c.font  = Font(bold=True, size=8)
        c.fill  = HEADER_FILL
        c.alignment = wrap_center
        c.border = thin_border()
    ws.row_dimensions[4].height = 32

    # Row 5: Excel column letter reference
    for letter, _, _, _ in COLUMNS:
        cn = col_num(letter)
        c = ws.cell(row=5, column=cn)
        c.value = letter
        c.font  = Font(italic=True, size=8, color="666666")
        c.fill  = REF_ROW_FILL
        c.alignment = center
        c.border = thin_border()
    ws.row_dimensions[5].height = 12

    # Rows 6-13: Source rows
    border = thin_border()
    for idx, source in enumerate(SOURCES):
        row = 6 + idx
        c = ws.cell(row=row, column=1)
        c.value  = source
        c.font   = Font(bold=True, size=10)
        c.fill   = REF_ROW_FILL
        c.alignment = Alignment(horizontal="left", vertical="center", indent=1)
        c.border = border
        ws.row_dimensions[row].height = 18

        for letter, _, _, _ in COLUMNS:
            cn     = col_num(letter)
            status = COVERAGE[letter].get(source, "Unknown")
            c      = ws.cell(row=row, column=cn)
            c.value = status
            c.fill  = FILLS.get(status, FILLS["Unknown"])
            is_auto = status in ("Auto (config)", "Blank")
            c.font  = Font(italic=is_auto, size=9,
                           color="999999" if is_auto else "000000")
            c.alignment = center
            c.border = border

    ws.row_dimensions[14].height = 6  # separator

    # Legend
    leg_row = 15
    ws.merge_cells(start_row=leg_row, start_column=1, end_row=leg_row, end_column=5)
    c = ws.cell(row=leg_row, column=1)
    c.value = "Legend"
    c.font  = Font(bold=True, size=10)
    c.fill  = LEGEND_HDR
    ws.row_dimensions[leg_row].height = 14

    for i, (status, hex_col, meaning) in enumerate(LEGEND):
        r = leg_row + 1 + i
        c1 = ws.cell(row=r, column=1)
        c1.value = status
        c1.font  = Font(size=9, bold=True)
        c1.fill  = fill(hex_col)
        c1.alignment = center
        c1.border = thin_border()
        ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=6)
        c2 = ws.cell(row=r, column=2)
        c2.value = meaning
        c2.font  = Font(size=9)
        c2.alignment = wrap_left
        ws.row_dimensions[r].height = 13

    # Notes
    notes_row = leg_row + len(LEGEND) + 2
    ws.merge_cells(start_row=notes_row, start_column=1, end_row=notes_row, end_column=12)
    c = ws.cell(row=notes_row, column=1)
    c.value = "Research Notes (source: live web research 2026-06-02)"
    c.font  = Font(bold=True, size=10)
    c.fill  = LEGEND_HDR
    ws.row_dimensions[notes_row].height = 14

    for i, note in enumerate(NOTES):
        r = notes_row + 1 + i
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=12)
        c = ws.cell(row=r, column=1)
        c.value = f"  *  {note}"
        c.font  = Font(size=8, color="444444")
        c.alignment = wrap_left
        ws.row_dimensions[r].height = 12

    # Column widths
    ws.column_dimensions["A"].width = 20
    for letter, _, _, _ in COLUMNS:
        ws.column_dimensions[get_column_letter(col_num(letter))].width = (
            13 if col_num(letter) <= col_num("K") else 15
        )

    ws.freeze_panes = "B6"

    # Stats
    counts = {}
    for letter, _, _, _ in COLUMNS:
        for source in SOURCES:
            s = COVERAGE[letter].get(source, "Unknown")
            counts[s] = counts.get(s, 0) + 1

    os.makedirs("output", exist_ok=True)
    out = f"output/Coverage_Report_{TODAY}_research.xlsx"
    wb.save(out)
    return out, counts

if __name__ == "__main__":
    path, counts = build_report()
    print(f"Coverage Report written -> {path}")
    print(f"Sources: {len(SOURCES)} rows | Columns: B-AH (33 data columns)")
    order = ["Active","Partial","Not tested","Unknown","No","Auto (config)","Blank"]
    print(" | ".join(f"{s}: {counts.get(s,0)}" for s in order))
    print()
    summaries = {
        "FreightPulse":   "Port congestion + disruption alerts (AE Active); carrier reliability (AF Partial); NO rates, NO schedules, NO D&D",
        "GoComet":        "Vessel schedules Q-X (transit/freq/transship/ETD/ETA) Active/Partial; CY estimated; NO rates; D&D only monitoring (paid)",
        "Freightify":     "FCL rates + schedules + D&D Not tested (has all 3 per docs, CN/CA/JP->TH coverage unverified)",
        "Freightos":      "FCL rates + schedules Not tested (beta; carrier coverage weak for our lanes per web test)",
        "Portcast":       "Vessel schedules + vessel name + port congestion + carrier performance Active; NO rates, NO D&D",
        "Searates":       "D&D tariffs Active (dedicated API confirmed); FCL rates + schedules Not tested (APIs confirmed, lane coverage unverified)",
        "Xeneta":         "Market rate benchmarks Partial (L-M); carrier spread for MAERSK+ONE Partial (N-O); carrier reliability Active (AF); NO D&D",
        "CargoRates.ai":  "FCL rates + schedules Not tested (platform confirmed); NO congestion/performance data confirmed",
    }
    for src, summary in summaries.items():
        print(f"  {src:18s} -> {summary}")
