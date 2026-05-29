"""
Extract contracted D&D free-time values from the Freight Summary Excel file.
Sheet: FCL V-V CIF
Output: data/dd_contracted.json

Run from project root:
    python scripts/extract_dd.py
"""

import json
import os
import openpyxl

# ---------------------------------------------------------------------------
# Paths (relative to project root)
# ---------------------------------------------------------------------------
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXCEL_PATH  = os.path.join(_PROJECT_ROOT, "data", "Freight Summary - Submission to Exp  Imp.xlsx")
OUTPUT_PATH = os.path.join(_PROJECT_ROOT, "data", "dd_contracted.json")
SHEET_NAME  = "FCL V-V CIF"

# Map normalised POL name -> LOCODE pair  (POD is always Laemchabang = THLCH)
POL_NAME_TO_LOCODE = {
    "dalian": "CNDLC",
    "nansha": "CNNSA",
    "shanghai": "CNSHA",
}
POD_LOCODE = "THLCH"

# Column indices (0-based, so Excel col N = Python idx N-1)
# Col 2 (B)  - POL, first row of group only  [idx 1]   -- used as fallback
# Col 8 (H)  - POL repeated every row        [idx 7]   -- primary source
# Col 9 (I)  - POD repeated every row        [idx 8]
# Col 10 (J) - Carrier/Forwarder name        [idx 9]
# Col 11 (K) - Final Nominated Carrier       [idx 10]
# Col 20 (T) - Vessel carrier                [idx 19]
# Col 25 (Y) - DEM POL                       [idx 24]
# Col 26 (Z) - DET POL                       [idx 25]
# Col 27 (AA)- COMB POL                      [idx 26]
# Col 28 (AB)- DEM POD                       [idx 27]
# Col 29 (AC)- DET POD                       [idx 28]
# Col 30 (AD)- COMB POD                      [idx 29]

IDX_POL_GROUP = 1   # col B  - first-row-of-group marker
IDX_POL       = 7   # col H  - repeated every row
IDX_POD       = 8   # col I  - repeated every row
IDX_CARRIER   = 9   # col J
IDX_NOMINATED = 10  # col K
IDX_VESSEL    = 19  # col T
IDX_DEM_POL   = 24  # col Y
IDX_DET_POL   = 25  # col Z
IDX_COMB_POL  = 26  # col AA
IDX_DEM_POD   = 27  # col AB
IDX_DET_POD   = 28  # col AC
IDX_COMB_POD  = 29  # col AD


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def normalise_pol(raw):
    """
    Strip newlines, take text before '(', lowercase, strip whitespace.
    'Dalian (CN)\\nHC'        -> 'dalian'
    'Shanghai (CN)\\nGP / HC' -> 'shanghai'
    """
    if raw is None:
        return ""
    s = str(raw).replace("\n", " ")
    if "(" in s:
        s = s[:s.index("(")]
    return s.strip().lower()


def parse_dd(value):
    """Convert a D&D cell value to int or None. '-' and None -> None."""
    if value is None:
        return None
    if isinstance(value, str) and value.strip() in ("-", ""):
        return None
    try:
        return int(value)
    except (ValueError, TypeError):
        return None


def non_null_count(rec):
    """Count how many D&D fields are non-null."""
    fields = ("dem_pol", "det_pol", "comb_pol", "dem_pod", "det_pod", "comb_pod")
    return sum(1 for f in fields if rec.get(f) is not None)


def get_cell(row, idx):
    """Safely get a cell value by 0-based index."""
    if len(row) > idx:
        return row[idx]
    return None


# ---------------------------------------------------------------------------
# Main extraction
# ---------------------------------------------------------------------------

def extract():
    wb = openpyxl.load_workbook(EXCEL_PATH, read_only=True, data_only=True)
    ws = wb[SHEET_NAME]

    # raw_data: {route_key: {carrier_name: [row_record, ...]}}
    # We collect all rows first, then apply the preference rules.
    from collections import defaultdict
    raw_data = defaultdict(lambda: defaultdict(list))

    for row_num, row in enumerate(ws.iter_rows(values_only=True), 1):
        if row_num <= 3:          # header rows
            continue

        # -- Determine current route --
        pol_raw = get_cell(row, IDX_POL)   # col H repeats every row
        pod_raw = get_cell(row, IDX_POD)   # col I repeats every row

        if pol_raw is None:
            continue  # no route info on this row

        pol_name = normalise_pol(str(pol_raw))
        if pol_name not in POL_NAME_TO_LOCODE:
            continue  # skip routes we don't care about

        # Check POD is Laemchabang
        if pod_raw is None:
            continue
        pod_str = str(pod_raw).strip().lower()
        if "laemchabang" not in pod_str:
            continue  # not our target POD

        pol_locode = POL_NAME_TO_LOCODE[pol_name]
        route_key = f"{pol_locode}->{POD_LOCODE}"

        # -- Carrier --
        carrier_raw = get_cell(row, IDX_CARRIER)
        if not carrier_raw:
            continue
        carrier = str(carrier_raw).strip()
        if not carrier:
            continue

        # -- Nominated flag --
        nominated_raw = get_cell(row, IDX_NOMINATED)
        nominated = bool(nominated_raw and str(nominated_raw).strip())

        # -- Vessel carrier --
        vessel_raw = get_cell(row, IDX_VESSEL)
        vessel = str(vessel_raw).strip() if vessel_raw else None
        if vessel == "-" or vessel == "":
            vessel = None

        # -- D&D values --
        rec = {
            "dem_pol":        parse_dd(get_cell(row, IDX_DEM_POL)),
            "det_pol":        parse_dd(get_cell(row, IDX_DET_POL)),
            "comb_pol":       parse_dd(get_cell(row, IDX_COMB_POL)),
            "dem_pod":        parse_dd(get_cell(row, IDX_DEM_POD)),
            "det_pod":        parse_dd(get_cell(row, IDX_DET_POD)),
            "comb_pod":       parse_dd(get_cell(row, IDX_COMB_POD)),
            "vessel_carrier": vessel,
            "nominated":      nominated,
            "_row":           row_num,
        }

        raw_data[route_key][carrier].append(rec)

    # -- Apply preference rules --
    # Per (route_key, carrier_J):
    #   1. Prefer nominated=True row.
    #   2. Otherwise take row with most non-null D&D values.
    result = {}
    for route_key in sorted(raw_data.keys()):
        result[route_key] = {}
        for carrier, records in sorted(raw_data[route_key].items()):
            nominated_rows = [r for r in records if r["nominated"]]
            if nominated_rows:
                best = nominated_rows[0]  # first nominated row
            else:
                best = max(records, key=non_null_count)

            result[route_key][carrier] = {
                "dem_pol":        best["dem_pol"],
                "det_pol":        best["det_pol"],
                "comb_pol":       best["comb_pol"],
                "dem_pod":        best["dem_pod"],
                "det_pod":        best["det_pod"],
                "comb_pod":       best["comb_pod"],
                "vessel_carrier": best["vessel_carrier"],
            }

    return result


# ---------------------------------------------------------------------------
# Print & save
# ---------------------------------------------------------------------------

def main():
    print("Extracting D&D free-time values ...")
    data = extract()

    # Pretty-print
    for route_key, carriers in data.items():
        print(f"\n{'='*60}")
        print(f"Route: {route_key}  ({len(carriers)} carriers)")
        print(f"{'='*60}")
        for carrier, vals in carriers.items():
            print(f"  {carrier:<35} vessel={vals['vessel_carrier']}")
            print(f"    POL: DEM={vals['dem_pol']}, DET={vals['det_pol']}, COMB={vals['comb_pol']}")
            print(f"    POD: DEM={vals['dem_pod']}, DET={vals['det_pod']}, COMB={vals['comb_pod']}")

    with open(OUTPUT_PATH, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, ensure_ascii=False)

    total = sum(len(v) for v in data.values())
    print(f"\nSaved {total} carrier records across {len(data)} routes to:")
    print(f"  {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
