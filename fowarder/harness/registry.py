"""
Source registry — the ordered list of adapters the runner walks.

Add a new platform: implement its adapter in adapters.py, append it here.
That is the ENTIRE wiring step (vs editing main.py + excel_gen + json_gen).

Order matters only on column collision: a later source overwrites an earlier
one for the same column letter. Today there are no collisions.
"""

from fowarder.harness.adapters import (
    GoCometSource,
    FreightPulseSource,
    DDScraperSource,
)

SOURCES = [
    GoCometSource(),
    FreightPulseSource(),
    DDScraperSource(),   # STUB — skipped by runner until status() == ACTIVE
]
