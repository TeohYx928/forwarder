"""
D&D data module — web scraper + JSON data loaders + priority resolver.

Web scraping (standard published tariffs from carrier websites):
  Target: cols X-AC (demurrage/detention free days) for CA/JP->TH routes.
  Method: requests first, Playwright fallback for JS-heavy pages.
  Cache: cache/scrape/dd_std_{pol}_{pod}.json  TTL 720h (30 days).
  Current status: 0 carriers scraped — all blocked (PNG images / JS SPAs).

JSON loaders (D&D priority chain, highest to lowest):
  1. data/dd_contracted.json  — negotiated CN->TH terms
  2. data/dd_standard.json    — manually-maintained CA/JP->TH published tariffs
  3. fetch_standard_dd()      — auto-scraped (fallback, currently returns nothing)
  4. blank

NYK LINE maps to ONE's tariff via _STD_CARRIER_ALIAS (merged April 2018).
Forwarders (DIMERCO, NNR, KWE) inherit D&D from vessel carrier via FORWARDER_VESSEL_MAP.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import re
import sys
from datetime import datetime, timedelta
from typing import Optional

import requests

from fowarder.config import FORWARDER_VESSEL_MAP

logger = logging.getLogger(__name__)
if not logger.handlers:
    logging.basicConfig(
        level=logging.INFO,
        format="  [dd_scraper] %(message)s",
        stream=sys.stdout,
    )

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_CACHE_DIR    = os.path.join(_PROJECT_ROOT, "cache", "scrape")
_DATA_DIR     = os.path.join(_PROJECT_ROOT, "data")
os.makedirs(_CACHE_DIR, exist_ok=True)

_CACHE_TTL_HOURS     = 720
_DD_CONTRACTED_PATH  = os.path.join(_DATA_DIR, "dd_contracted.json")
_DD_STANDARD_PATH    = os.path.join(_DATA_DIR, "dd_standard.json")
_dd_contracted_cache = None
_dd_standard_cache   = None

_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}

# Carrier URLs tried in order. context_hint: "pol_ca", "pol_jp", "pod_th", "general".
# All blocked as of 2025-05: MAERSK/ONE embed tariffs as PNG images;
# COSCO/EVERGREEN/YANG MING are JS SPAs; WAN HAI has DNS failure.
_CARRIER_URLS: dict[str, list[tuple[str, str]]] = {
    "MAERSK": [
        ("https://www.maersk.com/local-information/asia-pacific/thailand", "pod_th"),
        ("https://www.maersk.com/local-information/north-america/canada",  "pol_ca"),
        ("https://www.maersk.com/local-information/asia-pacific/japan",    "pol_jp"),
    ],
    "OCEAN NETWORK EXPRESS": [
        ("https://th.one-line.com/standard-page/detention-and-demurrage-charges", "pod_th"),
        ("https://th.one-line.com/customer-advisory/new-demurrage-and-detention-tariff", "pod_th"),
    ],
    "COSCO": [
        ("https://elines.coscoshipping.com/ebusiness/demurrageDetentionTariff", "general"),
    ],
    "EVERGREEN": [
        ("https://www.shipmentlink.com/th/", "pod_th"),
        ("https://www.evergreen-line.com/tariff/jsp/TariffAndRates.jsp", "general"),
    ],
    "YANG MING": [
        ("https://e-solution.yangming.com/LocalSite/Local_News_Info_Rwd_Country.aspx?func=LOCAL_IMP&localver=TH", "pod_th"),
        ("https://e-solution.yangming.com/LocalSite/Local_News_Info_Rwd_Country.aspx?func=LOCAL_EXP&localver=TH", "pod_th"),
        ("https://www.yangming.com/en/esolution/price_and_tariff/demurrage_and_detention", "general"),
    ],
    "WAN HAI LINES": [
        ("https://web.wanhai.com/index.jsp?web=whlhke&file_num=67418", "general"),
    ],
}

_POL_CARRIERS: dict[str, list[str]] = {
    "CA": ["OCEAN NETWORK EXPRESS", "EVERGREEN", "WAN HAI LINES", "COSCO", "MAERSK", "YANG MING"],
    "JP": ["OCEAN NETWORK EXPRESS", "EVERGREEN", "WAN HAI LINES", "COSCO", "MAERSK"],
}

# NYK LINE merged into ONE April 2018 — standard D&D now published under ONE's tariff
_STD_CARRIER_ALIAS: dict[str, str] = {
    "NYK LINE": "OCEAN NETWORK EXPRESS",
}

# ---------------------------------------------------------------------------
# CACHE
# ---------------------------------------------------------------------------

def _cache_path(key: str) -> str:
    return os.path.join(_CACHE_DIR, f"{key}.json")


def _load_cache(key: str, hours: float = _CACHE_TTL_HOURS):
    path = _cache_path(key)
    if not os.path.exists(path):
        return None
    try:
        with open(path, encoding="utf-8") as f:
            blob = json.load(f)
        if datetime.now() - datetime.fromisoformat(blob["saved_at"]) < timedelta(hours=hours):
            return blob["data"]
    except Exception:
        pass
    return None


def _save_cache(key: str, data) -> None:
    try:
        with open(_cache_path(key), "w", encoding="utf-8") as f:
            json.dump({"saved_at": datetime.now().isoformat(), "data": data}, f, indent=2)
    except Exception as e:
        logger.warning("cache write error for %s: %s", key, e)


# ---------------------------------------------------------------------------
# JSON DATA LOADERS
# ---------------------------------------------------------------------------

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
        print(f"  [DD] standard: {len(result)} routes, {total} carrier records (from dd_standard.json)")
    except Exception as e:
        print(f"  [DD] standard load failed: {e}")
        _dd_standard_cache = {}
    return _dd_standard_cache


def get_std_carrier_alias(carrier: str) -> str | None:
    """Return the alias carrier name for standard D&D lookup, or None."""
    return _STD_CARRIER_ALIAS.get(carrier)


def get_dd_for_carrier(route_key, carrier_name, contracted, standard=None):
    """
    Get D&D free-time data for a carrier on a route.

    Priority: contracted > dd_standard.json > auto-scraped > None.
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

    # 3. Auto-scraped
    entry = _lookup(standard or {}, route_key, carrier_name)
    if not entry and _std_alias:
        entry = _lookup(standard or {}, route_key, _std_alias)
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


# ---------------------------------------------------------------------------
# HTML FETCH
# ---------------------------------------------------------------------------

def _fetch_with_requests(url: str) -> Optional[str]:
    try:
        resp = requests.get(url, headers=_HEADERS, timeout=20)
        if resp.status_code == 200 and resp.text.strip():
            return resp.text
        logger.info("requests got status %s for %s", resp.status_code, url)
    except Exception as e:
        logger.info("requests failed for %s: %s", url, e)
    return None


async def _scrape_with_playwright(url: str) -> Optional[str]:
    try:
        from playwright.async_api import async_playwright  # type: ignore
        async with async_playwright() as pw:
            browser = await pw.chromium.launch(headless=True)
            page = await browser.new_page()
            await page.goto(url, timeout=20000)
            await page.wait_for_timeout(3000)
            content = await page.content()
            await browser.close()
            return content
    except Exception as e:
        logger.info("playwright failed for %s: %s", url, e)
        return None


def _fetch_html(url: str) -> Optional[str]:
    html = _fetch_with_requests(url)
    if html and len(html) > 500:
        return html
    logger.info("requests returned no useful content for %s -- trying playwright", url)
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                future = pool.submit(asyncio.run, _scrape_with_playwright(url))
                return future.result(timeout=30)
        else:
            return loop.run_until_complete(_scrape_with_playwright(url))
    except Exception as e:
        logger.info("playwright runner failed for %s: %s", url, e)
        return None


# ---------------------------------------------------------------------------
# D&D PARSING
# ---------------------------------------------------------------------------

_DD_KEYWORDS = re.compile(
    r"\b(demurrage|detention|free[\s\-]?time|free[\s\-]?days?|DEM\b|DET\b|combined[\s\-]?free)\b",
    re.IGNORECASE,
)
_DAYS_PATTERN = re.compile(
    r"(\d{1,3})\s*(?:calendar\s*)?days?\s*(?:free|of\s+free|free\s+time)?", re.IGNORECASE,
)
_BARE_DAYS  = re.compile(r"(\d{1,3})\s*days?", re.IGNORECASE)
_DEM_LABEL  = re.compile(r"\bdemurr?age\b",     re.IGNORECASE)
_DET_LABEL  = re.compile(r"\bdetention\b",       re.IGNORECASE)
_COMB_LABEL = re.compile(r"\bcombined\b",         re.IGNORECASE)
_FREE_LABEL = re.compile(r"\bfree[\s\-]?(?:time|days?)\b", re.IGNORECASE)
_TH_CONTEXT = re.compile(r"\b(thailand|thai|laem\s*chabang|bangkok|THLCH|TH\b)\b", re.IGNORECASE)
_CA_CONTEXT = re.compile(r"\b(canada|canadian|vancouver|CAVAN|CA\b)\b",            re.IGNORECASE)
_JP_CONTEXT = re.compile(r"\b(japan|japanese|tokyo|JPTYO|JP\b)\b",                 re.IGNORECASE)


def _strip_html_tags(text: str) -> str:
    text = re.sub(r"<[^>]+>", " ", text)
    text = text.replace("&amp;", "&").replace("&nbsp;", " ").replace("&#160;", " ")
    text = text.replace("&lt;", "<").replace("&gt;", ">")
    return re.sub(r"\s+", " ", text)


def _sliding_window_extract(text: str, window: int = 200) -> list[dict]:
    hits: list[dict] = []
    for m in _DD_KEYWORDS.finditer(text):
        start   = max(0, m.start() - window)
        end     = min(len(text), m.end() + window)
        snippet = text[start:end]
        category = "unknown"
        if _DEM_LABEL.search(snippet):
            category = "dem"
        if _DET_LABEL.search(snippet):
            if category == "dem":
                dem_d = min((abs(lm.start() - (m.start() - start)) for lm in _DEM_LABEL.finditer(snippet)), default=9999)
                det_d = min((abs(lm.start() - (m.start() - start)) for lm in _DET_LABEL.finditer(snippet)), default=9999)
                category = "dem" if dem_d <= det_d else "det"
            else:
                category = "det"
        if _COMB_LABEL.search(snippet):
            category = "comb"
        if category == "unknown" and _FREE_LABEL.search(snippet):
            category = "free"
        geo = "general"
        if _TH_CONTEXT.search(snippet):
            geo = "th"
        elif _CA_CONTEXT.search(snippet):
            geo = "ca"
        elif _JP_CONTEXT.search(snippet):
            geo = "jp"
        days = None
        dm = _DAYS_PATTERN.search(snippet)
        if dm:
            days = int(dm.group(1))
        else:
            bm = _BARE_DAYS.search(snippet)
            if bm:
                days = int(bm.group(1))
        if days is not None and 1 <= days <= 90:
            hits.append({"category": category, "days": days, "geo": geo})
    return hits


def _build_dd_record(hits: list[dict], pol_cc: str) -> dict:
    pol_geo = pol_cc.lower()

    def _best(cat: str, geo: str) -> Optional[int]:
        from collections import Counter
        vals = [h["days"] for h in hits if h["category"] == cat and h["geo"] == geo]
        if not vals:
            vals = [h["days"] for h in hits if h["category"] == cat and h["geo"] == "general"]
        if not vals:
            vals = [h["days"] for h in hits if h["category"] == "free" and h["geo"] == geo]
        return Counter(vals).most_common(1)[0][0] if vals else None

    return {
        "dem_pol":  _best("dem",  pol_geo),
        "det_pol":  _best("det",  pol_geo),
        "comb_pol": _best("comb", pol_geo),
        "dem_pod":  _best("dem",  "th"),
        "det_pod":  _best("det",  "th"),
        "comb_pod": _best("comb", "th"),
    }


def _has_useful_data(record: dict) -> bool:
    return any(v is not None for k, v in record.items() if k != "source")


# ---------------------------------------------------------------------------
# PER-CARRIER SCRAPER
# ---------------------------------------------------------------------------

def _get_relevant_urls(url_list, pol_cc, pod_cc):
    pod_tag = f"pod_{pod_cc.lower()}"
    pol_tag = f"pol_{pol_cc.lower()}"
    pod_urls     = [(u, h) for u, h in url_list if h == pod_tag]
    pol_urls     = [(u, h) for u, h in url_list if h == pol_tag]
    general_urls = [(u, h) for u, h in url_list if h == "general"]
    ordered, seen = [], set()
    for item in pod_urls + pol_urls + general_urls:
        if item[0] not in seen:
            ordered.append(item)
            seen.add(item[0])
    return ordered


def _scrape_carrier(carrier: str, pol_cc: str, pod_cc: str) -> Optional[dict]:
    url_list = _CARRIER_URLS.get(carrier, [])
    if not url_list:
        logger.info("no URL configured for carrier %s", carrier)
        return None
    relevant_urls = _get_relevant_urls(url_list, pol_cc, pod_cc) or url_list
    all_hits: list[dict] = []
    attempted = False
    for url, _hint in relevant_urls:
        logger.info("fetching %s -> %s", carrier, url)
        html = _fetch_html(url)
        if not html:
            continue
        attempted = True
        hits = _sliding_window_extract(_strip_html_tags(html), window=300)
        logger.info("  %s: %d D&D hits from %s", carrier, len(hits), url)
        all_hits.extend(hits)
    if not attempted:
        logger.warning("carrier %s: all URLs unreachable", carrier)
        return None
    if not all_hits:
        logger.info("carrier %s: pages reached but no D&D numbers found", carrier)
        return {"source": "std", "scraped": False}
    record = _build_dd_record(all_hits, pol_cc)
    record["source"] = "std"
    if not _has_useful_data(record):
        return {"source": "std", "scraped": False}
    logger.info("carrier %s: dem_pol=%s det_pol=%s dem_pod=%s det_pod=%s",
                carrier, record.get("dem_pol"), record.get("det_pol"),
                record.get("dem_pod"), record.get("det_pod"))
    return record


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def fetch_standard_dd(pol_cc: str, pod_cc: str, force: bool = False) -> dict:
    """
    Scrape standard D&D free-time days for all carriers on a given route.
    Returns {carrier_name: {dem_pol, ..., source:"std"}}. Never raises.
    """
    pol_cc = pol_cc.upper().strip()
    pod_cc = pod_cc.upper().strip()
    cache_key = f"dd_std_{pol_cc}_{pod_cc}"
    if not force:
        cached = _load_cache(cache_key, hours=_CACHE_TTL_HOURS)
        if cached is not None:
            logger.info("%s->%s D&D (from cache)", pol_cc, pod_cc)
            return cached
    carriers = _POL_CARRIERS.get(pol_cc)
    if not carriers:
        logger.warning("no carriers configured for POL country %s", pol_cc)
        return {}
    result: dict = {}
    for carrier in carriers:
        try:
            record = _scrape_carrier(carrier, pol_cc, pod_cc)
        except Exception as exc:
            logger.error("unexpected error scraping %s: %s", carrier, exc, exc_info=True)
            record = None
        if record is None:
            logger.warning("carrier %s: skipped (unreachable)", carrier)
            continue
        result[carrier] = record
    cacheable = {k: v for k, v in result.items() if v.get("scraped") is not False}
    if cacheable:
        _save_cache(cache_key, cacheable)
    return result


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Scrape D&D free-time days from carrier websites")
    parser.add_argument("pol_cc", nargs="?", default="CA")
    parser.add_argument("pod_cc", nargs="?", default="TH")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    data = fetch_standard_dd(args.pol_cc, args.pod_cc, force=args.force)
    if not data:
        print(f"No D&D data returned for {args.pol_cc}->{args.pod_cc}")
    else:
        fmt = "{:<30} {:>8} {:>8} {:>8} {:>8} {:>8} {:>8}  {}"
        print(fmt.format("CARRIER", "DEM_POL", "DET_POL", "COMB_POL", "DEM_POD", "DET_POD", "COMB_POD", "STATUS"))
        print("-" * 90)
        for carrier, rec in sorted(data.items()):
            if rec.get("scraped") is False:
                print(fmt.format(carrier, "-", "-", "-", "-", "-", "-", "no data"))
            else:
                print(fmt.format(carrier,
                    rec.get("dem_pol") or "-", rec.get("det_pol") or "-",
                    rec.get("comb_pol") or "-", rec.get("dem_pod") or "-",
                    rec.get("det_pod") or "-", rec.get("comb_pod") or "-", "ok"))
