"""
API clients: FreightPulse + ShippingRates.org + D&D data loaders
"""

import os
import json
import requests
from datetime import datetime, timedelta
from collections import defaultdict

from freightify.config import (
    FP_API_KEY, FP_BASE_URL,
    SR_BASE_URL, CARRIER_TO_SR_SLUG,
    RELEVANT_DISRUPTION_REGIONS,
    CARRIER_TO_FP_CODE,
    FORWARDER_VESSEL_MAP,
)

# ---------------------------------------------------------------------------
# CACHE  (file-based, avoids burning the 25 req/month SR budget)
# ---------------------------------------------------------------------------
_CACHE_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "cache", "sr")
os.makedirs(_CACHE_DIR, exist_ok=True)


def _cache_path(key):
    return os.path.join(_CACHE_DIR, f"{key}.json")


def _load_cache(key, max_age_hours):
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
        print(f"  [!] cache write failed: {e}")


# ---------------------------------------------------------------------------
# FREIGHTPULSE CLIENT
# ---------------------------------------------------------------------------
_fp_session = requests.Session()
_fp_session.headers.update({"X-API-Key": FP_API_KEY})


def fp_fetch(endpoint, params=None):
    """GET FreightPulse endpoint. Returns inner data dict or {}."""
    url = f"{FP_BASE_URL}{endpoint}"
    try:
        resp = _fp_session.get(url, params=params, timeout=30)
        resp.raise_for_status()
        body = resp.json()
        if not body.get("success"):
            print(f"  [!] FP returned success=false for {endpoint}")
            return {}
        return body.get("data", {})
    except requests.HTTPError as e:
        print(f"  [x] FP HTTP {e.response.status_code} for {endpoint}")
        return {}
    except requests.RequestException as e:
        print(f"  [x] FP request failed for {endpoint}: {e}")
        return {}


def fetch_fp_all():
    """Fetch all FreightPulse data. Returns (congestion, carriers_perf, disruptions, indices)."""
    print("FreightPulse: fetching...")

    print("  -> /api/v1/port-congestion")
    raw = fp_fetch("/api/v1/port-congestion")
    ports_list = raw.get("data", {}).get("ports", [])
    congestion = {p["port_code"]: p for p in ports_list}

    print("  -> /api/v1/carriers")
    raw = fp_fetch("/api/v1/carriers")
    carriers_list = raw.get("data", {}).get("ocean", [])
    carriers_perf = {c["code"]: c for c in carriers_list}

    print("  -> /api/v1/disruptions")
    raw = fp_fetch("/api/v1/disruptions")
    disruptions = raw.get("data", {}).get("alerts", [])

    print("  -> /api/v1/freight-rates (ocean)")
    raw = fp_fetch("/api/v1/freight-rates", params={"mode": "ocean"})
    indices = raw.get("data", {}).get("ocean", {}).get("indices", {})

    print(
        f"  [ok] {len(congestion)} ports | {len(carriers_perf)} carriers | "
        f"{len(disruptions)} disruptions | indices: {bool(indices)}"
    )
    return congestion, carriers_perf, disruptions, indices


def build_fp_remarks(pol_code, pod_code, disruptions, congestion):
    """Column AD: port congestion + disruption alerts (FreightPulse)."""
    parts = []
    for code, label in ((pol_code, "POL"), (pod_code, "POD")):
        port = congestion.get(code)
        if port:
            parts.append(
                f"{label} {port['port']} ({code}): "
                f"{port['congestion_level']} congestion, "
                f"avg wait {port['avg_wait_time_hours']}h, "
                f"trend {port.get('trend', 'n/a')}"
            )
    for alert in disruptions:
        alert_regions = set(alert.get("affected_regions", []))
        if alert_regions & RELEVANT_DISRUPTION_REGIONS:
            severity = alert.get("severity", "").upper()
            title = alert.get("title", "")
            delay = alert.get("impact", {}).get("transit_delay_days", 0)
            suffix = f" (+{delay}d transit)" if delay else ""
            parts.append(f"[{severity}] {title}{suffix}")
    return " | ".join(parts)


def build_fp_ttap_comment(carrier_name, carriers_perf):
    """Column AE: carrier performance (FreightPulse)."""
    fp_code = CARRIER_TO_FP_CODE.get(carrier_name.upper())
    if not fp_code:
        return ""
    perf = carriers_perf.get(fp_code)
    if not perf:
        return ""
    return (
        f"[FreightPulse] {perf['name']}: "
        f"on-time {perf['on_time_performance']}%, "
        f"reliability {perf['reliability_score']}/100, "
        f"avg delay {perf['avg_transit_delay_hours']}h, "
        f"customer rating {perf['customer_rating']}/5"
    )


def build_fp_index_note(indices, generated_at):
    """Row 1 market index banner."""
    if not indices:
        return f"Freight Summary (multi-platform) -- generated {generated_at}"
    fbx = indices.get("fbx_global", "N/A")
    fbx_chg = indices.get("fbx_change_week", 0)
    scfi = indices.get("scfi", "N/A")
    wci = indices.get("wci", "N/A")
    sign = "+" if fbx_chg >= 0 else ""
    return (
        f"FreightPulse Market Indices ({generated_at})  |  "
        f"FBX Global: {fbx} (week: {sign}{fbx_chg}%)  |  "
        f"SCFI: {scfi}  |  WCI: {wci}"
    )


# ---------------------------------------------------------------------------
# SHIPPINGRATES.ORG CLIENT
# ---------------------------------------------------------------------------
_sr_session = requests.Session()
_sr_session.headers.update({
    "Content-Type": "application/json",
    "Accept": "application/json",
    "User-Agent": "FreightSummaryBot/1.0",
})


def sr_fetch_dd_compare(country_code, container_type="20GP", days=30, force=False):
    """
    POST /api/dd/compare
    Returns {carrier_slug: free_days} for all carriers in that country.
    Cache: 7 days (D&D tariffs change rarely).
    Cost: 1 API call.
    """
    cache_key = f"dd_compare_{country_code}_{container_type}"
    if not force:
        cached = _load_cache(cache_key, max_age_hours=168)
        if cached is not None:
            print(f"  [SR] dd/compare {country_code} (from cache)")
            return cached

    print(f"  [SR] dd/compare {country_code} ...")
    try:
        resp = _sr_session.post(
            f"{SR_BASE_URL}/api/dd/compare",
            json={"country": country_code, "container_type": container_type, "days": days},
            timeout=30,
        )
        resp.raise_for_status()
        raw = resp.json()
    except Exception as e:
        print(f"  [SR] dd/compare {country_code} FAILED: {e}")
        return {}

    # Response: {"result": {"comparisons": [{"line": "maersk", "free_days": 4, ...}]}}
    comparisons = []
    if isinstance(raw, dict):
        result_block = raw.get("result") or raw
        comparisons = (
            result_block.get("comparison")   # actual SR key
            or result_block.get("comparisons")
            or result_block.get("results")
            or result_block.get("data")
            or []
        )
    elif isinstance(raw, list):
        comparisons = raw

    out = {}
    for item in comparisons:
        if not isinstance(item, dict):
            continue
        slug = item.get("line") or item.get("carrier") or item.get("slug") or ""
        free_d = item.get("free_days") or item.get("freeDays") or item.get("free_time")
        if slug and free_d is not None:
            try:
                out[str(slug).lower()] = int(free_d)
            except (ValueError, TypeError):
                pass

    if not out:
        print(f"  [SR] dd/compare {country_code} -- unexpected shape: {str(raw)[:300]}")

    _save_cache(cache_key, out)
    return out


def sr_fetch_vessel_schedule(origin, destination, days_ahead=28, force=False):
    """
    GET /api/vessel-schedule-options
    Returns raw response dict. Cached 24h.
    Cost: 1 API call.
    """
    cache_key = f"vsched_{origin}_{destination}"
    if not force:
        cached = _load_cache(cache_key, max_age_hours=24)
        if cached is not None:
            print(f"  [SR] vessel-schedule {origin}->{destination} (from cache)")
            return cached

    print(f"  [SR] vessel-schedule {origin}->{destination} ...")
    try:
        resp = _sr_session.get(
            f"{SR_BASE_URL}/api/vessel-schedule-options",
            params={
                "origin": origin,
                "destination": destination,
                "days_ahead": days_ahead,
                "limit": 50,
            },
            timeout=30,
        )
        resp.raise_for_status()
        raw = resp.json()
    except Exception as e:
        print(f"  [SR] vessel-schedule {origin}->{destination} FAILED: {e}")
        return {}

    _save_cache(cache_key, raw)
    return raw


def _parse_datetime(s):
    """Parse ISO datetime string, return datetime or None."""
    if not s:
        return None
    try:
        s = str(s).replace("Z", "").split("+")[0].split(".")[0]
        return datetime.fromisoformat(s)
    except Exception:
        return None


def parse_sr_schedule_for_carrier(raw_schedule, carrier_display_name):
    """
    Extract schedule data for one carrier from vessel-schedule-options response.
    Returns dict with keys: transit_days, frequency, transshipment, vessel,
                            cy_cutoff_day, etd_day, eta_day
    Returns {} if no data.
    """
    if not raw_schedule or not isinstance(raw_schedule, dict):
        return {}

    sr_slug = CARRIER_TO_SR_SLUG.get(carrier_display_name.upper(), "")
    if not sr_slug:
        return {}  # carrier not in ShippingRates

    # ShippingRates response shape:
    # {"result": {"options": [...sailings...]}, ...}
    # Unwrap "result" first, then look for sailings list
    search_root = raw_schedule
    if "result" in raw_schedule and isinstance(raw_schedule["result"], dict):
        search_root = raw_schedule["result"]

    sailings = []
    for key in ("options", "sailings", "schedules", "voyages", "results", "data"):
        val = search_root.get(key)
        if isinstance(val, list) and val:
            sailings = val
            break
    if not sailings:
        if isinstance(search_root, list):
            sailings = search_root
        else:
            return {}  # no sailings found (route not covered by this platform)

    # Normalize slug for comparison
    norm = sr_slug.lower().replace("-", "")

    now = datetime.now()
    window_end = now + timedelta(days=28)

    carrier_sailings = []
    for s in sailings:
        if not isinstance(s, dict):
            continue
        c_raw = (
            s.get("carrier") or s.get("line") or
            s.get("shipping_line") or s.get("carrierCode") or ""
        )
        c_norm = str(c_raw).lower().replace("-", "").replace(" ", "")
        if c_norm != norm:
            continue

        dep_dt = _parse_datetime(
            s.get("departure") or s.get("departure_date") or
            s.get("etd") or s.get("departureDate") or s.get("planned_departure")
        )
        if dep_dt and now <= dep_dt <= window_end:
            carrier_sailings.append((dep_dt, s))

    if not carrier_sailings:
        return {}

    carrier_sailings.sort(key=lambda x: x[0])
    frequency = len(carrier_sailings)
    dep_dt, sample = carrier_sailings[0]

    # ETA
    arr_dt = _parse_datetime(
        sample.get("arrival") or sample.get("arrival_date") or
        sample.get("eta") or sample.get("arrivalDate") or sample.get("planned_arrival")
    )
    transit_days = (arr_dt - dep_dt).days if arr_dt else None
    eta_day = arr_dt.strftime("%A") if arr_dt else ""
    etd_day = dep_dt.strftime("%A")

    # CY cutoff
    cy_cutoff_day = _extract_cy_cutoff(sample)
    if not cy_cutoff_day:
        # Fallback: ETD - 2 days
        cy_dt = dep_dt - timedelta(days=2)
        cy_cutoff_day = cy_dt.strftime("%A") + " (est)"

    # Transshipment
    transship = (
        sample.get("transshipment") or
        sample.get("transshipment_port") or
        sample.get("transshipmentPort") or
        sample.get("via") or
        _extract_transshipment_from_legs(sample)
    )

    # Vessel
    vessel = (
        sample.get("vessel") or sample.get("vessel_name") or
        sample.get("vesselName") or sample.get("ship") or ""
    )

    return {
        "transit_days": transit_days if transit_days is not None else "",
        "frequency":    frequency,
        "transshipment": transship or "",
        "vessel":       vessel,
        "cy_cutoff_day": cy_cutoff_day,
        "etd_day":      etd_day,
        "eta_day":      eta_day,
    }


def _extract_cy_cutoff(s):
    """Try to find CY cutoff day string from a sailing dict."""
    cutoffs = (
        s.get("cutoffs") or s.get("cutoff_times") or
        s.get("cutOffTimes") or s.get("deadlines") or {}
    )
    cy_raw = ""
    if isinstance(cutoffs, dict):
        cy_raw = (
            cutoffs.get("cy") or cutoffs.get("CY") or
            cutoffs.get("cargo_cutoff") or cutoffs.get("cargoCutoff") or ""
        )
    elif isinstance(cutoffs, list):
        for ct in cutoffs:
            if not isinstance(ct, dict):
                continue
            t = (ct.get("type") or ct.get("cutOffType") or ct.get("kind") or "").upper()
            if t in ("CY", "CARGO", "CARGO_CUTOFF", "VCO"):
                cy_raw = (
                    ct.get("time") or ct.get("cutOffTime") or
                    ct.get("date") or ct.get("datetime") or ""
                )
                break

    if cy_raw:
        dt = _parse_datetime(cy_raw)
        if dt:
            return dt.strftime("%A")
    return ""


def _extract_transshipment_from_legs(s):
    """Extract transshipment port from legs array if present."""
    legs = s.get("legs") or s.get("route") or s.get("ports") or []
    if isinstance(legs, list) and len(legs) > 1:
        for leg in legs[:-1]:
            if isinstance(leg, dict):
                port = (
                    leg.get("arrival_port") or leg.get("arrivalPort") or
                    leg.get("port") or leg.get("port_code") or ""
                )
                if port:
                    return port
    return ""


# ---------------------------------------------------------------------------
# BATCH HELPERS
# ---------------------------------------------------------------------------

def fetch_all_dd(routes, locode_to_country):
    """
    Fetch D&D free days for all unique countries across all routes.
    Returns: {country_code: {carrier_slug: free_days}}
    """
    unique_countries = set()
    for route in routes:
        pol_c = locode_to_country.get(route["pol_code"])
        pod_c = locode_to_country.get(route["pod_code"])
        if pol_c:
            unique_countries.add(pol_c)
        if pod_c:
            unique_countries.add(pod_c)

    print(f"\nShippingRates.org: D&D for countries: {sorted(unique_countries)}")
    dd = {}
    for country in sorted(unique_countries):
        dd[country] = sr_fetch_dd_compare(country)
    return dd


def fetch_all_schedules(routes):
    """
    Fetch vessel schedule options for all routes.
    Returns: {"{pol_code}->{pod_code}": raw_response}
    """
    print("\nShippingRates.org: vessel schedules...")
    schedules = {}
    for route in routes:
        key = f"{route['pol_code']}->{route['pod_code']}"
        schedules[key] = sr_fetch_vessel_schedule(route["pol_code"], route["pod_code"])
    return schedules


# ---------------------------------------------------------------------------
# D&D DATA LOADERS
# ---------------------------------------------------------------------------

_DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
_DD_CONTRACTED_PATH = os.path.join(_DATA_DIR, "dd_contracted.json")
_DD_STANDARD_PATH   = os.path.join(_DATA_DIR, "dd_standard.json")
_dd_contracted_cache = None
_dd_standard_cache   = None


def load_contracted_dd():
    """
    Load dd_contracted.json (extracted from reference Excel).
    Returns: {"CNDLC->THLCH": {"MAERSK": {dem_pol, det_pol, ...}, ...}, ...}
    Cached in memory after first load.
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
    Load dd_standard.json (manually-maintained standard published tariffs).
    Skips entries that are all-None (TODO stubs) and metadata keys starting with '_'.
    Returns: {"CAVAN->THLCH": {"OCEAN NETWORK EXPRESS": {dem_pol, ...}, ...}, ...}
    Cached in memory after first load.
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
            if rkey.startswith("_"):
                continue  # skip metadata keys
            if not isinstance(carriers, dict):
                continue
            route_data = {}
            for carrier, entry in carriers.items():
                if carrier.startswith("_") or not isinstance(entry, dict):
                    continue
                # Only include if at least one D&D field has a real value
                if any(entry.get(f) is not None for f in _DD_FIELDS):
                    route_data[carrier] = {f: entry.get(f) for f in _DD_FIELDS}
            if route_data:
                result[rkey] = route_data
        _dd_standard_cache = result
        total = sum(len(v) for v in result.values())
        print(f"  [DD] standard: {len(result)} routes, {total} carrier records (from dd_standard.json)")
    except Exception as e:
        print(f"  [DD] standard load failed: {e}")
        _dd_standard_cache = {}
    return _dd_standard_cache


def get_dd_for_carrier(route_key, carrier_name, contracted, standard=None):
    """
    Get D&D free-time data for a carrier on a route.

    Priority (highest to lowest):
      1. contracted  -- negotiated terms from dd_contracted.json
      2. std_json    -- manually-maintained published tariffs from dd_standard.json
      3. std_scraped -- auto-scraped published tariffs (from dd_scraper.py)

    Returns dict:
      {dem_pol, det_pol, comb_pol, dem_pod, det_pod, comb_pod, source}
    or None if no data.

    Forwarders inherit from vessel carrier via FORWARDER_VESSEL_MAP.
    Merged carriers (NYK LINE -> ONE) resolved via dd_scraper alias table.
    """
    _EMPTY = {"dem_pol": None, "det_pol": None, "comb_pol": None,
              "dem_pod": None, "det_pod": None, "comb_pod": None}

    # Carrier alias for merged lines (NYK LINE -> OCEAN NETWORK EXPRESS, etc.)
    try:
        from freightify.dd_scraper import get_std_carrier_alias as _alias_fn
        _std_alias = _alias_fn(carrier_name)
    except ImportError:
        _std_alias = None

    def _lookup(data_dict, rkey, cname):
        route_data = data_dict.get(rkey, {})
        if cname in route_data:
            return route_data[cname]
        # Try forwarder -> vessel carrier resolution
        fwd_map = FORWARDER_VESSEL_MAP.get(rkey, {})
        vessel_carrier = fwd_map.get(cname)
        if vessel_carrier and vessel_carrier in route_data:
            return route_data[vessel_carrier]
        return None

    def _has_data(entry):
        return entry and any(entry.get(k) is not None for k in _EMPTY)

    # 1. Contracted (explicit negotiated agreements -- no alias)
    entry = _lookup(contracted or {}, route_key, carrier_name)
    if _has_data(entry):
        result = {k: entry.get(k) for k in _EMPTY}
        result["source"] = "contracted"
        return result

    # 2. Static standard JSON (dd_standard.json -- manually maintained, reliable)
    std_json = load_standard_dd()
    entry = _lookup(std_json, route_key, carrier_name)
    if not entry and _std_alias:
        entry = _lookup(std_json, route_key, _std_alias)
    if _has_data(entry):
        result = {k: entry.get(k) for k in _EMPTY}
        result["source"] = "std"
        return result

    # 3. Auto-scraped standard (dd_scraper.py results -- may be stale/missing)
    entry = _lookup(standard or {}, route_key, carrier_name)
    if not entry and _std_alias:
        entry = _lookup(standard or {}, route_key, _std_alias)
    if _has_data(entry):
        result = {k: entry.get(k) for k in _EMPTY}
        result["source"] = "std"
        return result

    return None


def fmt_dd_cell(value, source):
    """Format a D&D cell value. Contracted = plain int, std = int + (std) tag."""
    if value is None:
        return ""
    if source == "std":
        return f"{value} (std)"
    return str(value)
