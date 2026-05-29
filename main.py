"""
Freight Summary Generator — multi-platform
Sources: FreightPulse API + GoComet API

Usage:
    python main.py                        # Excel output (default)
    python main.py --output json          # JSON output
    python main.py --output both          # Excel + JSON
    python main.py --refresh              # force-refresh all API calls
    python main.py --output json --refresh
"""

import argparse
import os
from datetime import datetime

from fowarder.config import ROUTES
from fowarder.freightpulse.client import fetch_fp_all
from fowarder.gocomet.client import scrape_schedule_for_route
from fowarder.excel_gen import generate_excel
from fowarder.json_gen import generate_json


def main():
    parser = argparse.ArgumentParser(description="Freight Summary Generator")
    parser.add_argument(
        "--output",
        choices=["excel", "json", "both"],
        default="excel",
        help="Output format: excel (default), json, or both",
    )
    parser.add_argument(
        "--refresh",
        action="store_true",
        help="Force-refresh all API calls (burns GoComet free tier quota)",
    )
    args = parser.parse_args()

    print("=" * 60)
    print("  Freight Summary Generator (multi-platform)")
    print(f"  {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"  Output : {args.output}")
    if args.refresh:
        print("  Mode   : FORCE REFRESH (will call live APIs)")
    else:
        print("  Mode   : use cache where available (saves quota)")
    print("=" * 60)

    # ---- 1. FreightPulse ----
    print()
    congestion, carriers_perf, disruptions, indices = fetch_fp_all()

    # ---- 2. GoComet schedules ----
    print("\nFetching schedule data (GoComet API)...")
    scraped_schedules = {}
    for route in ROUTES:
        key = f"{route['pol_code']}->{route['pod_code']}"
        scraped_schedules[key] = scrape_schedule_for_route(
            route["pol_code"], route["pod_code"],
            force=args.refresh,
        )

    # ---- 3. Generate output ----
    os.makedirs("output", exist_ok=True)
    timestamp    = datetime.now().strftime("%Y%m%d_%H%M")
    shared_args  = (congestion, carriers_perf, disruptions, indices, scraped_schedules)
    outputs      = []

    if args.output in ("excel", "both"):
        path = os.path.join("output", f"Freight_Summary_{timestamp}.xlsx")
        print(f"\nGenerating Excel: {path} ...")
        generate_excel(*shared_args, path)
        outputs.append(path)

    if args.output in ("json", "both"):
        path = os.path.join("output", f"Freight_Summary_{timestamp}.json")
        print(f"\nGenerating JSON: {path} ...")
        generate_json(*shared_args, path)
        outputs.append(path)

    # ---- Summary ----
    total_rows = sum(len(r["carriers"]) for r in ROUTES)
    print(f"\n[ok] Done")
    for p in outputs:
        print(f"     {p}")
    print(f"\n   Routes   : {len(ROUTES)}")
    print(f"   Data rows: {total_rows}")
    print()
    print("   Auto-filled columns:")
    print("     P     Transit day            (GoComet API)")
    print("     Q     Frequency weekly       (GoComet API)")
    print("     R     Transhipment Port      (GoComet API)")
    print("     S     Vessel/Provider        (GoComet API)")
    print("     T     CY Closed              (ETD-2 estimate)")
    print("     U     Day of ETD from POL    (GoComet API)")
    print("     W     Duration POD to inland (GoComet API)")
    print("     X-Z   DEM / DET / Combined (POL)  (dd_contracted.json)")
    print("     AA-AC DEM / DET / Combined (POD)  (dd_contracted.json > dd_standard.json)")
    print("     AD    Remarks                (FreightPulse port congestion + disruptions)")
    print("     AE    TTAP Comment           (FreightPulse carrier performance)")
    print("     Row 1 Market index banner    (FreightPulse freight-rates)")
    print()
    print("   D&D source priority (per cell):")
    print("     1. contracted  -- dd_contracted.json (negotiated, CN routes)")
    print("     2. std         -- dd_standard.json   (published tariff, CA/JP routes)")
    print("     3. blank       -- no data found")
    print()
    print("   Blank columns (manual input required):")
    print("     K-N   Selling rates (Current + New 20ft/40ft)")
    print("     O     Freight condition / surcharge terms")
    print("     C-F   WisE Route ID / Desc / Calendar / Forecast")
    print("     J     Final Nominated Carrier")
    print("     AF-AG Importer / Exporter Comment")
    print()
    print("   D&D coverage status:")
    print("     CN->TH  : contracted terms from dd_contracted.json (most carriers)")
    print("     CA->TH  : ONE -- 7d DEM + 7d DET (std); others blank")
    print("     JP->TH  : ONE/NYK -- 7d DEM + 7d DET (std); others blank")
    print("     To add more std data: edit data/dd_standard.json")
    print()


if __name__ == "__main__":
    main()
