"""
Source adapters — wrap existing clients behind the FreightSource contract.

NON-INVASIVE: every adapter calls the platform's existing client functions
unchanged. Promoting a stub to live = rewrite that platform's client.py and
flip the adapter's status() to ACTIVE; nothing else in the harness changes.

Replay mode (self.replay set by the runner) forbids network egress:
  - GoComet returns only what's already in cache/scrape/, else {}.
  - FreightPulse is skipped entirely (no cache layer to replay from).
"""

from __future__ import annotations

import os
from typing import Any

from fowarder.harness.base import RouteCtx, SourceStatus

# existing clients — called as-is
from fowarder.gocomet import client as gc
from fowarder.freightpulse import client as fp
from fowarder.config import FP_API_KEY


# ---------------------------------------------------------------------------
# GoComet — vessel schedules -> cols P Q R S T U W
# ---------------------------------------------------------------------------
class GoCometSource:
    name = "gocomet"
    target_columns = ["P", "Q", "R", "S", "T", "U", "W"]

    def __init__(self, force: bool = False):
        self.force = force      # maps to GoComet --refresh
        self.replay = False     # set by runner; True => never hit network

    def status(self) -> SourceStatus:
        return SourceStatus.ACTIVE

    def prefetch(self) -> None:
        # per-route source; nothing global to fetch
        return None

    def fetch_route(self, route: RouteCtx) -> dict:
        if self.replay and not self._has_cache(route):
            print(f"  [harness:gocomet] replay miss {route.key} -> {{}} (no cache)")
            return {}
        return gc.scrape_schedule_for_route(
            route.pol_code, route.pod_code, force=self.force,
        )

    def cells(self, route: RouteCtx, carrier: str, blob: dict) -> dict[str, Any]:
        sched = gc.get_schedule_for_carrier(blob or {}, carrier)
        if not sched:
            return {}
        return {
            "P": sched.get("transit_days", ""),   # int | ""
            "Q": sched.get("frequency", ""),      # int | ""
            "R": sched.get("transshipment", ""),
            "S": sched.get("vessel", ""),
            "T": sched.get("cy_cutoff_day", ""),
            "U": sched.get("etd_day", ""),
            "W": sched.get("eta_day", ""),
        }

    @staticmethod
    def _has_cache(route: RouteCtx) -> bool:
        path = os.path.join(gc._CACHE_DIR, f"sched_{route.pol_code}_{route.pod_code}.json")
        return os.path.exists(path)


# ---------------------------------------------------------------------------
# FreightPulse — market intel -> col AD (Remarks), col AE (TTAP)
# (Row 1 market banner handled separately by output generators.)
# ---------------------------------------------------------------------------
class FreightPulseSource:
    name = "freightpulse"
    target_columns = ["AD", "AE"]

    def __init__(self):
        self.replay = False
        self._data: tuple | None = None   # (congestion, carriers_perf, disruptions, indices)

    def status(self) -> SourceStatus:
        if not FP_API_KEY:
            return SourceStatus.ERROR     # no key configured
        return SourceStatus.ACTIVE

    def prefetch(self) -> None:
        if self.replay:
            print("  [harness:freightpulse] replay mode -> skipped (no cache layer)")
            self._data = ({}, {}, [], {})
            return
        self._data = fp.fetch_fp_all()

    def fetch_route(self, route: RouteCtx) -> None:
        # global source; route blob unused, cells() reads prefetched data
        return None

    def cells(self, route: RouteCtx, carrier: str, blob: Any) -> dict[str, Any]:
        if self._data is None:
            return {}
        congestion, carriers_perf, disruptions, _indices = self._data
        out: dict[str, Any] = {}
        remarks = fp.build_fp_remarks(route.pol_code, route.pod_code, disruptions, congestion)
        if remarks:
            out["AD"] = remarks
        ttap = fp.build_fp_ttap_comment(carrier, carriers_perf)
        if ttap:
            out["AE"] = ttap
        return out

    @property
    def indices(self) -> dict:
        """Row 1 market banner data (consumed by excel_gen/json_gen, not a cell)."""
        return self._data[3] if self._data else {}


# ---------------------------------------------------------------------------
# D&D free time -> cols X Y Z AA AB AC  (STUB — no live source yet)
# ---------------------------------------------------------------------------
class DDScraperSource:
    name = "dd_scraper"
    target_columns = ["X", "Y", "Z", "AA", "AB", "AC"]

    def status(self) -> SourceStatus:
        return SourceStatus.STUB   # runner skips; cols stay blank

    def prefetch(self) -> None:
        return None

    def fetch_route(self, route: RouteCtx) -> None:
        return None

    def cells(self, route: RouteCtx, carrier: str, blob: Any) -> dict[str, Any]:
        return {}   # blank pending live source — see dd_scraper/client.py
