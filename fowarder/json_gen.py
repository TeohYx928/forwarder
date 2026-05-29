"""
JSON generator — Freight Summary data export.

Output structure:
  {
    "generated_at": "YYYY-MM-DD HH:MM",
    "market_indices": { fbx_global, fbx_change_week, scfi, wci },
    "routes": {
      "CNDLC->THLCH": {
        "pol_name": "Dalian (CN)",
        "pod_name": "Laemchabang (TH)",
        "remarks": "...",
        "carriers": {
          "MAERSK": {
            "transit_days", "frequency", "transshipment", "vessel",
            "cy_cutoff_day", "etd_day", "eta_day",
            "dem_pol", "det_pol", "comb_pol",
            "dem_pod", "det_pod", "comb_pod",
            "dd_source", "ttap_comment"
          }
        }
      }
    }
  }

Only auto-filled columns are included. Manual columns (K-N, O, C-F, J, AF-AG) are omitted.
D&D values are raw integers (not formatted strings) with dd_source indicating the origin.
remarks is at route level (same for all carriers on a route).
"""

import json
import os
from datetime import datetime

from fowarder.config import ROUTES, LOCODE_TO_COUNTRY
from fowarder.freightpulse.client import build_fp_remarks, build_fp_ttap_comment
from fowarder.shippingrates.client import parse_sr_schedule_for_carrier
from fowarder.gocomet.client import get_schedule_for_carrier
from fowarder.dd_scraper.scraper import load_contracted_dd, get_dd_for_carrier


def generate_json(
    congestion, carriers_perf, disruptions, indices,
    dd_by_country, raw_schedules, scraped_schedules,
    output_path,
    standard_dd=None,
):
    generated_at  = datetime.now().strftime("%Y-%m-%d %H:%M")
    contracted_dd = load_contracted_dd()

    out = {
        "generated_at": generated_at,
        "market_indices": {
            "fbx_global":       indices.get("fbx_global") if indices else None,
            "fbx_change_week":  indices.get("fbx_change_week") if indices else None,
            "scfi":             indices.get("scfi") if indices else None,
            "wci":              indices.get("wci") if indices else None,
        },
        "routes": {},
    }

    for route in ROUTES:
        pol_code  = route["pol_code"]
        pod_code  = route["pod_code"]
        route_key = f"{pol_code}->{pod_code}"
        raw_sched     = raw_schedules.get(route_key, {})
        scraped_sched = scraped_schedules.get(route_key, {})

        route_entry = {
            "pol_name": route["pol_name"],
            "pod_name": route["pod_name"],
            "remarks":  build_fp_remarks(pol_code, pod_code, disruptions, congestion),
            "carriers": {},
        }

        for carrier in route["carriers"]:
            sched = parse_sr_schedule_for_carrier(raw_sched, carrier)
            if not sched:
                sched = get_schedule_for_carrier(scraped_sched, carrier)

            dd     = get_dd_for_carrier(route_key, carrier, contracted_dd, standard_dd)
            dd_src = dd.get("source") if dd else None

            route_entry["carriers"][carrier] = {
                "transit_days":  sched.get("transit_days") or None,
                "frequency":     sched.get("frequency") or None,
                "transshipment": sched.get("transshipment") or None,
                "vessel":        sched.get("vessel") or None,
                "cy_cutoff_day": sched.get("cy_cutoff_day") or None,
                "etd_day":       sched.get("etd_day") or None,
                "eta_day":       sched.get("eta_day") or None,
                "dem_pol":       dd.get("dem_pol")  if dd else None,
                "det_pol":       dd.get("det_pol")  if dd else None,
                "comb_pol":      dd.get("comb_pol") if dd else None,
                "dem_pod":       dd.get("dem_pod")  if dd else None,
                "det_pod":       dd.get("det_pod")  if dd else None,
                "comb_pod":      dd.get("comb_pod") if dd else None,
                "dd_source":     dd_src,
                "ttap_comment":  build_fp_ttap_comment(carrier, carriers_perf) or None,
            }

        out["routes"][route_key] = route_entry

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)

    return output_path
