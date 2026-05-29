"""
Freight Summary Excel Generator — multi-platform
Sources: FreightPulse API + ShippingRates.org API

Usage:
    python main.py            # normal run (uses cache where available)
    python main.py --refresh  # force-refresh all API calls (costs SR budget)
"""

import os
import sys
from datetime import datetime

from fowarder.config import ROUTES, LOCODE_TO_COUNTRY
from fowarder.freightpulse.client import fetch_fp_all
from fowarder.shippingrates.client import fetch_all_dd, fetch_all_schedules
from fowarder.gocomet.client import scrape_schedule_for_route
from fowarder.excel_gen import generate_excel

try:
    from fowarder.dd_scraper.scraper import fetch_standard_dd as _fetch_std_dd
    _HAS_DD_SCRAPER = True
except ImportError:
    _HAS_DD_SCRAPER = False


def main():
    force_refresh = "--refresh" in sys.argv

    print("=" * 60)
    print("  Freight Summary Excel Generator (multi-platform)")
    print(f"  {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    if force_refresh:
        print("  Mode: FORCE REFRESH (will call live APIs)")
    else:
        print("  Mode: use cache where available (saves SR budget)")
    print("=" * 60)

    # ---- 1. FreightPulse ----
    print()
    congestion, carriers_perf, disruptions, indices = fetch_fp_all()

    # ---- 2. ShippingRates D&D ----
    # Unique countries across all routes (both POL and POD)
    dd_by_country = fetch_all_dd(ROUTES, LOCODE_TO_COUNTRY)

    # ---- 3. ShippingRates vessel schedules (API - works for India routes) ----
    raw_schedules = fetch_all_schedules(ROUTES)

    # ---- 4. Standard D&D scraping for CA/JP routes ----
    standard_dd = {}
    if _HAS_DD_SCRAPER:
        print("\nScraping standard D&D tariffs (CA/JP routes)...")
        for pol_cc, pod_cc in [("CA", "TH"), ("JP", "TH")]:
            try:
                result = _fetch_std_dd(pol_cc, pod_cc, force=force_refresh)
                # Store keyed by route
                for route in ROUTES:
                    if LOCODE_TO_COUNTRY.get(route["pol_code"]) == pol_cc and \
                       LOCODE_TO_COUNTRY.get(route["pod_code"]) == pod_cc:
                        rkey = f"{route['pol_code']}->{route['pod_code']}"
                        standard_dd[rkey] = result
            except Exception as e:
                print(f"  [DD std] {pol_cc}->{pod_cc} failed: {e}")
    else:
        print("\n  [DD std] dd_scraper.py not found — skipping standard D&D")

    # ---- 5. GoComet API (direct requests, no browser) ----
    print("\nFetching schedule data (GoComet API)...")
    scraped_schedules = {}
    for route in ROUTES:
        key = f"{route['pol_code']}->{route['pod_code']}"
        scraped_schedules[key] = scrape_schedule_for_route(
            route["pol_code"], route["pod_code"],
            force=force_refresh,
        )

    # ---- 6. Generate Excel ----
    os.makedirs("output", exist_ok=True)
    output_path = os.path.join("output", f"Freight_Summary_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx")
    print(f"\nGenerating: {output_path} ...")

    generate_excel(
        congestion, carriers_perf, disruptions, indices,
        dd_by_country, raw_schedules, scraped_schedules,
        output_path,
        standard_dd=standard_dd,
    )

    # ---- Summary ----
    total_rows = sum(len(r["carriers"]) for r in ROUTES)
    print(f"\n[ok] Done -- {output_path}")
    print(f"\n   Routes   : {len(ROUTES)}")
    print(f"   Data rows: {total_rows}")
    print()
    print("   Auto-filled columns:")
    print("     P     Transit day            (GoComet API)")
    print("     Q     Frequency weekly       (GoComet API)")
    print("     R     Transhipment Port      (GoComet API)")
    print("     S     Vessel/Provider        (GoComet API)")
    print("     T     CY Closed              (ETD-2 estimate, GoComet has no cutoff)")
    print("     U     Day of ETD from POL    (GoComet API)")
    print("     W     Duration POD to inland (GoComet API)")
    print("     X-Z   DEM / DET / Combined (POL)  (dd_contracted.json = negotiated terms)")
    print("     AA-AC DEM / DET / Combined (POD)  (dd_contracted.json > dd_standard.json)")
    print("     AD    Remarks                (FreightPulse port congestion + disruptions)")
    print("     AE    TTAP Comment           (FreightPulse carrier performance)")
    print("     Row 1 Market index banner    (FreightPulse freight-rates)")
    print()
    print("   D&D source priority (per cell):")
    print("     1. contracted  -- dd_contracted.json (negotiated, CN routes)")
    print("     2. std         -- dd_standard.json   (published tariff, CA/JP routes)")
    print("     3. std(auto)   -- dd_scraper.py      (web-scraped, fallback)")
    print("     4. blank       -- no data found")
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
    print("     CA->TH  : ONE -- 7d DEM + 7d DET (std); others blank (manual/TODO)")
    print("     JP->TH  : ONE/NYK -- 7d DEM + 7d DET (std); others blank (manual/TODO)")
    print("     To add more std data: edit dd_standard.json")
    print()


if __name__ == "__main__":
    main()
