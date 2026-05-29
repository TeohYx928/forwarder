"""
FreightPulse API client — market intelligence.

Endpoints used:
  GET /api/v1/port-congestion  -> col AD (Remarks): congestion level, avg wait, trend
  GET /api/v1/carriers         -> col AE (TTAP Comment): on-time %, reliability score
  GET /api/v1/disruptions      -> col AD (Remarks): Asia-Pacific alerts
  GET /api/v1/freight-rates    -> Row 1 banner: FBX, SCFI, WCI indices

Auth: X-API-Key header (FP_API_KEY env var).
No cache — called live every run.
"""

import requests

from fowarder.config import (
    FP_API_KEY, FP_BASE_URL,
    RELEVANT_DISRUPTION_REGIONS,
    CARRIER_TO_FP_CODE,
)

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
    """Column AD: port congestion + disruption alerts."""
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
    """Column AE: carrier performance."""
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
