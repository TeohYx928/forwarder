"""
ShippingRates.org API client — D&D free days and vessel schedules.

Endpoints:
  POST /api/dd/compare              -> D&D free days by country (India-centric)
  GET  /api/vessel-schedule-options -> vessel schedules (no data for current routes)

Free tier: 25 req/month. No auth.
Cache: 7 days (D&D), 24h (schedules).

Current coverage for configured routes (CN/CA/JP -> TH):
  D&D    : empty — India-only platform
  Schedule: empty — routes not covered
Would return data if India routes (INMAA, IDJKT) added to ROUTES.
"""

import os
import json
import requests
from datetime import datetime, timedelta

from fowarder.config import SR_BASE_URL, CARRIER_TO_SR_SLUG

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_CACHE_DIR = os.path.join(_PROJECT_ROOT, "cache", "sr")
os.makedirs(_CACHE_DIR, exist_ok=True)

_sr_session = requests.Session()
_sr_session.headers.update({
    "Content-Type": "application/json",
    "Accept": "application/json",
    "User-Agent": "FreightSummaryBot/1.0",
})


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


def sr_fetch_dd_compare(country_code, container_type="20GP", days=30, force=False):
    """
    POST /api/dd/compare
    Returns {carrier_slug: free_days}. Cache 7 days.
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
    comparisons = []
    if isinstance(raw, dict):
        result_block = raw.get("result") or raw
        comparisons = (
            result_block.get("comparison")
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
        slug   = item.get("line") or item.get("carrier") or item.get("slug") or ""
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
    """GET /api/vessel-schedule-options. Returns raw response dict. Cache 24h."""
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
            params={"origin": origin, "destination": destination,
                    "days_ahead": days_ahead, "limit": 50},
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
    if not s:
        return None
    try:
        s = str(s).replace("Z", "").split("+")[0].split(".")[0]
        return datetime.fromisoformat(s)
    except Exception:
        return None


def _extract_cy_cutoff(s):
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


def parse_sr_schedule_for_carrier(raw_schedule, carrier_display_name):
    """
    Extract schedule data for one carrier from vessel-schedule-options response.
    Returns {} if carrier not found or no data.
    """
    if not raw_schedule or not isinstance(raw_schedule, dict):
        return {}
    sr_slug = CARRIER_TO_SR_SLUG.get(carrier_display_name.upper(), "")
    if not sr_slug:
        return {}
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
            return {}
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
    dep_dt, sample = carrier_sailings[0]
    arr_dt = _parse_datetime(
        sample.get("arrival") or sample.get("arrival_date") or
        sample.get("eta") or sample.get("arrivalDate") or sample.get("planned_arrival")
    )
    transit_days  = (arr_dt - dep_dt).days if arr_dt else None
    cy_cutoff_day = _extract_cy_cutoff(sample)
    if not cy_cutoff_day:
        cy_cutoff_day = (dep_dt - timedelta(days=2)).strftime("%A") + " (est)"
    transship = (
        sample.get("transshipment") or sample.get("transshipment_port") or
        sample.get("transshipmentPort") or sample.get("via") or
        _extract_transshipment_from_legs(sample)
    )
    vessel = (
        sample.get("vessel") or sample.get("vessel_name") or
        sample.get("vesselName") or sample.get("ship") or ""
    )
    return {
        "transit_days":  transit_days if transit_days is not None else "",
        "frequency":     len(carrier_sailings),
        "transshipment": transship or "",
        "vessel":        vessel,
        "cy_cutoff_day": cy_cutoff_day,
        "etd_day":       dep_dt.strftime("%A"),
        "eta_day":       arr_dt.strftime("%A") if arr_dt else "",
    }


def fetch_all_dd(routes, locode_to_country):
    """Fetch D&D free days for all unique countries. Returns {country: {slug: days}}."""
    unique_countries = set()
    for route in routes:
        pol_c = locode_to_country.get(route["pol_code"])
        pod_c = locode_to_country.get(route["pod_code"])
        if pol_c:
            unique_countries.add(pol_c)
        if pod_c:
            unique_countries.add(pod_c)
    print(f"\nShippingRates.org: D&D for countries: {sorted(unique_countries)}")
    return {country: sr_fetch_dd_compare(country) for country in sorted(unique_countries)}


def fetch_all_schedules(routes):
    """Fetch vessel schedules for all routes. Returns {route_key: raw_response}."""
    print("\nShippingRates.org: vessel schedules...")
    return {
        f"{r['pol_code']}->{r['pod_code']}": sr_fetch_vessel_schedule(r["pol_code"], r["pod_code"])
        for r in routes
    }
