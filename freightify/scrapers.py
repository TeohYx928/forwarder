"""
scrapers.py — GoComet public API client (no browser needed)

GoComet exposes two public endpoints:
  1. library.gocomet.com/api/v1/ports?search_query[keyword]=<name>  -> port UUID
  2. tracking.gocomet.com/api/v1/public/vessel-schedules?schedule[pol_id]=UUID&schedule[pod_id]=UUID
     -> {carriers:[str], data:[sailing...], usage_info:{...}}

Free tier: 3 searches/month. Cache 30 days to stay within limit.
"""

import json
import os
import requests
from datetime import datetime, timedelta

# ---------------------------------------------------------------------------
# CONSTANTS
# ---------------------------------------------------------------------------

_PORT_NAMES = {
    "CNDLC": "Dalian",
    "CNNSA": "Nansha",
    "CNSHA": "Shanghai",
    "CAVAN": "Vancouver",
    "JPTYO": "Tokyo",
    "THLCH": "Laem Chabang",
}

_GC_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Referer": "https://www.gocomet.com/",
    "Accept": "application/json",
    "Origin": "https://www.gocomet.com",
}

# Map GoComet carrier_name -> our canonical carrier name
_GC_CARRIER_MAP = {
    "CMA CGM":         "CMA CGM",
    "Evergreen":       "EVERGREEN",
    "EVERGREEN":       "EVERGREEN",
    "KMTC":            "KMTC",
    "Maersk":          "MAERSK",
    "MAERSK":          "MAERSK",
    "ONE Line":        "OCEAN NETWORK EXPRESS",
    "ONE":             "OCEAN NETWORK EXPRESS",
    "RCL":             "RCL",
    "COSCO":           "COSCO",
    "COSCO Shipping":  "COSCO",
    "Yang Ming":       "YANG MING",
    "YANG MING":       "YANG MING",
    "MSC":             "MSC",
    "Wan Hai":         "WAN HAI LINES",
    "WAN HAI":         "WAN HAI LINES",
    "SITC":            "SITC CONTAINER LINES",
    "OOCL":            "OOCL",
    "NYK Line":        "NYK LINE",
    "NYK":             "NYK LINE",
    "PIL":             "PIL",
    "Hapag-Lloyd":     "HAPAG-LLOYD",
    "HAPAG-LLOYD":     "HAPAG-LLOYD",
    "HAPAG LLOYD":     "HAPAG-LLOYD",
    "Hapag Lloyd":     "HAPAG-LLOYD",
    "ZIM":             "ZIM",
}

# Carrier aliases for reverse lookup (get_schedule_for_carrier)
_CARRIER_ALIASES = {
    "COSCO":                        "COSCO",
    "COSCO SHIPPING":               "COSCO",
    "COSCO CONTAINER LINES":        "COSCO",
    "OCEAN NETWORK EXPRESS":        "OCEAN NETWORK EXPRESS",
    "ONE":                          "OCEAN NETWORK EXPRESS",
    "MAERSK":                       "MAERSK",
    "MAERSK LINE":                  "MAERSK",
    "EVERGREEN":                    "EVERGREEN",
    "EVERGREEN MARINE":             "EVERGREEN",
    "WAN HAI":                      "WAN HAI LINES",
    "WAN HAI LINES":                "WAN HAI LINES",
    "YANG MING":                    "YANG MING",
    "YANG MING MARINE TRANSPORT":   "YANG MING",
    "NYK":                          "NYK LINE",
    "NYK LINE":                     "NYK LINE",
    "NIPPON YUSEN":                 "NYK LINE",
    "SITC":                         "SITC CONTAINER LINES",
    "SITC CONTAINER LINES":         "SITC CONTAINER LINES",
    "OOCL":                         "OOCL",
    "ORIENT OVERSEAS":              "OOCL",
    "CMA CGM":                      "CMA CGM",
    "MSC":                          "MSC",
    "HAPAG-LLOYD":                  "HAPAG-LLOYD",
    "HAPAG LLOYD":                  "HAPAG-LLOYD",
    "KMTC":                         "KMTC",
    "RCL":                          "RCL",
    "PIL":                          "PIL",
    "ZIM":                          "ZIM",
}

# ---------------------------------------------------------------------------
# CACHE
# ---------------------------------------------------------------------------
_CACHE_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "cache", "scrape")
os.makedirs(_CACHE_DIR, exist_ok=True)


def _cache_path(key):
    return os.path.join(_CACHE_DIR, f"{key}.json")


def _load_cache(key, max_age_hours=24):
    path = _cache_path(key)
    if not os.path.exists(path):
        return None
    try:
        with open(path, encoding="utf-8") as f:
            blob = json.load(f)
        saved = datetime.fromisoformat(blob["saved_at"])
        if datetime.now() - saved < timedelta(hours=max_age_hours):
            return blob["data"]
    except Exception:
        pass
    return None


def _save_cache(key, data):
    try:
        with open(_cache_path(key), "w", encoding="utf-8") as f:
            json.dump({"saved_at": datetime.now().isoformat(), "data": data}, f)
    except Exception as e:
        print(f"  [scrape] cache write error: {e}")


# ---------------------------------------------------------------------------
# PORT UUID LOOKUP
# ---------------------------------------------------------------------------

def _lookup_port_uuid(keyword, locode=None, force=False):
    """
    GET library.gocomet.com/api/v1/ports?search_query[keyword]=<keyword>
    If locode given, prefer port where port["code"] == locode.
    Returns port UUID string or None.
    Cache: 90 days (port UUIDs don't change).
    """
    cache_key = f"port_uuid_{locode or keyword.lower().replace(' ', '_')}"
    if not force:
        cached = _load_cache(cache_key, max_age_hours=2160)  # 90 days
        if cached is not None:
            return cached

    try:
        resp = requests.get(
            "https://library.gocomet.com/api/v1/ports",
            params={"search_query[keyword]": keyword},
            headers=_GC_HEADERS,
            timeout=15,
        )
        resp.raise_for_status()
        ports = resp.json().get("ports", [])
        if not ports:
            print(f"  [GoComet] port not found: {keyword!r}")
            return None

        # Prefer port whose code matches our LOCODE exactly
        uuid = None
        if locode:
            for p in ports:
                if p.get("code", "").upper() == locode.upper():
                    uuid = p.get("id")
                    break
        if not uuid:
            uuid = ports[0].get("id")

        _save_cache(cache_key, uuid)
        return uuid
    except Exception as e:
        print(f"  [GoComet] port lookup failed for {keyword!r}: {e}")
        return None


# ---------------------------------------------------------------------------
# SCHEDULE FETCH
# ---------------------------------------------------------------------------

def _fetch_gocomet_raw(pol_uuid, pod_uuid):
    """
    GET tracking.gocomet.com/api/v1/public/vessel-schedules
    Returns raw JSON dict or {}.
    NOT cached here — caller handles caching.
    """
    try:
        resp = requests.get(
            "https://tracking.gocomet.com/api/v1/public/vessel-schedules",
            params={
                "schedule[pol_id]": pol_uuid,
                "schedule[pod_id]": pod_uuid,
            },
            headers=_GC_HEADERS,
            timeout=30,
        )
        resp.raise_for_status()
        return resp.json()
    except Exception as e:
        print(f"  [GoComet] schedule fetch failed: {e}")
        return {}


def _parse_gocomet_data(raw):
    """
    Parse GoComet vessel-schedules response.
    raw["data"] = list of sailings, each:
      {carrier_name, transit (float), transshipment (int),
       etd (YYYY-MM-DD), eta (YYYY-MM-DD),
       leg: [{vessel_name, voyage_number, service_name, pol:{etd,name,facility_code}, pod:{...}}]}

    Returns list of normalized sailing dicts.
    """
    sailings_raw = raw.get("data", [])
    if not isinstance(sailings_raw, list):
        return []

    out = []
    for item in sailings_raw:
        if not isinstance(item, dict):
            continue

        carrier_gc = item.get("carrier_name", "")
        carrier = _GC_CARRIER_MAP.get(carrier_gc, carrier_gc.upper())

        etd_raw = item.get("etd", "")
        eta_raw = item.get("eta", "")
        transit = item.get("transit")  # float days
        transship_count = item.get("transshipment", 0)  # int

        etd_dt = _parse_dt(etd_raw)
        eta_dt = _parse_dt(eta_raw)

        # Get vessel + service from first leg
        vessel = ""
        service = ""
        voyage = ""
        legs = item.get("leg", [])
        if legs and isinstance(legs, list):
            first_leg = legs[0]
            vessel = first_leg.get("vessel_name", "") or ""
            service = first_leg.get("service_name", "") or ""
            voyage = first_leg.get("voyage_number", "") or ""

        # Extract intermediate transshipment port names
        transship_ports = []
        if transship_count > 0 and legs:
            transship_ports = [
                leg.get("pod", {}).get("name", "") or leg.get("pod", {}).get("facility_code", "")
                for leg in legs[:-1]
                if isinstance(leg, dict)
            ]
            transship_ports = [p for p in transship_ports if p]

        # Compute transit from dates if not given
        if transit is None and etd_dt and eta_dt:
            transit = (eta_dt - etd_dt).days

        out.append({
            "carrier":              carrier,
            "etd_dt":               etd_dt,
            "eta_dt":               eta_dt,
            "etd_raw":              etd_raw,
            "transit_days":         int(transit) if transit is not None else None,
            "transshipment_n":      int(transship_count),
            "transshipment_ports":  transship_ports,
            "vessel":               vessel,
            "service":              service,
            "voyage":               voyage,
        })

    return out


def _parse_dt(s):
    if not s:
        return None
    try:
        s = str(s).strip()
        if len(s) == 10:
            return datetime.strptime(s, "%Y-%m-%d")
        s = s.replace("Z", "").split("+")[0].split(".")[0]
        return datetime.fromisoformat(s)
    except Exception:
        return None


# ---------------------------------------------------------------------------
# AGGREGATE BY CARRIER
# ---------------------------------------------------------------------------

def _aggregate_by_carrier(sailings):
    """
    Group sailings by carrier. Pick earliest departure in next 28 days.
    Returns {CARRIER_NAME: {transit_days, frequency, vessel, service,
                             etd_day, eta_day, cy_cutoff_day, transshipment}}
    """
    from collections import defaultdict
    now = datetime.now()
    window_end = now + timedelta(days=56)  # wider window for infrequent routes

    by_carrier = defaultdict(list)
    for s in sailings:
        carrier = s.get("carrier", "").strip()
        etd_dt = s.get("etd_dt")
        if carrier and etd_dt and now <= etd_dt <= window_end:
            by_carrier[carrier].append(s)

    result = {}
    for carrier, sails in by_carrier.items():
        sails.sort(key=lambda x: x["etd_dt"])
        sample = sails[0]
        etd_dt = sample["etd_dt"]
        eta_dt = sample.get("eta_dt")
        transit = sample.get("transit_days")
        frequency = len(sails)

        etd_day = etd_dt.strftime("%A") if etd_dt else ""
        eta_day = eta_dt.strftime("%A") if eta_dt else ""

        # CY cutoff: ETD - 2 days (GoComet does not return cutoff dates)
        cy_cutoff = ""
        if etd_dt:
            cy_cutoff = (etd_dt - timedelta(days=2)).strftime("%A") + " (est)"

        # Transshipment label
        n = sample.get("transshipment_n", 0)
        ports = sample.get("transshipment_ports", [])
        if n == 0:
            transship_str = "Direct"
        elif ports:
            transship_str = " / ".join(ports)
        else:
            transship_str = f"{n} transship"

        result[carrier] = {
            "transit_days":   transit if transit is not None else "",
            "frequency":      frequency,
            "transshipment":  transship_str,
            "vessel":         sample.get("vessel", ""),
            "service":        sample.get("service", ""),
            "voyage":         sample.get("voyage", ""),
            "cy_cutoff_day":  cy_cutoff,
            "etd_day":        etd_day,
            "eta_day":        eta_day,
        }

    return result


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def scrape_schedule_for_route(pol_locode, pod_locode, force=False):
    """
    Fetch GoComet schedule for a route via direct API calls (no browser).
    Returns {CARRIER_NAME: sched_dict} or {}.
    Cache TTL: 720h (30 days) — conserves GoComet's 3 free searches/month.
    """
    cache_key = f"sched_{pol_locode}_{pod_locode}"
    if not force:
        cached = _load_cache(cache_key, max_age_hours=720)
        if cached is not None:
            print(f"  [GoComet] {pol_locode}->{pod_locode} (from cache)")
            return cached

    pol_name = _PORT_NAMES.get(pol_locode, pol_locode)
    pod_name = _PORT_NAMES.get(pod_locode, pod_locode)
    print(f"  [GoComet] {pol_name} -> {pod_name}: looking up port UUIDs ...")

    pol_uuid = _lookup_port_uuid(pol_name, locode=pol_locode, force=force)
    pod_uuid = _lookup_port_uuid(pod_name, locode=pod_locode, force=force)

    if not pol_uuid or not pod_uuid:
        print(f"  [GoComet] port UUID lookup failed for {pol_locode}/{pod_locode}")
        _save_cache(cache_key, {})
        return {}

    print(f"  [GoComet] fetching schedule (pol={pol_uuid[:8]}... pod={pod_uuid[:8]}...)")
    raw = _fetch_gocomet_raw(pol_uuid, pod_uuid)

    usage = raw.get("usage_info", {})
    if usage:
        used = usage.get("used_count", "?")
        limit = usage.get("limit", "?")
        print(f"  [GoComet] usage: {used}/{limit} searches this month")

    sailings = _parse_gocomet_data(raw)
    print(f"  [GoComet] {len(sailings)} raw sailings")

    result = _aggregate_by_carrier(sailings)

    _save_cache(cache_key, result)
    if result:
        print(f"  [GoComet] {pol_locode}->{pod_locode}: carriers: {list(result.keys())}")
    else:
        print(f"  [GoComet] {pol_locode}->{pod_locode}: no data")

    return result


def normalize_carrier(raw_name):
    """Map GoComet/scraped carrier name to canonical config carrier name."""
    key = raw_name.upper().strip()
    return _CARRIER_ALIASES.get(key, _GC_CARRIER_MAP.get(raw_name, key))


def get_schedule_for_carrier(scraped_data, carrier_display_name):
    """
    Look up schedule data for a specific carrier in scrape result dict.
    Handles aliases. Returns {} if not found.
    """
    if not scraped_data:
        return {}
    # Direct lookup (exact)
    if carrier_display_name.upper() in scraped_data:
        return scraped_data[carrier_display_name.upper()]
    # Try aliases
    for raw, canonical in _CARRIER_ALIASES.items():
        if canonical == carrier_display_name.upper() and raw in scraped_data:
            return scraped_data[raw]
    # Partial match on carrier display name
    cdisplay = carrier_display_name.upper()
    for key in scraped_data:
        if key.upper() == cdisplay:
            return scraped_data[key]
    return {}
