"""
Harness contract — the Protocol every freight source adapter implements.

A source has two fetch granularities, matching how the real clients work:
  - prefetch()      one global call per run (e.g. FreightPulse fetches all
                    ports/carriers once). No-op for per-route sources.
  - fetch_route()   one call per route, returns an opaque blob (e.g. GoComet
                    {carrier: schedule}). The blob is handed back to cells().
  - cells()         maps (route, carrier, blob) -> {column_letter: value}.

The runner never inspects a blob; only the source that produced it does.
Column letters (P, Q, AD, ...) match the reference Excel / COLUMNS list.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Protocol, runtime_checkable


class SourceStatus(str, Enum):
    """Operational state of a source for the current run."""
    ACTIVE = "active"                    # live, returning data
    STUB = "stub"                        # not integrated yet (skipped by runner)
    QUOTA_EXHAUSTED = "quota_exhausted"  # rate-limited this period
    ERROR = "error"                      # configured but failing (e.g. missing key)


@dataclass(frozen=True)
class RouteCtx:
    """Per-route context passed to every source."""
    pol_code: str
    pod_code: str
    carriers: tuple[str, ...] = field(default_factory=tuple)

    @property
    def key(self) -> str:
        return f"{self.pol_code}->{self.pod_code}"


@dataclass(frozen=True)
class RunResult:
    """Output of collect(): per-Carrier cells + run-level market data.

    cells:  { route_key: { carrier: { column_letter: value } } }
    market: Market Index Row data (FBX/SCFI/WCI), unioned across active
            sources. Empty when no source contributed it (replay / no key).
    """
    cells: dict
    market: dict = field(default_factory=dict)


@runtime_checkable
class FreightSource(Protocol):
    """Contract for a freight data source. See module docstring for lifecycle."""

    name: str                  # short id, e.g. "gocomet"
    target_columns: list[str]  # column letters this source fills, e.g. ["P", "Q"]

    def status(self) -> SourceStatus: ...

    def prefetch(self) -> None:
        """Optional global fetch. Per-route sources leave this a no-op."""
        ...

    def fetch_route(self, route: RouteCtx) -> Any:
        """Return an opaque per-route blob (passed back to cells())."""
        ...

    def cells(self, route: RouteCtx, carrier: str, blob: Any) -> dict[str, Any]:
        """Map one (route, carrier) to {column_letter: value}.

        Values are native (int for transit/frequency, str for text) so output
        generators keep Excel number formatting. Empty == column omitted.
        """
        ...


class ReplayViolation(RuntimeError):
    """Raised when a source would hit the network during replay mode."""
