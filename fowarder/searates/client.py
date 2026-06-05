"""
Searates API client -- schedule, FCL spot rates, D&D tariffs, freight index.

Integration status: STUB -- API key expected 2026-06-09.

APIs (all confirmed against OpenAPI specs in fowarder/searates/spec_url.xlsx):

  Schedule:      GET  https://schedules.searates.com/api/v2/schedules/by-points
                 Auth: X-API-KEY header
                 Spec: /spec/schedules-v2-openapi.json

  FCL Rates:     POST https://rates.searates.com/graphql  (GraphQL)
                 Auth: Bearer token via https://www.searates.com/auth/platform-token
                       Requires SEARATES_API_KEY + SEARATES_PLATFORM_ID
                 Note: NOT in OpenAPI specs -- separate Logistics Explorer product.
                       Uses internal pointId ('P_NNN' format) not LOCODE.
                       Populate _LOCODE_TO_POINT_ID after first key test.

  D&D:           POST https://www.searates.com/container/get-demurrage-data
                 Auth: X-API-KEY header
                 Spec: /spec/demurrage-and-storage-v1-openapi.json

  Freight Index: POST https://rates.searates.com/api/v1/freight-index/calculate
                 Auth: X-API-KEY header
                 Spec: /spec/freight-index-v1-openapi.json
                 Note: market rate index per route (not carrier-specific quotes).
                       Shipping type + location IDs need one-time dictionary lookup.
                       Populate _FI_FCL_TYPE_ID + _FI_UNIT_TYPE_ID after first key test.

  World Sea Ports: POST https://geocoding.searates.com/geo/world-sea-ports/find
                 Auth: ?api_key= query param
                 Spec: /spec/world-sea-ports-v1-openapi.json
                 Used for _lookup_point_id (FCL rates) -- TradeportId format 'T[9chars]'
                 may differ from GraphQL 'P_NNN' format; verify after first key test.

Cache TTLs (hours): schedule=168 (7d), rates=48, D&D=720 (30d),
                    freight_index=48, IDs=8760 (1y), token=23

Env vars:
  SEARATES_API_KEY     -- all X-API-KEY endpoints + token exchange
  SEARATES_PLATFORM_ID -- account ID for Bearer token exchange (FCL Rates GraphQL only)

Column targets (TBD after coverage test against config routes):
  Schedule      -> P Q R S T U W  (overlap GoComet -- winner after coverage check)
  FCL Rates     -> M N             (spot benchmark 20ft/40ft)
  D&D           -> X Y Z AA AB AC  (fills current STUB gap from dd_scraper)
  Freight Index -> supplementary market context (M/N or Remarks)
"""

import json
import os
import requests
from collections import defaultdict
from datetime import datetime, timedelta

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# ---------------------------------------------------------------------------
# CREDENTIALS
# ---------------------------------------------------------------------------
SEARATES_API_KEY     = os.getenv("SEARATES_API_KEY", "")
SEARATES_PLATFORM_ID = os.getenv("SEARATES_PLATFORM_ID", "")  # FCL Rates token exchange only

# ---------------------------------------------------------------------------
# ENDPOINTS
# ---------------------------------------------------------------------------
_SCHED_URL   = "https://schedules.searates.com/api/v2/schedules/by-points"
_RATES_URL   = "https://rates.searates.com/graphql"
_FI_BASE     = "https://rates.searates.com/api/v1/freight-index"
_TOKEN_URL   = "https://www.searates.com/auth/platform-token"
_DD_BASE     = "https://www.searates.com"
_WSP_BASE    = "https://geocoding.searates.com"

# ---------------------------------------------------------------------------
# CACHE
# ---------------------------------------------------------------------------
_CACHE_DIR = os.path.join(_PROJECT_ROOT, "cache", "scrape")
os.makedirs(_CACHE_DIR, exist_ok=True)

_TTL_SCHEDULE = 168   # 7 days  -- schedule sailings
_TTL_RATES    = 48    # 2 days  -- spot rates change frequently
_TTL_DD       = 720   # 30 days -- D&D tariffs change slowly
_TTL_FI       = 48    # 2 days  -- freight index updated daily
_TTL_TOKEN    = 23    # hours   -- Bearer token (~24h expiry, refresh early)
_TTL_IDS      = 8760  # 1 year  -- port/carrier/location IDs are stable

_TTL_BY_PREFIX = (
    ("sr_sched_",   _TTL_SCHEDULE),
    ("sr_rates_",   _TTL_RATES),
    ("sr_dd_",      _TTL_DD),
    ("sr_fi_",      _TTL_FI),
    ("sr_token_",   _TTL_TOKEN),
    ("sr_portid_",  _TTL_IDS),
    ("sr_lineid_",  _TTL_IDS),
    ("sr_locid_",   _TTL_IDS),
)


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
        print(f"  [searates] cache write error: {e}")


def _ttl_for(filename):
    for prefix, ttl in _TTL_BY_PREFIX:
        if filename.startswith(prefix):
            return ttl
    return None


def cache_status():
    """Return list of dicts: name, kind, age_h, ttl_h, fresh. For --cache-status."""
    import glob as _glob
    rows = []
    for path in sorted(_glob.glob(os.path.join(_CACHE_DIR, "sr_*.json"))):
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
            pass
        kind = (
            "schedule"  if name.startswith("sr_sched_")  else
            "rates"     if name.startswith("sr_rates_")  else
            "dd"        if name.startswith("sr_dd_")     else
            "fi"        if name.startswith("sr_fi_")     else
            "token"     if name.startswith("sr_token_")  else
            "port_id"   if name.startswith("sr_portid_") else
            "line_id"   if name.startswith("sr_lineid_") else
            "loc_id"    if name.startswith("sr_locid_")  else
            "other"
        )
        rows.append({"name": name, "kind": kind, "age_h": age_h, "ttl_h": ttl, "fresh": fresh})
    return rows


# ---------------------------------------------------------------------------
# CARRIER NORMALIZATION
# ---------------------------------------------------------------------------
_SR_CARRIER_MAP = {
    "Maersk":                 "MAERSK",
    "MAERSK":                 "MAERSK",
    "ONE":                    "OCEAN NETWORK EXPRESS",
    "Ocean Network Express":  "OCEAN NETWORK EXPRESS",
    "Evergreen":              "EVERGREEN",
    "Evergreen Marine":       "EVERGREEN",
    "Wan Hai":                "WAN HAI LINES",
    "Wan Hai Lines":          "WAN HAI LINES",
    "COSCO":                  "COSCO",
    "COSCO Shipping":         "COSCO",
    "Yang Ming":              "YANG MING",
    "MSC":                    "MSC",
    "CMA CGM":                "CMA CGM",
    "Hapag-Lloyd":            "HAPAG-LLOYD",
    "Hapag Lloyd":            "HAPAG-LLOYD",
    "SITC":                   "SITC CONTAINER LINES",
    "SITC Container Lines":   "SITC CONTAINER LINES",
    "OOCL":                   "OOCL",
    "Orient Overseas":        "OOCL",
    "NYK":                    "NYK LINE",
    "NYK Line":               "NYK LINE",
    "KMTC":                   "KMTC",
    "RCL":                    "RCL",
    "PIL":                    "PIL",
    "ZIM":                    "ZIM",
    "HMM":                    "HMM",
    "Hyundai":                "HMM",
}

# Carrier display name -> SCAC (for D&D shipping line matching)
_CARRIER_TO_SCAC = {
    "MAERSK":                 "MAEU",
    "OCEAN NETWORK EXPRESS":  "ONEY",
    "EVERGREEN":              "EGLV",
    "COSCO":                  "COSU",
    "YANG MING":              "YMLU",
    "MSC":                    "MSCU",
    "CMA CGM":                "CMDU",
    "HAPAG-LLOYD":            "HLCU",
    "WAN HAI LINES":          "WHLC",
    "OOCL":                   "OOCL",
    "ZIM":                    "ZIMU",
    "HMM":                    "HDMU",
    "SITC CONTAINER LINES":   "SITC",
    "NYK LINE":               "NYKS",
    "KMTC":                   "KMTC",
    "RCL":                    "RCLC",
    "PIL":                    "PABV",
}

_PORT_NAMES = {
    "CNDLC": "Dalian",
    "CNNSA": "Nansha",
    "CNSHA": "Shanghai",
    "CAVAN": "Vancouver",
    "JPTYO": "Tokyo",
    "THLCH": "Laem Chabang",
    # extra ports used by coverage map __main__
    "SGSIN": "Singapore",
    "HKHKG": "Hong Kong",
    "MYPKG": "Port Klang",
    "IDJKT": "Jakarta",
    "PHMNL": "Manila",
}

# D&D container type -> Searates containerId
# Confirmed from spec example (get-container-list response):
#   1 = "20' Standard", 2 = "40' Standard", 3 = "40' High Cube"
_DD_CONTAINER_IDS = {
    "20GP": 1,
    "40GP": 2,
    "40HC": 3,
}

# Logistics Explorer point IDs for known ports ("P_NNN" format, GraphQL only)
# TradeportId from World Sea Ports API uses different "T[9chars]" format --
# confirm whether they are interchangeable after first API test.
# Populate this map with confirmed IDs: e.g. "CNDLC": "P_304"
_LOCODE_TO_POINT_ID = {}

# Freight Index dictionary IDs (fill after GET /dictionary/shipping-types)
# and GET /dictionary/shipping-types?include_transport_units=true
_FI_FCL_TYPE_ID  = None   # TODO: shipping_type integer ID for FCL sea
_FI_UNIT_TYPE_ID = None   # TODO: transport_unit_type integer ID for standard FCL

# in-memory Bearer token cache (process-scoped, backed by file cache)
_token_cache = {}


def _normalize_carrier(name):
    return _SR_CARRIER_MAP.get(name, name.upper().strip()) if name else ""


def _api_key_header():
    return {"X-API-KEY": SEARATES_API_KEY}


# ---------------------------------------------------------------------------
# AUTH -- Bearer token for FCL Rates GraphQL only
# ---------------------------------------------------------------------------

def _get_bearer_token(force=False):
    """
    Exchange SEARATES_API_KEY + SEARATES_PLATFORM_ID for Bearer token.
    Used ONLY for the FCL Rates GraphQL endpoint (rates.searates.com/graphql).
    All other endpoints use X-API-KEY header directly.
    Cached 23h in memory and on disk.
    """
    if not SEARATES_API_KEY or not SEARATES_PLATFORM_ID:
        return None
    now = datetime.now()
    if not force:
        if _token_cache.get("token") and _token_cache.get("expires_at") and now < _token_cache["expires_at"]:
            return _token_cache["token"]
        cached = _load_cache("sr_token_searates", _TTL_TOKEN)
        if cached:
            exp = datetime.fromisoformat(cached["expires_at"])
            if now < exp:
                _token_cache.update({"token": cached["token"], "expires_at": exp})
                return cached["token"]
    try:
        resp = requests.post(
            _TOKEN_URL,
            params={"id": SEARATES_PLATFORM_ID, "api_key": SEARATES_API_KEY},
            timeout=15,
        )
        resp.raise_for_status()
        data = resp.json()
        token = data.get("token") or data.get("access_token") or data.get("bearer_token")
        if not token:
            print(f"  [searates] token exchange: unexpected response keys={list(data.keys())}")
            return None
        expires_at = now + timedelta(hours=23)
        _save_cache("sr_token_searates", {"token": token, "expires_at": expires_at.isoformat()})
        _token_cache.update({"token": token, "expires_at": expires_at})
        return token
    except Exception as e:
        print(f"  [searates] token exchange failed: {e}")
        return None


# ---------------------------------------------------------------------------
# PORT LOOKUPS
# ---------------------------------------------------------------------------

def _lookup_point_id(locode, force=False):
    """
    Resolve LOCODE to Logistics Explorer point ID for FCL rates GraphQL.
    Uses World Sea Ports API (geocoding.searates.com) returning TradeportId.
    NOTE: TradeportId format is 'T[9 alphanumeric]'. GraphQL uses 'P_NNN' format.
          Confirm compatibility after first key test; if formats differ,
          populate _LOCODE_TO_POINT_ID manually from GraphQL error responses.
    """
    if locode in _LOCODE_TO_POINT_ID:
        return _LOCODE_TO_POINT_ID[locode]
    cache_key = f"sr_portid_fx_{locode.lower()}"
    if not force:
        cached = _load_cache(cache_key, _TTL_IDS)
        if cached is not None:
            return cached
    if not SEARATES_API_KEY:
        return None
    name = _PORT_NAMES.get(locode, locode)
    try:
        resp = requests.post(
            f"{_WSP_BASE}/geo/world-sea-ports/find",
            json={"query": name},
            params={"api_key": SEARATES_API_KEY},
            timeout=15,
        )
        resp.raise_for_status()
        ports = resp.json()
        if not isinstance(ports, list) or not ports:
            print(f"  [searates] WSP: no result for {locode} ({name!r})")
            return None
        for p in ports:
            if (p.get("locode") or "").upper() == locode.upper():
                port_id = p.get("id")
                _save_cache(cache_key, port_id)
                return port_id
        port_id = ports[0].get("id")
        _save_cache(cache_key, port_id)
        return port_id
    except Exception as e:
        print(f"  [searates] WSP lookup failed for {locode}: {e}")
    return None


def _lookup_dd_port_id(locode, force=False):
    """
    Resolve LOCODE to D&D portId (integer) via POST /container/get-port-list.
    Uses portCode parameter (direct LOCODE match, no name search needed).
    Response: {code, data: [{id, name}]}
    Cache TTL 1 year.
    """
    cache_key = f"sr_portid_dd_{locode.lower()}"
    if not force:
        cached = _load_cache(cache_key, _TTL_IDS)
        if cached is not None:
            return cached
    if not SEARATES_API_KEY:
        return None
    try:
        resp = requests.post(
            f"{_DD_BASE}/container/get-port-list",
            json={"portCode": locode},
            headers={**_api_key_header(), "Content-Type": "application/json"},
            timeout=15,
        )
        resp.raise_for_status()
        ports = resp.json().get("data", [])
        if not isinstance(ports, list) or not ports:
            print(f"  [searates] D&D port not found for locode={locode}")
            return None
        port_id = ports[0].get("id")
        _save_cache(cache_key, port_id)
        return port_id
    except Exception as e:
        print(f"  [searates] D&D port ID lookup failed for {locode}: {e}")
    return None


def _lookup_shipping_line_id(carrier_name, port_id, force=False):
    """
    Resolve carrier -> D&D shippingLineId (integer) via POST /container/get-shipping-lines-list.
    Matches by SCAC first (exact), then by name (partial).
    Response: {code, data: [{id, name, scac}]}
    Cache TTL 1 year.
    """
    carrier_key = carrier_name.upper().replace(" ", "_")
    cache_key = f"sr_lineid_{carrier_key}_{port_id}"
    if not force:
        cached = _load_cache(cache_key, _TTL_IDS)
        if cached is not None:
            return cached
    if not SEARATES_API_KEY:
        return None
    try:
        resp = requests.post(
            f"{_DD_BASE}/container/get-shipping-lines-list",
            json={"portId": port_id},
            headers={**_api_key_header(), "Content-Type": "application/json"},
            timeout=15,
        )
        resp.raise_for_status()
        lines = resp.json().get("data", [])
        if not isinstance(lines, list):
            return None
        carrier_upper = carrier_name.upper()
        scac = _CARRIER_TO_SCAC.get(carrier_upper, "")
        # 1. SCAC exact match
        if scac:
            for line in lines:
                if (line.get("scac") or "").upper() == scac:
                    line_id = line.get("id")
                    _save_cache(cache_key, line_id)
                    return line_id
        # 2. Name partial match
        for line in lines:
            line_name = (line.get("name") or "").upper()
            if carrier_upper in line_name or line_name in carrier_upper:
                line_id = line.get("id")
                _save_cache(cache_key, line_id)
                return line_id
        print(f"  [searates] D&D: no match for {carrier_name!r} (scac={scac!r}) at portId={port_id}")
    except Exception as e:
        print(f"  [searates] shipping line lookup failed ({carrier_name!r}, port={port_id}): {e}")
    return None


def _lookup_fi_location_id(locode, force=False):
    """
    Resolve LOCODE to Freight Index location ID (integer).
    Uses GET /dictionary/locations with location_type=PORT.
    Cache TTL 1 year.
    """
    cache_key = f"sr_locid_{locode.lower()}"
    if not force:
        cached = _load_cache(cache_key, _TTL_IDS)
        if cached is not None:
            return cached
    if not SEARATES_API_KEY:
        return None
    try:
        resp = requests.get(
            f"{_FI_BASE}/dictionary/locations",
            params={"search": locode, "location_type": "PORT"},
            headers=_api_key_header(),
            timeout=15,
        )
        resp.raise_for_status()
        locations = resp.json().get("data", [])
        if not isinstance(locations, list) or not locations:
            print(f"  [searates] FI: location not found for {locode}")
            return None
        loc_id = locations[0].get("id")
        _save_cache(cache_key, loc_id)
        return loc_id
    except Exception as e:
        print(f"  [searates] FI location lookup failed for {locode}: {e}")
    return None


# ---------------------------------------------------------------------------
# SCHEDULE
# ---------------------------------------------------------------------------

def _parse_dt(s):
    if not s:
        return None
    try:
        s = str(s).strip().replace("Z", "").split("+")[0].split(".")[0]
        return datetime.fromisoformat(s)
    except Exception:
        return None


def _parse_schedules(items):
    """
    Parse schedules list (from data.schedules) into {CARRIER_UPPER: sched_dict}.
    Picks earliest future departure per carrier within the requested window.
    Output keys match GoComet: transit_days, frequency, transshipment,
    vessel, service, etd_day, eta_day, cy_cutoff_day.
    """
    if not isinstance(items, list):
        return {}
    now = datetime.now()
    by_carrier = defaultdict(list)
    for item in items:
        carrier = _normalize_carrier(item.get("carrier_name", ""))
        if not carrier:
            continue
        etd_dt = _parse_dt((item.get("origin") or {}).get("estimated_date"))
        eta_dt = _parse_dt((item.get("destination") or {}).get("estimated_date"))
        if not etd_dt or etd_dt < now:
            continue
        transit = item.get("transit_time")
        direct  = item.get("direct", False)
        legs    = item.get("legs") or []
        vessel  = (legs[0].get("vessel_name")  or "").strip() if legs else ""
        service = (legs[0].get("service_name") or "").strip() if legs else ""
        transship_ports = []
        if not direct and len(legs) > 1:
            transship_ports = [
                (leg.get("departure") or {}).get("port_locode", "")
                for leg in legs[1:]
                if isinstance(leg, dict)
            ]
            transship_ports = [p for p in transship_ports if p]
        by_carrier[carrier].append({
            "etd_dt":          etd_dt,
            "eta_dt":          eta_dt,
            "transit_days":    int(transit) if transit is not None else None,
            "direct":          direct,
            "transship_ports": transship_ports,
            "vessel":          vessel,
            "service":         service,
            "carrier_scac":    item.get("carrier_scac", ""),
        })
    result = {}
    for carrier, sailings in by_carrier.items():
        sailings.sort(key=lambda x: x["etd_dt"])
        sample = sailings[0]
        etd_dt = sample["etd_dt"]
        eta_dt = sample["eta_dt"]
        if sample["direct"]:
            transship_str = "Direct"
        elif sample["transship_ports"]:
            transship_str = " / ".join(sample["transship_ports"])
        else:
            transship_str = "Transship"
        result[carrier] = {
            "carrier_scac":  sample["carrier_scac"],
            "transit_days":  sample["transit_days"] if sample["transit_days"] is not None else "",
            "frequency":     len(sailings),
            "transshipment": transship_str,
            "vessel":        sample["vessel"],
            "service":       sample["service"],
            "etd_day":       etd_dt.strftime("%A"),
            "eta_day":       eta_dt.strftime("%A") if eta_dt else "",
            "cy_cutoff_day": (etd_dt - timedelta(days=2)).strftime("%A") + " (est)",
        }
    return result


def get_schedule(pol_locode, pod_locode, weeks=4, force=False):
    """
    Fetch Searates schedule for a route.
    Returns {CARRIER_NAME_UPPER: sched_dict} or {}.
    Cache TTL 168h (7 days).
    Response shape: {success, data: {schedules: [...]}, metadata: {...}}
    """
    if not SEARATES_API_KEY:
        print("  [searates] SEARATES_API_KEY not set -- schedule skipped")
        return {}
    cache_key = f"sr_sched_{pol_locode}_{pod_locode}"
    if not force:
        cached = _load_cache(cache_key, _TTL_SCHEDULE)
        if cached is not None:
            print(f"  [searates] {pol_locode}->{pod_locode} schedule (from cache)")
            return cached
    from_date = datetime.now().strftime("%Y-%m-%d")
    print(f"  [searates] {pol_locode}->{pod_locode}: fetching schedule ...")
    try:
        resp = requests.get(
            _SCHED_URL,
            params={
                "origin":      pol_locode,
                "destination": pod_locode,
                "cargo_type":  "GC",
                "from_date":   from_date,
                "weeks":       weeks,
                "sort":        "DEP",
            },
            headers=_api_key_header(),
            timeout=30,
        )
        resp.raise_for_status()
        raw = resp.json()
    except Exception as e:
        print(f"  [searates] schedule fetch failed {pol_locode}->{pod_locode}: {e}")
        return {}
    items = raw.get("data", {}).get("schedules", [])
    result = _parse_schedules(items)
    _save_cache(cache_key, result)
    if result:
        print(f"  [searates] {pol_locode}->{pod_locode}: {len(result)} carriers: {list(result.keys())}")
    else:
        carrier_stats = (raw.get("metadata") or {}).get("response_stats", [])
        missing = [s["carrier_name"] for s in carrier_stats if s.get("found_schedules") == 0]
        print(f"  [searates] {pol_locode}->{pod_locode}: no schedule data (no-data carriers: {missing})")
    return result


def get_schedule_for_carrier(scraped_data, carrier_display_name):
    """
    Look up schedule entry for a carrier in get_schedule() result.
    Returns {} if not found. Same lookup pattern as gocomet.get_schedule_for_carrier.
    """
    if not scraped_data:
        return {}
    upper = carrier_display_name.upper().strip()
    if upper in scraped_data:
        return scraped_data[upper]
    canonical = _normalize_carrier(carrier_display_name)
    if canonical in scraped_data:
        return scraped_data[canonical]
    for key in scraped_data:
        if key.upper() == upper:
            return scraped_data[key]
    return {}


# ---------------------------------------------------------------------------
# FCL SPOT RATES  (GraphQL -- not in OpenAPI specs, separate Logistics Explorer product)
# ---------------------------------------------------------------------------

# TODO: verify field names against live schema once key available.
#       Field names (ContainerType, transitTime.rate) are based on public docs
#       and may differ from actual schema. Adjust on first GraphQL error.
_FCL_GQL = """
query GetFCLRates(
  $pointIdFrom: String!
  $pointIdTo: String!
  $date: Date!
  $container: ContainerType!
) {
  rates(
    shippingType: FCL
    pointIdFrom: $pointIdFrom
    pointIdTo: $pointIdTo
    date: $date
    container: $container
  ) {
    provider
    totalPrice
    totalCurrency
    transitTime { rate }
    validityFrom
    validityTo
    spot
    indicative
  }
}
"""


def get_rates_fcl(pol_locode, pod_locode, container="ST40", force=False):
    """
    Fetch FCL spot rates via Logistics Explorer GraphQL API.
    container: 'ST20' (20ft) or 'ST40' (40ft).
    Returns list of rate dicts or [] on failure / missing point IDs.
    Cache TTL 48h.

    Each dict: provider, totalPrice, totalCurrency, transit_days,
               validityFrom, validityTo, spot, indicative.
    """
    cache_key = f"sr_rates_{pol_locode}_{pod_locode}_{container}"
    if not force:
        cached = _load_cache(cache_key, _TTL_RATES)
        if cached is not None:
            print(f"  [searates] {pol_locode}->{pod_locode} {container} rates (from cache)")
            return cached
    token = _get_bearer_token()
    if not token:
        print("  [searates] FCL rates: no Bearer token (check SEARATES_API_KEY + SEARATES_PLATFORM_ID)")
        return []
    pol_pt = _lookup_point_id(pol_locode)
    pod_pt = _lookup_point_id(pod_locode)
    if not pol_pt or not pod_pt:
        print(f"  [searates] FCL rates: point ID missing for {pol_locode} or {pod_locode} -- skipped")
        return []
    today = datetime.now().strftime("%Y-%m-%d")
    print(f"  [searates] {pol_locode}->{pod_locode} {container}: fetching rates ...")
    try:
        resp = requests.post(
            _RATES_URL,
            json={
                "query": _FCL_GQL,
                "variables": {
                    "pointIdFrom": pol_pt,
                    "pointIdTo":   pod_pt,
                    "date":        today,
                    "container":   container,
                },
            },
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type":  "application/json",
            },
            timeout=30,
        )
        resp.raise_for_status()
        body = resp.json()
    except Exception as e:
        print(f"  [searates] FCL rates fetch failed ({pol_locode}->{pod_locode}): {e}")
        return []
    gql_errors = body.get("errors")
    if gql_errors:
        print(f"  [searates] GraphQL errors: {gql_errors}")
        return []
    raw_rates = (body.get("data") or {}).get("rates") or []
    result = []
    for r in raw_rates:
        result.append({
            "provider":      _normalize_carrier(r.get("provider", "")) if r.get("provider") else "",
            "totalPrice":    r.get("totalPrice"),
            "totalCurrency": r.get("totalCurrency", "USD"),
            "transit_days":  (r.get("transitTime") or {}).get("rate"),
            "validityFrom":  r.get("validityFrom", ""),
            "validityTo":    r.get("validityTo", ""),
            "spot":          r.get("spot", False),
            "indicative":    r.get("indicative", False),
        })
    _save_cache(cache_key, result)
    print(f"  [searates] {pol_locode}->{pod_locode} {container}: {len(result)} rates")
    return result


# ---------------------------------------------------------------------------
# D&D TARIFFS
# ---------------------------------------------------------------------------

def summarize_dd(tiers):
    """
    Compact string from a D&D tier list (demurrage or detention).
    Example: '5 free, USD 50/day (days 6-10), USD 80/day (day 11+)'
    Returns '' for empty/None input.
    """
    if not tiers:
        return ""
    free_days = 0
    paid = []
    for t in tiers:
        rate  = t.get("rate", 0) or 0
        since = t.get("sinceDay", 0)
        until = t.get("untilDay")   # None = open-ended
        curr  = t.get("currency", "USD")
        if rate == 0:
            free_days = until if until is not None else since
        else:
            if until is not None:
                paid.append(f"{curr} {rate}/day (days {since}-{until})")
            else:
                paid.append(f"{curr} {rate}/day (day {since}+)")
    parts = []
    if free_days:
        parts.append(f"{free_days} free")
    parts.extend(paid)
    return ", ".join(parts)


def get_dd_tariffs(port_locode, carrier, direction="import", container_type="20GP", force=False):
    """
    Fetch D&D tariff tiers for a port + carrier.
    direction:      'import' (POD) or 'export' (POL)
    container_type: '20GP', '40GP', '40HC'

    Returns {'demurrage': [...], 'detention': [...], 'storage': [...]} or {}
    Each tier: {sinceDay, untilDay, rate, currency}
    Use summarize_dd(result['demurrage']) for a display string.
    Cache TTL 720h (30 days).

    Response shape: {code, data: {storage, demurrage, detention}}
    """
    carrier_key = carrier.upper().replace(" ", "_")
    cache_key = f"sr_dd_{port_locode}_{carrier_key}_{direction}_{container_type}"
    if not force:
        cached = _load_cache(cache_key, _TTL_DD)
        if cached is not None:
            return cached
    if not SEARATES_API_KEY:
        print(f"  [searates] D&D: SEARATES_API_KEY not set -- skipped")
        return {}
    port_id = _lookup_dd_port_id(port_locode)
    if port_id is None:
        print(f"  [searates] D&D: portId lookup failed for {port_locode}")
        return {}
    line_id = _lookup_shipping_line_id(carrier, port_id)
    if line_id is None:
        print(f"  [searates] D&D: shippingLineId not found for {carrier!r} at {port_locode}")
        return {}
    container_id = _DD_CONTAINER_IDS.get(container_type)
    if container_id is None:
        print(f"  [searates] D&D: unknown container_type {container_type!r} -- verify _DD_CONTAINER_IDS")
        return {}
    print(f"  [searates] D&D {port_locode} {carrier!r} {direction} {container_type} ...")
    try:
        resp = requests.post(
            f"{_DD_BASE}/container/get-demurrage-data",
            json={
                "portId":         port_id,
                "type":           direction,
                "containerId":    container_id,
                "shippingLineId": line_id,
            },
            headers={**_api_key_header(), "Content-Type": "application/json"},
            timeout=30,
        )
        resp.raise_for_status()
        outer = resp.json()
    except Exception as e:
        print(f"  [searates] D&D fetch failed ({port_locode} {carrier!r}): {e}")
        return {}
    data = outer.get("data", {}) or {}
    result = {
        "demurrage": data.get("demurrage") or [],
        "detention": data.get("detention") or [],
        "storage":   data.get("storage")   or [],
    }
    _save_cache(cache_key, result)
    return result


# ---------------------------------------------------------------------------
# FREIGHT INDEX
# ---------------------------------------------------------------------------

def get_freight_index(pol_locode, pod_locode, days_back=30, force=False):
    """
    Fetch route-level freight market index from Freight Index API.
    Returns dict with statistics (last, average, min, max in USD) or {}
    Cache TTL 48h.

    Requires _FI_FCL_TYPE_ID and _FI_UNIT_TYPE_ID to be populated.
    Run GET /dictionary/shipping-types?include_transport_units=true after
    key arrives, find FCL sea entry, set both module-level constants.

    Response: {id, title, statistics: {first, last, average, median, min, max, change}}
    """
    if _FI_FCL_TYPE_ID is None:
        print(
            "  [searates] FI: _FI_FCL_TYPE_ID not set -- "
            "run GET /dictionary/shipping-types after key arrives"
        )
        return {}
    cache_key = f"sr_fi_{pol_locode}_{pod_locode}"
    if not force:
        cached = _load_cache(cache_key, _TTL_FI)
        if cached is not None:
            return cached
    if not SEARATES_API_KEY:
        print("  [searates] FI: SEARATES_API_KEY not set")
        return {}
    pol_id = _lookup_fi_location_id(pol_locode)
    pod_id = _lookup_fi_location_id(pod_locode)
    if not pol_id or not pod_id:
        print(f"  [searates] FI: location ID missing for {pol_locode} or {pod_locode}")
        return {}
    today = datetime.now()
    date_to   = today.strftime("%Y-%m-%d")
    date_from = (today - timedelta(days=days_back)).strftime("%Y-%m-%d")
    print(f"  [searates] FI {pol_locode}->{pod_locode}: fetching index ...")
    try:
        payload = {
            "shipping_type":           _FI_FCL_TYPE_ID,
            "origin_location_type":    "PORT",
            "origin_location_id":      pol_id,
            "destination_location_type": "PORT",
            "destination_location_id": pod_id,
            "date_from":               date_from,
            "date_to":                 date_to,
            "group_by":                "MONTH",
        }
        if _FI_UNIT_TYPE_ID is not None:
            payload["transport_unit_type"] = _FI_UNIT_TYPE_ID
        resp = requests.post(
            f"{_FI_BASE}/calculate",
            json=payload,
            headers={**_api_key_header(), "Content-Type": "application/json"},
            timeout=30,
        )
        resp.raise_for_status()
        body = resp.json()
    except Exception as e:
        print(f"  [searates] FI fetch failed ({pol_locode}->{pod_locode}): {e}")
        return {}
    # Response shape: {success, data: {id, title, statistics, chart_data, ...}}
    inner = body.get("data", body)
    result = {
        "title":      inner.get("title", ""),
        "date_from":  date_from,
        "date_to":    date_to,
        "statistics": inner.get("statistics", {}),
        "chart_data": inner.get("chart_data", []),
    }
    _save_cache(cache_key, result)
    stats = result["statistics"]
    print(
        f"  [searates] FI {pol_locode}->{pod_locode}: "
        f"last={stats.get('last')} avg={stats.get('average')} USD"
    )
    return result


# ---------------------------------------------------------------------------
# __main__ -- coverage map (default) or API health probe (--probe)
#
# Usage:
#   python -m fowarder.searates.client            # coverage map, all routes
#   python -m fowarder.searates.client --probe    # raw API probe, one route (needs key)
#   python -m fowarder.searates.client --demo     # demo Freight Summary from spec examples
#   python -m fowarder.searates.client --api      # API knowledge workbook from spec_url.xlsx
# ---------------------------------------------------------------------------

# Extra routes tested by coverage map only (not in main config ROUTES).
# Chosen to stress-test intra-Asia, different PODs, and long-haul:
#   SGSIN->THLCH  SG -> Thailand     (intra-Asia baseline)
#   HKHKG->THLCH  HK -> Thailand     (Pearl River delta alt POL)
#   MYPKG->THLCH  MY -> Thailand     (short-haul regional)
#   CNDLC->IDJKT  CN -> Indonesia    (different POD country)
#   PHMNL->THLCH  PH -> Thailand     (SE Asia cross-route)
_EXTRA_ROUTES = [
    ("SGSIN", "THLCH"),
    ("HKHKG", "THLCH"),
    ("MYPKG", "THLCH"),
    ("CNDLC", "IDJKT"),
    ("PHMNL", "THLCH"),
]


def _hr(char="-", width=88):
    print(char * width)


def _section(title):
    print()
    _hr("=")
    print(f"  {title}")
    _hr("=")


def _run_probe():
    """
    Single-route raw API dump.
    Run this Monday after key arrives: confirms auth, response shapes, and field names.
    Also dumps dictionary endpoints needed to populate TODO constants.
    """
    import json as _json

    POL, POD, CARRIER = "CNDLC", "THLCH", "MAERSK"

    _section(f"PROBE -- {POL}->{POD} | carrier={CARRIER} | force=True")
    print("Raw JSON responses -- use to verify field names and fix TODO constants.")

    # 1. Schedule
    _section("1. Schedule API")
    sched = get_schedule(POL, POD, weeks=4, force=True)
    if sched:
        print(f"Carriers returned ({len(sched)}): {list(sched.keys())}")
        sample = next(iter(sched))
        print(f"Sample entry [{sample!r}]:")
        print(_json.dumps(sched[sample], indent=2, default=str))
    else:
        print("[!] No schedule data -- check SEARATES_API_KEY")

    # 2. FCL rates ST20 + ST40
    for container in ("ST20", "ST40"):
        _section(f"2. FCL Rates -- {container}")
        rates = get_rates_fcl(POL, POD, container=container, force=True)
        if rates:
            print(f"Providers ({len(rates)}): {[r['provider'] for r in rates]}")
            print("First 3 entries:")
            print(_json.dumps(rates[:3], indent=2, default=str))
        else:
            print("[!] No rates -- check SEARATES_PLATFORM_ID and _LOCODE_TO_POINT_ID")

    # 3. D&D tariffs -- POD (import) + POL (export)
    for port, direction, label in (
        (POD, "import",  "POD import"),
        (POL, "export",  "POL export"),
    ):
        _section(f"3. D&D Tariffs -- {port} {direction} 20GP  ({label})")
        dd = get_dd_tariffs(port, CARRIER, direction=direction,
                            container_type="20GP", force=True)
        if dd:
            print(_json.dumps(dd, indent=2, default=str))
            print(f"  Demurrage : {summarize_dd(dd.get('demurrage', []))}")
            print(f"  Detention : {summarize_dd(dd.get('detention', []))}")
        else:
            print("[!] No D&D data -- portId or shippingLineId lookup failed")

    # 4. Freight index
    _section("4. Freight Index -- CNDLC->THLCH")
    fi = get_freight_index(POL, POD, force=True)
    if fi:
        print(_json.dumps(fi, indent=2, default=str))
    else:
        print("[!] No index data -- populate _FI_FCL_TYPE_ID first (see step 6 below)")

    # 5. Container list -- verify _DD_CONTAINER_IDS
    _section("5. Dictionary: Container List  (verify _DD_CONTAINER_IDS)")
    try:
        r = requests.get(
            f"{_DD_BASE}/container/get-container-list",
            headers=_api_key_header(),
            timeout=15,
        )
        r.raise_for_status()
        data = r.json().get("data", r.json())
        print(_json.dumps(data, indent=2))
    except Exception as e:
        print(f"[!] {e}")

    # 6. Shipping types -- populate _FI_FCL_TYPE_ID + _FI_UNIT_TYPE_ID
    _section("6. Dictionary: Shipping Types  (populate _FI_FCL_TYPE_ID / _FI_UNIT_TYPE_ID)")
    try:
        r = requests.get(
            f"{_FI_BASE}/dictionary/shipping-types",
            params={"include_transport_units": "true"},
            headers=_api_key_header(),
            timeout=15,
        )
        r.raise_for_status()
        data = r.json().get("data", r.json())
        print(_json.dumps(data, indent=2))
    except Exception as e:
        print(f"[!] {e}")

    print()
    _hr()
    print("Probe complete. Next steps:")
    print("  1. _DD_CONTAINER_IDS  -- update from container list above")
    print("  2. _FI_FCL_TYPE_ID    -- set from shipping types (FCL sea entry)")
    print("  3. _FI_UNIT_TYPE_ID   -- set transport_unit_type for standard FCL")
    print("  4. _LOCODE_TO_POINT_ID -- if FCL rates failed, compare")
    print("     TradeportId from WSP with P_NNN format expected by GraphQL")
    _hr()


def _run_coverage(_schedule_fn=None, _rates_fn=None, _dd_fn=None):
    """
    Coverage map: schedule + rates + D&D + freight index across all routes.
    Injectable functions allow --demo mode to substitute fixture data.
    Default: uses live client functions (cache-first).
    """
    if _schedule_fn is None:
        _schedule_fn = get_schedule
    if _rates_fn is None:
        _rates_fn = get_rates_fcl
    if _dd_fn is None:
        _dd_fn = get_dd_tariffs

    from fowarder.config import ROUTES

    config_routes = [
        (r["pol_code"], r["pod_code"], r.get("carriers", []))
        for r in ROUTES
    ]
    extra_routes = [(pol, pod, []) for pol, pod in _EXTRA_ROUTES]
    all_routes = config_routes + extra_routes

    if not SEARATES_API_KEY and _schedule_fn is get_schedule:
        print()
        print("[!] SEARATES_API_KEY not set -- showing cached data only.")
        print("    Set key in .env and re-run to fetch live data.")

    # -----------------------------------------------------------------------
    # SCHEDULE COVERAGE
    # -----------------------------------------------------------------------
    _section("SCHEDULE COVERAGE  (cache-first, 7d TTL)")

    fmt = "{:<20} | {:<6} | {:<42} | {}"
    print(fmt.format("Route", "SR #", "SR carriers", "Config carriers missing"))
    _hr()

    for pol, pod, config_carriers in all_routes:
        key = f"{pol}->{pod}"
        sched = _schedule_fn(pol, pod)
        sr_list = list(sched.keys())
        config_set = {c.upper() for c in config_carriers}
        missing = sorted(config_set - set(sr_list)) if config_set else []
        sr_str = ", ".join(sr_list)
        if len(sr_str) > 42:
            sr_str = sr_str[:39] + "..."
        gap_str = ", ".join(missing) if missing else "-"
        print(fmt.format(key, len(sr_list), sr_str, gap_str))

    # -----------------------------------------------------------------------
    # FCL RATES COVERAGE  (ST40)
    # -----------------------------------------------------------------------
    rates_is_live = (_rates_fn is get_rates_fcl)
    _section("FCL RATES COVERAGE  (ST40, cache-first, 48h TTL)")

    if rates_is_live and not _LOCODE_TO_POINT_ID:
        print("  [skip] _LOCODE_TO_POINT_ID empty.")
        print("         Run --probe after key arrives, then populate the map in client.py.")
    else:
        fmt2 = "{:<20} | {:<6} | {:<42} | {}"
        print(fmt2.format("Route", "# rates", "Providers", "Price range (USD)"))
        _hr()
        for pol, pod, _ in all_routes:
            key = f"{pol}->{pod}"
            rates = _rates_fn(pol, pod, container="ST40")
            if rates:
                providers = [r["provider"] for r in rates if r.get("provider")]
                prices = [r["totalPrice"] for r in rates
                          if r.get("totalPrice") is not None]
                price_str = (f"{min(prices):.0f}-{max(prices):.0f}"
                             if prices else "N/A")
                prov_str = ", ".join(providers)
                if len(prov_str) > 42:
                    prov_str = prov_str[:39] + "..."
                print(fmt2.format(key, len(rates), prov_str, price_str))
            else:
                print(fmt2.format(key, 0, "(none)", "-"))

    # -----------------------------------------------------------------------
    # D&D COVERAGE  (THLCH import, sample carriers)
    # -----------------------------------------------------------------------
    _section("D&D COVERAGE SAMPLE  (THLCH import 20GP, cache-first, 30d TTL)")

    sample_carriers = [
        "MAERSK", "OCEAN NETWORK EXPRESS", "EVERGREEN",
        "COSCO", "OOCL", "SITC CONTAINER LINES",
        "YANG MING", "WAN HAI LINES", "NYK LINE",
    ]
    fmt3 = "{:<30} | {:<36} | {}"
    print(fmt3.format("Carrier", "Demurrage", "Detention"))
    _hr()
    for carrier in sample_carriers:
        dd = _dd_fn("THLCH", carrier, direction="import", container_type="20GP")
        if dd:
            dem = summarize_dd(dd.get("demurrage", []))
            det = summarize_dd(dd.get("detention", []))
        else:
            dem = det = "(no data)"
        dem_str = dem[:34] if len(dem) > 34 else dem
        print(fmt3.format(carrier, dem_str, det))

    # -----------------------------------------------------------------------
    # FREIGHT INDEX
    # -----------------------------------------------------------------------
    _section("FREIGHT INDEX  (30d, cache-first, 48h TTL)")

    if _FI_FCL_TYPE_ID is None:
        print("  [skip] _FI_FCL_TYPE_ID not set.")
        print("         Run --probe, find FCL entry in shipping types, set in client.py.")
    else:
        fmt4 = "{:<20} | {:<12} | {:<12} | {:<12} | {}"
        print(fmt4.format("Route", "Last (USD)", "Avg (USD)", "Min (USD)", "Change %"))
        _hr()
        for pol, pod, _ in all_routes:
            key = f"{pol}->{pod}"
            fi = get_freight_index(pol, pod)
            if fi:
                s = fi.get("statistics", {})
                print(fmt4.format(
                    key,
                    str(s.get("last",    "N/A")),
                    str(s.get("average", "N/A")),
                    str(s.get("min",     "N/A")),
                    str(s.get("change",  "N/A")),
                ))
            else:
                print(fmt4.format(key, "(no data)", "", "", ""))

    print()
    _hr()
    print("Coverage map complete.")
    _hr()


def _run_demo():
    """
    Demo mode (--demo): map Searates OpenAPI spec EXAMPLE values into the
    reference Freight Summary column format (cols A-AG) for the 5 config routes.
    Writes Searates_Demo_Summary_*.xlsx to fowarder/searates/output/.
    No API key required (specs are public). See demo_summary.py.
    """
    from fowarder.searates import demo_summary
    demo_summary.run()


def _run_api_knowledge():
    """
    API knowledge mode (--api): read fowarder/searates/spec_url.xlsx, fetch
    every OpenAPI spec live from docs.searates.com, extract each endpoint's
    request + response body, and write a knowledge workbook to
    fowarder/searates/output/. No API key required. See spec_knowledge.py.
    """
    from fowarder.searates import spec_knowledge
    spec_knowledge.run()


if __name__ == "__main__":
    import sys
    if "--probe" in sys.argv:
        _run_probe()
    elif "--demo" in sys.argv:
        _run_demo()
    elif "--api" in sys.argv:
        _run_api_knowledge()
    else:
        _run_coverage()
