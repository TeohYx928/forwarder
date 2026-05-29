"""
dd_scraper.py — Scrape standard D&D (demurrage / detention) free-time days
from carrier websites for CA->TH (Vancouver) and JP->TH (Tokyo) routes.

Public API
----------
    fetch_standard_dd(pol_cc, pod_cc, force=False)
        Returns {carrier_name: {dem_pol, det_pol, comb_pol,
                                dem_pod, det_pod, comb_pod, source:"std"}}
        carrier_name: canonical names (MAERSK, OCEAN NETWORK EXPRESS, ...)
        Missing values -> None
        Never raises.

Cache
-----
    cache/scrape/dd_std_{pol_cc}_{pod_cc}.json  TTL 720 h (30 days)
    Failures (scraped=False entries) are NOT persisted to cache so they
    are retried on the next run.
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

logger = logging.getLogger(__name__)
if not logger.handlers:
    logging.basicConfig(
        level=logging.INFO,
        format="  [dd_scraper] %(message)s",
        stream=sys.stdout,
    )

# ---------------------------------------------------------------------------
# CONSTANTS
# ---------------------------------------------------------------------------

_CACHE_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "cache", "scrape")
os.makedirs(_CACHE_DIR, exist_ok=True)

_CACHE_TTL_HOURS = 720  # 30 days

_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}

# Carrier URL targets  — list of URLs per carrier, tried in order.
# Key: canonical carrier name.  Value: list of (url, context_hint) tuples.
# context_hint: "pol_ca", "pol_jp", "pod_th", or "general"
#
# URL research (2025-05): verified working URL paths for each carrier.
# Maersk: /local-information/asia-pacific/<country> (not flat /local-information/<country>)
# ONE: th.one-line.com Thailand-specific page (not global one-line.com)
# COSCO: elines.coscoshipping.com SPA (needs Playwright for JS rendering)
# Evergreen: shipmentlink.com/th — Evergreen's Thailand local info portal
# Yang Ming: e-solution subdomain with localver=TH query param
# Wan Hai: web.wanhai.com global portal (th.wanhai.com has login redirects)
# NYK LINE: merged into ONE (Ocean Network Express) in April 2018.
#           Standard D&D is now under ONE's tariff. No separate NYK scrape needed.
_CARRIER_URLS: dict[str, list[tuple[str, str]]] = {
    "MAERSK": [
        ("https://www.maersk.com/local-information/asia-pacific/thailand", "pod_th"),
        ("https://www.maersk.com/local-information/north-america/canada",  "pol_ca"),
        ("https://www.maersk.com/local-information/asia-pacific/japan",    "pol_jp"),
    ],
    "OCEAN NETWORK EXPRESS": [
        # Thailand-specific D&D page (th subdomain, not global one-line.com)
        ("https://th.one-line.com/standard-page/detention-and-demurrage-charges", "pod_th"),
        # Customer advisory page (may have current tariff details)
        ("https://th.one-line.com/customer-advisory/new-demurrage-and-detention-tariff", "pod_th"),
    ],
    "COSCO": [
        # Global D&D tariff SPA — requires JS; Playwright will handle this
        ("https://elines.coscoshipping.com/ebusiness/demurrageDetentionTariff", "general"),
    ],
    "EVERGREEN": [
        # ShipmentLink is Evergreen's Thailand customer portal
        ("https://www.shipmentlink.com/th/", "pod_th"),
        # Global tariff page as fallback
        ("https://www.evergreen-line.com/tariff/jsp/TariffAndRates.jsp", "general"),
    ],
    "YANG MING": [
        # Yang Ming Thailand import local info (query-param driven page)
        ("https://e-solution.yangming.com/LocalSite/Local_News_Info_Rwd_Country.aspx?func=LOCAL_IMP&localver=TH", "pod_th"),
        ("https://e-solution.yangming.com/LocalSite/Local_News_Info_Rwd_Country.aspx?func=LOCAL_EXP&localver=TH", "pod_th"),
        # D&D tariff search tool (form-based, Playwright needed for result)
        ("https://www.yangming.com/en/esolution/price_and_tariff/demurrage_and_detention", "general"),
    ],
    "WAN HAI LINES": [
        # Global portal — th.wanhai.com has login redirect loop
        ("https://web.wanhai.com/index.jsp?web=whlhke&file_num=67418", "general"),
    ],
    # NYK LINE: intentionally absent — merged into ONE (2018).
    # get_dd_for_carrier() alias maps NYK LINE -> OCEAN NETWORK EXPRESS std data.
}

# Which carriers to scrape D&D data for, by POL country.
# NYK LINE is excluded from JP: its tariff is now published under ONE.
_POL_CARRIERS: dict[str, list[str]] = {
    "CA": ["OCEAN NETWORK EXPRESS", "EVERGREEN", "WAN HAI LINES", "COSCO", "MAERSK", "YANG MING"],
    "JP": ["OCEAN NETWORK EXPRESS", "EVERGREEN", "WAN HAI LINES", "COSCO", "MAERSK"],
}

# Carrier name aliases for standard D&D lookup.
# When a route carrier isn't in the scraped data, these aliases are tried.
# Key: carrier name in config ROUTES.  Value: scraped data key to use instead.
_STD_CARRIER_ALIAS: dict[str, str] = {
    "NYK LINE": "OCEAN NETWORK EXPRESS",  # merged into ONE April 2018
}

# ---------------------------------------------------------------------------
# CACHE HELPERS  (same pattern as scrapers.py)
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
        saved = datetime.fromisoformat(blob["saved_at"])
        if datetime.now() - saved < timedelta(hours=hours):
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
# HTML FETCH — requests first, playwright fallback
# ---------------------------------------------------------------------------

def _fetch_with_requests(url: str) -> Optional[str]:
    """Return HTML text or None on any error / empty response."""
    try:
        resp = requests.get(url, headers=_HEADERS, timeout=20)
        if resp.status_code == 200 and resp.text.strip():
            return resp.text
        logger.info("requests got status %s for %s", resp.status_code, url)
    except Exception as e:
        logger.info("requests failed for %s: %s", url, e)
    return None


async def _scrape_with_playwright(url: str) -> Optional[str]:
    """Playwright headless fallback — returns HTML or None."""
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
    """Try requests; fall back to playwright if no useful content returned."""
    html = _fetch_with_requests(url)
    if html and len(html) > 500:
        return html
    logger.info("requests returned no useful content for %s — trying playwright", url)
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            # Already inside an event loop (e.g. Jupyter) — run in thread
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

# Patterns that signal a D&D table / section in the HTML
_DD_KEYWORDS = re.compile(
    r"\b(demurrage|detention|free[\s\-]?time|free[\s\-]?days?|DEM\b|DET\b|combined[\s\-]?free)\b",
    re.IGNORECASE,
)

# Extract a day count near a keyword:
# e.g.  "14 free days",  "7 calendar days free",  "5 days of free time"
_DAYS_PATTERN = re.compile(
    r"(\d{1,3})\s*(?:calendar\s*)?days?\s*(?:free|of\s+free|free\s+time)?",
    re.IGNORECASE,
)

# Also catches bare "14 days" when preceded by DEM/DET keyword
_BARE_DAYS = re.compile(r"(\d{1,3})\s*days?", re.IGNORECASE)

# Headings / labels for DEM, DET, combined
_DEM_LABEL   = re.compile(r"\bdemurr?age\b",          re.IGNORECASE)
_DET_LABEL   = re.compile(r"\bdetention\b",            re.IGNORECASE)
_COMB_LABEL  = re.compile(r"\bcombined\b",             re.IGNORECASE)
_FREE_LABEL  = re.compile(r"\bfree[\s\-]?(?:time|days?)\b", re.IGNORECASE)

# Country / port context patterns
_TH_CONTEXT  = re.compile(r"\b(thailand|thai|laem\s*chabang|bangkok|THLCH|TH\b)\b", re.IGNORECASE)
_CA_CONTEXT  = re.compile(r"\b(canada|canadian|vancouver|CAVAN|CA\b)\b",            re.IGNORECASE)
_JP_CONTEXT  = re.compile(r"\b(japan|japanese|tokyo|JPTYO|JP\b)\b",                 re.IGNORECASE)


def _strip_html_tags(text: str) -> str:
    """Remove HTML tags, decode common entities."""
    text = re.sub(r"<[^>]+>", " ", text)
    text = text.replace("&amp;", "&").replace("&nbsp;", " ").replace("&#160;", " ")
    text = text.replace("&lt;", "<").replace("&gt;", ">")
    text = re.sub(r"\s+", " ", text)
    return text


def _sliding_window_extract(text: str, window: int = 200) -> list[dict]:
    """
    Find every occurrence of a D&D keyword in *text* (plain text, tags removed).
    For each hit, take a +-window-char context and try to pull:
      - category: dem | det | comb | free | unknown
      - days: int
      - context: th | ca | jp | general
    Returns list of {category, days, context}.
    """
    hits: list[dict] = []
    for m in _DD_KEYWORDS.finditer(text):
        start = max(0, m.start() - window)
        end   = min(len(text), m.end() + window)
        snippet = text[start:end]

        # Determine category from nearest label
        category = "unknown"
        if _DEM_LABEL.search(snippet):
            category = "dem"
        if _DET_LABEL.search(snippet):
            # If both dem & det present pick by proximity to the trigger word
            if category == "dem":
                dem_d = min(
                    (abs(lm.start() - (m.start() - start)) for lm in _DEM_LABEL.finditer(snippet)),
                    default=9999,
                )
                det_d = min(
                    (abs(lm.start() - (m.start() - start)) for lm in _DET_LABEL.finditer(snippet)),
                    default=9999,
                )
                category = "dem" if dem_d <= det_d else "det"
            else:
                category = "det"
        if _COMB_LABEL.search(snippet):
            category = "comb"
        if category == "unknown" and _FREE_LABEL.search(snippet):
            category = "free"

        # Determine geographic context
        geo = "general"
        if _TH_CONTEXT.search(snippet):
            geo = "th"
        elif _CA_CONTEXT.search(snippet):
            geo = "ca"
        elif _JP_CONTEXT.search(snippet):
            geo = "jp"

        # Extract day count — prefer _DAYS_PATTERN, fall back to _BARE_DAYS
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
    """
    Consolidate raw hits into a single D&D record:
      {dem_pol, det_pol, comb_pol, dem_pod, det_pod, comb_pod}
    pol_cc: "CA" or "JP"   (determines which geo tag maps to POL)
    """
    pol_geo = pol_cc.lower()  # "ca" or "jp"
    pod_geo = "th"

    def _best(cat: str, geo: str) -> Optional[int]:
        """Pick the most common day count for (cat, geo) combination."""
        from collections import Counter
        vals = [h["days"] for h in hits if h["category"] == cat and h["geo"] == geo]
        if not vals:
            # Fall back: accept "general" geo hits for this category
            vals = [h["days"] for h in hits if h["category"] == cat and h["geo"] == "general"]
        if not vals:
            # Final fall back: "free" category with the right geo
            vals = [h["days"] for h in hits if h["category"] == "free" and h["geo"] == geo]
        if not vals:
            return None
        return Counter(vals).most_common(1)[0][0]

    return {
        "dem_pol":  _best("dem",  pol_geo),
        "det_pol":  _best("det",  pol_geo),
        "comb_pol": _best("comb", pol_geo),
        "dem_pod":  _best("dem",  pod_geo),
        "det_pod":  _best("det",  pod_geo),
        "comb_pod": _best("comb", pod_geo),
    }


def _has_useful_data(record: dict) -> bool:
    """Return True if at least one day value was extracted."""
    return any(v is not None for k, v in record.items() if k != "source")


# ---------------------------------------------------------------------------
# PER-CARRIER SCRAPER
# ---------------------------------------------------------------------------

def _scrape_carrier(carrier: str, pol_cc: str, pod_cc: str) -> Optional[dict]:
    """
    Scrape D&D data for a single carrier.

    Returns:
        dict  with dem_pol/det_pol/... keys + source="std"   on success
        {"source": "std", "scraped": False}                if page reachable but no numbers
        None                                               if page unreachable / error
    """
    url_list = _CARRIER_URLS.get(carrier, [])
    if not url_list:
        logger.info("no URL configured for carrier %s", carrier)
        return None

    # Filter URLs relevant to this pol/pod combination
    relevant_urls = _get_relevant_urls(url_list, pol_cc, pod_cc)
    if not relevant_urls:
        relevant_urls = url_list  # fall back to all URLs

    all_hits: list[dict] = []
    attempted = False

    for url, _hint in relevant_urls:
        logger.info("fetching %s -> %s", carrier, url)
        html = _fetch_html(url)
        if not html:
            continue
        attempted = True
        plain = _strip_html_tags(html)
        hits = _sliding_window_extract(plain, window=300)
        logger.info(
            "  %s: %d D&D hits from %s",
            carrier, len(hits), url,
        )
        all_hits.extend(hits)

    if not attempted:
        # All URLs failed to return content
        logger.warning("carrier %s: all URLs unreachable", carrier)
        return None

    if not all_hits:
        logger.info("carrier %s: pages reached but no D&D numbers found", carrier)
        return {"source": "std", "scraped": False}

    record = _build_dd_record(all_hits, pol_cc)
    record["source"] = "std"

    if not _has_useful_data(record):
        logger.info("carrier %s: hit list non-empty but no parseable values", carrier)
        return {"source": "std", "scraped": False}

    logger.info(
        "carrier %s: dem_pol=%s det_pol=%s dem_pod=%s det_pod=%s",
        carrier,
        record.get("dem_pol"),
        record.get("det_pol"),
        record.get("dem_pod"),
        record.get("det_pod"),
    )
    return record


def _get_relevant_urls(
    url_list: list[tuple[str, str]],
    pol_cc: str,
    pod_cc: str,
) -> list[tuple[str, str]]:
    """
    Filter the carrier's URL list to those relevant for the given route.
    Priority: pod page first, then pol page, then general.
    """
    pod_tag = f"pod_{pod_cc.lower()}"
    pol_tag = f"pol_{pol_cc.lower()}"

    pod_urls     = [(u, h) for u, h in url_list if h == pod_tag]
    pol_urls     = [(u, h) for u, h in url_list if h == pol_tag]
    general_urls = [(u, h) for u, h in url_list if h == "general"]

    ordered: list[tuple[str, str]] = []
    seen: set[str] = set()
    for item in pod_urls + pol_urls + general_urls:
        if item[0] not in seen:
            ordered.append(item)
            seen.add(item[0])
    return ordered


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def get_std_carrier_alias(carrier: str) -> str | None:
    """Return the alias carrier name used for standard D&D lookup, or None."""
    return _STD_CARRIER_ALIAS.get(carrier)


def fetch_standard_dd(pol_cc: str, pod_cc: str, force: bool = False) -> dict:
    """
    Scrape standard D&D free-time days for all carriers on a given route.

    Parameters
    ----------
    pol_cc : str
        Port-of-loading country code, e.g. "CA" or "JP".
    pod_cc : str
        Port-of-discharge country code, e.g. "TH".
    force : bool
        If True, bypass cache and re-scrape.

    Returns
    -------
    dict
        {carrier_name: {dem_pol, det_pol, comb_pol,
                        dem_pod, det_pod, comb_pod, source:"std"}}
        carrier_name uses canonical names (MAERSK, OCEAN NETWORK EXPRESS, ...).
        All day values are int or None.
        If a carrier page was unreachable, that carrier key is absent.
        If a page was reached but no numbers found, value is
            {"source": "std", "scraped": False}.
        This function never raises an exception.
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
            # Unreachable — skip entirely, not cached
            logger.warning("carrier %s: skipped (unreachable)", carrier)
            continue

        result[carrier] = record

    # Persist only carriers that returned actual data (scraped != False)
    cacheable = {k: v for k, v in result.items() if v.get("scraped") is not False}
    if cacheable:
        _save_cache(cache_key, cacheable)
        logger.info(
            "%s->%s: cached %d carrier(s) with D&D data",
            pol_cc, pod_cc, len(cacheable),
        )
    else:
        logger.info(
            "%s->%s: no D&D data found for any carrier; not caching",
            pol_cc, pod_cc,
        )

    return result


# ---------------------------------------------------------------------------
# CLI / QUICK TEST
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Scrape D&D free-time days from carrier websites")
    parser.add_argument("pol_cc", nargs="?", default="CA", help="POL country code (CA or JP)")
    parser.add_argument("pod_cc", nargs="?", default="TH", help="POD country code (TH)")
    parser.add_argument("--force", action="store_true", help="Bypass cache")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(message)s")
    data = fetch_standard_dd(args.pol_cc, args.pod_cc, force=args.force)

    if not data:
        print(f"No D&D data returned for {args.pol_cc}->{args.pod_cc}")
    else:
        print(f"\nD&D standard free time -- {args.pol_cc}->{args.pod_cc}\n")
        fmt = "{:<30} {:>8} {:>8} {:>8} {:>8} {:>8} {:>8}  {}"
        print(fmt.format(
            "CARRIER", "DEM_POL", "DET_POL", "COMB_POL",
            "DEM_POD", "DET_POD", "COMB_POD", "STATUS",
        ))
        print("-" * 90)
        for carrier, rec in sorted(data.items()):
            if rec.get("scraped") is False:
                print(fmt.format(carrier, "-", "-", "-", "-", "-", "-", "no data"))
            else:
                print(fmt.format(
                    carrier,
                    rec.get("dem_pol")  or "-",
                    rec.get("det_pol")  or "-",
                    rec.get("comb_pol") or "-",
                    rec.get("dem_pod")  or "-",
                    rec.get("det_pod")  or "-",
                    rec.get("comb_pod") or "-",
                    "ok",
                ))
