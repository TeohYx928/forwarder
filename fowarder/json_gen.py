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
            "dem_pol", "det_pol", "comb_pol",       // null — pending live D&D API
            "dem_pod", "det_pod", "comb_pod",       // null — pending live D&D API
            "dd_source",                            // null until live source integrated
            "ttap_comment"
          }
        }
      }
    }
  }

D&D fields (X-AC) are null pending live API integration.
See fowarder/dd_scraper/client.py and docs/adr/0002-remove-manual-dd-data.md.
"""

import json
import os
from datetime import datetime

from fowarder.config import ROUTES
from fowarder.freightpulse.client import build_fp_remarks, build_fp_ttap_comment
from fowarder.gocomet.client import get_schedule_for_carrier


def generate_json(
    congestion, carriers_perf, disruptions, indices,
    scraped_schedules,
    output_path,
):
    generated_at = datetime.now().strftime("%Y-%m-%d %H:%M")

    out = {
        "generated_at": generated_at,
        "market_indices": {
            "fbx_global":      indices.get("fbx_global")      if indices else None,
            "fbx_change_week": indices.get("fbx_change_week") if indices else None,
            "scfi":            indices.get("scfi")             if indices else None,
            "wci":             indices.get("wci")              if indices else None,
        },
        "routes": {},
    }

    for route in ROUTES:
        pol_code      = route["pol_code"]
        pod_code      = route["pod_code"]
        route_key     = f"{pol_code}->{pod_code}"
        scraped_sched = scraped_schedules.get(route_key, {})

        route_entry = {
            "pol_name": route["pol_name"],
            "pod_name": route["pod_name"],
            "remarks":  build_fp_remarks(pol_code, pod_code, disruptions, congestion),
            "carriers": {},
        }

        for carrier in route["carriers"]:
            sched = get_schedule_for_carrier(scraped_sched, carrier)

            route_entry["carriers"][carrier] = {
                "transit_days":  sched.get("transit_days") or None,
                "frequency":     sched.get("frequency")    or None,
                "transshipment": sched.get("transshipment") or None,
                "vessel":        sched.get("vessel")        or None,
                "cy_cutoff_day": sched.get("cy_cutoff_day") or None,
                "etd_day":       sched.get("etd_day")       or None,
                "eta_day":       sched.get("eta_day")       or None,
                # D&D pending live API — see fowarder/dd_scraper/client.py
                "dem_pol":   None,
                "det_pol":   None,
                "comb_pol":  None,
                "dem_pod":   None,
                "det_pod":   None,
                "comb_pod":  None,
                "dd_source": None,
                "ttap_comment": build_fp_ttap_comment(carrier, carriers_perf) or None,
            }

        out["routes"][route_key] = route_entry

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)

    return output_path
