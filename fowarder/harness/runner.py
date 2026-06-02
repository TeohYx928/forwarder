"""
Harness runner — drive all active sources, return a nested cell map.

    collect(routes, replay=False, force=False)
      -> { route_key: { carrier: { column_letter: value } } }

Lifecycle per run:
  1. status check  -- skip STUB / ERROR sources (logged, not silent)
  2. prefetch      -- one global fetch per active source (FreightPulse)
  3. per route     -- fetch_route once, then cells() per carrier
  4. merge         -- union column maps across sources into one dict per carrier

excel_gen / json_gen consume the returned map directly; they no longer need
any source-specific import.
"""

from __future__ import annotations

from fowarder.harness.base import RouteCtx, SourceStatus
from fowarder.harness.registry import SOURCES


def _active(sources, replay: bool):
    live = []
    for src in sources:
        st = src.status()
        if st is SourceStatus.ACTIVE:
            if hasattr(src, "replay"):
                src.replay = replay
            live.append(src)
        else:
            print(f"  [harness] skip {src.name}: status={st.value}")
    return live


def _route_ctxs(routes):
    out = []
    for r in routes:
        carriers = tuple(
            (c["name"] if isinstance(c, dict) else c) for c in r.get("carriers", [])
        )
        out.append(RouteCtx(pol_code=r["pol_code"], pod_code=r["pod_code"], carriers=carriers))
    return out


def collect(routes, replay: bool = False, force: bool = False) -> dict:
    """Run all active sources over `routes`. See module docstring for shape."""
    mode = "REPLAY (no network)" if replay else ("FORCE REFRESH" if force else "cache where possible")
    print(f"[harness] collect: {len(routes)} routes | mode={mode}")

    sources = _active(SOURCES, replay)
    for src in sources:
        if hasattr(src, "force"):
            src.force = force

    # 2. global prefetch
    for src in sources:
        src.prefetch()

    # 3 + 4. per route -> per carrier -> merged cells
    result: dict[str, dict[str, dict[str, str]]] = {}
    for ctx in _route_ctxs(routes):
        blobs = {src.name: src.fetch_route(ctx) for src in sources}
        per_carrier: dict[str, dict[str, str]] = {}
        for carrier in ctx.carriers:
            cells: dict[str, str] = {}
            for src in sources:
                cells.update(src.cells(ctx, carrier, blobs[src.name]))
            per_carrier[carrier] = cells
        result[ctx.key] = per_carrier

    return result


def market_indices() -> dict:
    """Row 1 market banner data (FBX/SCFI/WCI). Valid after collect() has run.

    Run-level, not a per-cell value, so it lives outside the cell map.
    Returns {} if FreightPulse was skipped (replay / no key).
    """
    for src in SOURCES:
        if getattr(src, "name", "") == "freightpulse":
            return getattr(src, "indices", {}) or {}
    return {}


def demo():
    """Smoke run against config ROUTES in replay mode (no quota burn)."""
    from fowarder.config import ROUTES
    out = collect(ROUTES, replay=True)
    for route_key, carriers in out.items():
        filled = sum(1 for c in carriers.values() if c)
        print(f"  {route_key}: {len(carriers)} carriers, {filled} with cells")
    return out


if __name__ == "__main__":
    demo()
