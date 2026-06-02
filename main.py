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
from fowarder.harness import collect
from fowarder.harness.runner import market_indices
from fowarder.gocomet.client import cache_status, clear_cache
from fowarder.excel_gen import generate_excel
from fowarder.json_gen import generate_json


def _print_cache_status():
    rows = cache_status()
    print("GoComet cache status (cache/scrape/):")
    if not rows:
        print("  (empty)")
        return
    print(f"  {'FILE':<34} {'KIND':<10} {'AGE':>10} {'TTL':>8}  STATE")
    for r in rows:
        age = f"{r['age_h']:.1f}h" if r["age_h"] is not None else "?"
        ttl = f"{r['ttl_h']}h" if r["ttl_h"] is not None else "-"
        if r["age_h"] is None:
            state = "CORRUPT"
        elif r["fresh"] is True:
            state = "fresh (HIT)"
        elif r["fresh"] is False:
            state = "STALE (miss)"
        else:
            state = "-"
        print(f"  {r['name']:<34} {r['kind']:<10} {age:>10} {ttl:>8}  {state}")


def _do_clear_cache(which):
    print(f"Clearing GoComet cache: {which}")
    if which in ("schedules", "all"):
        print("  WARNING: next run re-fetches schedules -> burns GoComet quota (3 searches/month).")
    n = clear_cache(which)
    print(f"  deleted {n} file(s).")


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
    parser.add_argument(
        "--cache-status",
        action="store_true",
        help="Show GoComet cache files (age / TTL / fresh-or-stale), then exit",
    )
    parser.add_argument(
        "--clear-cache",
        nargs="?",
        const="schedules",
        choices=["schedules", "ports", "all"],
        metavar="schedules|ports|all",
        help="Delete cached files then exit (default: schedules). "
             "Clearing schedules burns quota on the next run.",
    )
    args = parser.parse_args()

    # ---- cache management actions: do, then exit (no pipeline) ----
    if args.cache_status:
        _print_cache_status()
        return
    if args.clear_cache is not None:
        _do_clear_cache(args.clear_cache)
        return

    print("=" * 60)
    print("  Freight Summary Generator (multi-platform)")
    print(f"  {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"  Output : {args.output}")
    if args.refresh:
        print("  Mode   : FORCE REFRESH (will call live APIs)")
    else:
        print("  Mode   : use cache where available (saves quota)")
    print("=" * 60)

    # ---- 1. Collect all sources via harness ----
    print()
    cellmap = collect(ROUTES, force=args.refresh)
    indices = market_indices()

    # ---- 2. Generate output ----
    os.makedirs("output", exist_ok=True)
    timestamp    = datetime.now().strftime("%Y%m%d_%H%M")
    shared_args  = (cellmap, indices)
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
