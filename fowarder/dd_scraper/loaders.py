"""
D&D data loaders — JSON file readers and priority resolver.

Loads D&D free-time data from two committed JSON files:
  data/dd_contracted.json  — negotiated CN->TH terms (extracted from reference Excel)
  data/dd_standard.json    — manually-maintained CA/JP->TH published tariffs

Priority chain (get_dd_for_carrier):
  1. contracted  — dd_contracted.json (highest priority)
  2. std         — dd_standard.json
  3. blank       — no data found

Web scraping was removed — all carrier sites block text extraction.
See docs/adr/0001-remove-shippingrates-and-dd-webscraper.md for details.
"""

import json
import os

from fowarder.config import FORWARDER_VESSEL_MAP

_PROJECT_ROOT       = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_DATA_DIR           = os.path.join(_PROJECT_ROOT, "data")
_DD_CONTRACTED_PATH = os.path.join(_DATA_DIR, "dd_contracted.json")
_DD_STANDARD_PATH   = os.path.join(_DATA_DIR, "dd_standard.json")
_dd_contracted_cache = None
_dd_standard_cache   = None

# NYK LINE merged into ONE April 2018 — standard D&D published under ONE's tariff
_STD_CARRIER_ALIAS = {
    "NYK LINE": "OCEAN NETWORK EXPRESS",
}


def load_contracted_dd():
    """
    Load data/dd_contracted.json.
    Returns {"CNDLC->THLCH": {"MAERSK": {dem_pol, ...}, ...}, ...}
    """
    global _dd_contracted_cache
    if _dd_contracted_cache is not None:
        return _dd_contracted_cache
    if not os.path.exists(_DD_CONTRACTED_PATH):
        print("  [DD] dd_contracted.json not found -- run scripts/extract_dd.py first")
        _dd_contracted_cache = {}
        return {}
    try:
        with open(_DD_CONTRACTED_PATH, encoding="utf-8") as f:
            _dd_contracted_cache = json.load(f)
        total = sum(len(v) for v in _dd_contracted_cache.values())
        print(f"  [DD] contracted: {len(_dd_contracted_cache)} routes, {total} carrier records")
    except Exception as e:
        print(f"  [DD] contracted load failed: {e}")
        _dd_contracted_cache = {}
    return _dd_contracted_cache


def load_standard_dd():
    """
    Load data/dd_standard.json.
    Skips all-None stubs and metadata keys starting with '_'.
    Returns {"CAVAN->THLCH": {"OCEAN NETWORK EXPRESS": {dem_pol, ...}, ...}, ...}
    """
    global _dd_standard_cache
    if _dd_standard_cache is not None:
        return _dd_standard_cache
    if not os.path.exists(_DD_STANDARD_PATH):
        _dd_standard_cache = {}
        return {}
    try:
        with open(_DD_STANDARD_PATH, encoding="utf-8") as f:
            raw = json.load(f)
        _DD_FIELDS = {"dem_pol", "det_pol", "comb_pol", "dem_pod", "det_pod", "comb_pod"}
        result = {}
        for rkey, carriers in raw.items():
            if rkey.startswith("_") or not isinstance(carriers, dict):
                continue
            route_data = {}
            for carrier, entry in carriers.items():
                if carrier.startswith("_") or not isinstance(entry, dict):
                    continue
                if any(entry.get(f) is not None for f in _DD_FIELDS):
                    route_data[carrier] = {f: entry.get(f) for f in _DD_FIELDS}
            if route_data:
                result[rkey] = route_data
        _dd_standard_cache = result
        total = sum(len(v) for v in result.values())
        print(f"  [DD] standard: {len(result)} routes, {total} carrier records")
    except Exception as e:
        print(f"  [DD] standard load failed: {e}")
        _dd_standard_cache = {}
    return _dd_standard_cache


def get_std_carrier_alias(carrier: str) -> str | None:
    """Return alias carrier name for standard D&D lookup, or None."""
    return _STD_CARRIER_ALIAS.get(carrier)


def get_dd_for_carrier(route_key, carrier_name, contracted):
    """
    Get D&D free-time data for a carrier on a route.

    Priority: contracted > dd_standard.json > None.
    Forwarders inherit from vessel carrier via FORWARDER_VESSEL_MAP.
    NYK LINE resolved to ONE via _STD_CARRIER_ALIAS.

    Returns {dem_pol, det_pol, comb_pol, dem_pod, det_pod, comb_pod, source} or None.
    """
    _EMPTY = {"dem_pol": None, "det_pol": None, "comb_pol": None,
              "dem_pod": None, "det_pod": None, "comb_pod": None}
    _std_alias = get_std_carrier_alias(carrier_name)

    def _lookup(data_dict, rkey, cname):
        route_data = data_dict.get(rkey, {})
        if cname in route_data:
            return route_data[cname]
        vessel_carrier = FORWARDER_VESSEL_MAP.get(rkey, {}).get(cname)
        if vessel_carrier and vessel_carrier in route_data:
            return route_data[vessel_carrier]
        return None

    def _has_data(entry):
        return entry and any(entry.get(k) is not None for k in _EMPTY)

    # 1. Contracted
    entry = _lookup(contracted or {}, route_key, carrier_name)
    if _has_data(entry):
        result = {k: entry.get(k) for k in _EMPTY}
        result["source"] = "contracted"
        return result

    # 2. Static standard JSON
    std_json = load_standard_dd()
    entry = _lookup(std_json, route_key, carrier_name)
    if not entry and _std_alias:
        entry = _lookup(std_json, route_key, _std_alias)
    if _has_data(entry):
        result = {k: entry.get(k) for k in _EMPTY}
        result["source"] = "std"
        return result

    return None


def fmt_dd_cell(value, source):
    """Format D&D cell. Contracted = plain int, std = int + '(std)' tag."""
    if value is None:
        return ""
    if source == "std":
        return f"{value} (std)"
    return str(value)
