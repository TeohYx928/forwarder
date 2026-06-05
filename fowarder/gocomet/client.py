"""
GoComet public API client — vessel schedules (no auth required).

Endpoints:
  GET https://library.gocomet.com/api/v1/ports?search_query[keyword]=<name>
      -> port UUID lookup (cache 90 days)
  GET https://tracking.gocomet.com/api/v1/public/vessel-schedules
      -> sailings per carrier (cache 30 days)

Free tier: 3 searches/month. Cache TTL 720h conserves quota.
JPTYO->THLCH returns 422 (no GoComet data) — handled as {}.

Fills cols P (transit), Q (frequency), R (transshipment), S (vessel),
T (CY cutoff est), U (ETD day), W (ETA day).
"""

import json
import os
import requests
from datetime import datetime, timedelta

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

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
_CACHE_DIR = os.path.join(_PROJECT_ROOT, "cache", "scrape")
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
# CACHE MANAGEMENT (used by main.py --cache-status / --clear-cache)
# ---------------------------------------------------------------------------

# TTL by filename prefix (hours) — must match the values passed to _load_cache
_TTL_BY_PREFIX = (
    ("sched_",     720),    # schedule per route (30 days) — costs 1 search/route
    ("port_uuid_", 2160),   # port name -> UUID (90 days)
)


def _ttl_for(filename):
    for prefix, ttl in _TTL_BY_PREFIX:
        if filename.startswith(prefix):
            return ttl
    return None


def cache_status():
    """Return list of dicts describing every cache file: name, kind, age_h, ttl_h, fresh."""
    import glob
    rows = []
    for path in sorted(glob.glob(os.path.join(_CACHE_DIR, "*.json"))):
        name = os.path.basename(path)
        ttl = _ttl_for(name)
        age_h = None
        fresh = None
        try:
            with open(path, encoding="utf-8") as f:
                saved = datetime.fromisoformat(json.load(f)["saved_at"])
            age_h = (datetime.now() - saved).total_seconds() / 3600
            if ttl is not None:
                fresh = age_h < ttl
        except Exception:
            pass  # unreadable/corrupt -> age_h stays None
        kind = "schedule" if name.startswith("sched_") else (
            "port_uuid" if name.startswith("port_uuid_") else "other")
        rows.append({"name": name, "kind": kind, "age_h": age_h, "ttl_h": ttl, "fresh": fresh})
    return rows


def clear_cache(which="schedules"):
    """Delete cache files. which: 'schedules' | 'ports' | 'all'. Returns count deleted."""
    import glob
    patterns = {
        "schedules": ["sched_*.json"],
        "ports":     ["port_uuid_*.json"],
        "all":       ["*.json"],
    }.get(which)
    if patterns is None:
        raise ValueError(f"clear_cache: unknown target {which!r}")
    deleted = 0
    for pat in patterns:
        for path in glob.glob(os.path.join(_CACHE_DIR, pat)):
            try:
                os.remove(path)
                deleted += 1
            except OSError as e:
                print(f"  [cache] could not delete {os.path.basename(path)}: {e}")
    return deleted


# ---------------------------------------------------------------------------
# PORT UUID LOOKUP
# ---------------------------------------------------------------------------

def _lookup_port_uuid(keyword, locode=None, force=False):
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
# SCHEDULE FETCH + PARSE
# ---------------------------------------------------------------------------

def _fetch_gocomet_raw(pol_uuid, pod_uuid):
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


def _parse_gocomet_data(raw):
    sailings_raw = raw.get("data", [])
    if not isinstance(sailings_raw, list):
        return []
    out = []
    for item in sailings_raw:
        if not isinstance(item, dict):
            continue
        carrier_gc = item.get("carrier_name", "")
        carrier = _GC_CARRIER_MAP.get(carrier_gc, carrier_gc.upper())
        etd_dt = _parse_dt(item.get("etd", ""))
        eta_dt = _parse_dt(item.get("eta", ""))
        transit = item.get("transit")
        transship_count = item.get("transshipment", 0)
        vessel = service = voyage = ""
        legs = item.get("leg", [])
        if legs and isinstance(legs, list):
            first_leg = legs[0]
            vessel  = first_leg.get("vessel_name", "") or ""
            service = first_leg.get("service_name", "") or ""
            voyage  = first_leg.get("voyage_number", "") or ""
        transship_ports = []
        if transship_count > 0 and legs:
            transship_ports = [
                leg.get("pod", {}).get("name", "") or leg.get("pod", {}).get("facility_code", "")
                for leg in legs[:-1] if isinstance(leg, dict)
            ]
            transship_ports = [p for p in transship_ports if p]
        if transit is None and etd_dt and eta_dt:
            transit = (eta_dt - etd_dt).days
        out.append({
            "carrier":             carrier,
            "etd_dt":              etd_dt,
            "eta_dt":              eta_dt,
            "etd_raw":             item.get("etd", ""),
            "transit_days":        int(transit) if transit is not None else None,
            "transshipment_n":     int(transship_count),
            "transshipment_ports": transship_ports,
            "vessel":              vessel,
            "service":             service,
            "voyage":              voyage,
        })
    return out


def _aggregate_by_carrier(sailings):
    from collections import defaultdict
    now = datetime.now()
    window_end = now + timedelta(days=56)
    by_carrier = defaultdict(list)
    for s in sailings:
        carrier = s.get("carrier", "").strip()
        etd_dt  = s.get("etd_dt")
        if carrier and etd_dt and now <= etd_dt <= window_end:
            by_carrier[carrier].append(s)
    result = {}
    for carrier, sails in by_carrier.items():
        sails.sort(key=lambda x: x["etd_dt"])
        sample  = sails[0]
        etd_dt  = sample["etd_dt"]
        eta_dt  = sample.get("eta_dt")
        transit = sample.get("transit_days")
        etd_day = etd_dt.strftime("%A") if etd_dt else ""
        eta_day = eta_dt.strftime("%A") if eta_dt else ""
        cy_cutoff = ""
        if etd_dt:
            cy_cutoff = (etd_dt - timedelta(days=2)).strftime("%A") + " (est)"
        n     = sample.get("transshipment_n", 0)
        ports = sample.get("transshipment_ports", [])
        if n == 0:
            transship_str = "Direct"
        elif ports:
            transship_str = " / ".join(ports)
        else:
            transship_str = f"{n} transship"
        result[carrier] = {
            "transit_days":  transit if transit is not None else "",
            "frequency":     len(sails),
            "transshipment": transship_str,
            "vessel":        sample.get("vessel", ""),
            "service":       sample.get("service", ""),
            "voyage":        sample.get("voyage", ""),
            "cy_cutoff_day": cy_cutoff,
            "etd_day":       etd_day,
            "eta_day":       eta_day,
        }
    return result


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def scrape_schedule_for_route(pol_locode, pod_locode, force=False):
    """
    Fetch GoComet schedule for a route. Returns {CARRIER_NAME: sched_dict} or {}.
    Cache TTL 720h (30 days) — conserves 3 free searches/month.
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
        print(f"  [GoComet] usage: {usage.get('used_count','?')}/{usage.get('limit','?')} searches this month")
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
    """Map GoComet carrier name to canonical config carrier name."""
    key = raw_name.upper().strip()
    return _CARRIER_ALIASES.get(key, _GC_CARRIER_MAP.get(raw_name, key))


def get_schedule_for_carrier(scraped_data, carrier_display_name):
    """Look up schedule data for a carrier in scrape result. Returns {} if not found."""
    if not scraped_data:
        return {}
    if carrier_display_name.upper() in scraped_data:
        return scraped_data[carrier_display_name.upper()]
    for raw, canonical in _CARRIER_ALIASES.items():
        if canonical == carrier_display_name.upper() and raw in scraped_data:
            return scraped_data[raw]
    cdisplay = carrier_display_name.upper()
    for key in scraped_data:
        if key.upper() == cdisplay:
            return scraped_data[key]
    return {}
