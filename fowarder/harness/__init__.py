"""
Harness layer — uniform contract over all freight data sources.

Wraps each `fowarder/<platform>/client.py` behind one Protocol
(`FreightSource`) so the pipeline can collect cells without knowing any
source-specific shape, cache quirk, or auth scheme.

Public surface:
    FreightSource   -- the contract every source adapter implements (base.py)
    SourceStatus    -- ACTIVE | STUB | QUOTA_EXHAUSTED | ERROR
    RouteCtx        -- per-route context passed to sources
    RunResult       -- collect() output: .cells + .market (base.py)
    SOURCES         -- registry of live adapter instances (registry.py)
    collect()       -- run all active sources, return a RunResult (runner.py)

Design notes:
    - Adapters are non-invasive: they call existing client functions, never
      modify them. Swapping a stub for a live source = swap the adapter class.
    - Replay mode (collect(replay=True)) forbids network egress so column
      mapping + output generation can be tested without burning GoComet quota.
"""

from fowarder.harness.base import FreightSource, SourceStatus, RouteCtx, RunResult
from fowarder.harness.registry import SOURCES
from fowarder.harness.runner import collect

__all__ = ["FreightSource", "SourceStatus", "RouteCtx", "RunResult", "SOURCES", "collect"]
