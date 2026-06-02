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


def generate_json(cellmap, indices, output_path):
    """cellmap: {route_key: {carrier: {column_letter: value}}} from harness.collect()."""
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
        carrier_cells = cellmap.get(route_key, {})

        # remarks are route-level (same AD value on every carrier row)
        first = route["carriers"][0] if route["carriers"] else None
        remarks = carrier_cells.get(first, {}).get("AD", "") if first else ""

        route_entry = {
            "pol_name": route["pol_name"],
            "pod_name": route["pod_name"],
            "remarks":  remarks,
            "carriers": {},
        }

        for carrier in route["carriers"]:
            c = carrier_cells.get(carrier, {})   # {column_letter: value}

            route_entry["carriers"][carrier] = {
                "transit_days":  c.get("P") or None,
                "frequency":     c.get("Q") or None,
                "transshipment": c.get("R") or None,
                "vessel":        c.get("S") or None,
                "cy_cutoff_day": c.get("T") or None,
                "etd_day":       c.get("U") or None,
                "eta_day":       c.get("W") or None,
                # D&D pending live API — see fowarder/dd_scraper/client.py
                "dem_pol":   c.get("X")  or None,
                "det_pol":   c.get("Y")  or None,
                "comb_pol":  c.get("Z")  or None,
                "dem_pod":   c.get("AA") or None,
                "det_pod":   c.get("AB") or None,
                "comb_pod":  c.get("AC") or None,
                "dd_source": None,
                "ttap_comment": c.get("AE") or None,
            }

        out["routes"][route_key] = route_entry

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)

    return output_path
