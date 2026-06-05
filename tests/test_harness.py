"""
Harness contract tests — run with: python -m pytest tests/test_harness.py

Covers:
  - every registered source conforms to the FreightSource Protocol
  - declared target_columns are non-empty and unique per source
  - replay mode performs zero network egress
  - stub sources are skipped and contribute no cells
"""

import pytest

from fowarder.config import ROUTES
from fowarder.harness import collect, SOURCES
from fowarder.harness.base import FreightSource, SourceStatus, RouteCtx


def test_all_sources_conform_to_protocol():
    for src in SOURCES:
        assert isinstance(src, FreightSource), f"{src.name} breaks FreightSource contract"


def test_target_columns_declared():
    for src in SOURCES:
        cols = src.target_columns
        assert cols, f"{src.name} declares no target_columns"
        assert len(cols) == len(set(cols)), f"{src.name} has duplicate columns"


def test_routectx_key():
    ctx = RouteCtx(pol_code="CNDLC", pod_code="THLCH")
    assert ctx.key == "CNDLC->THLCH"


def test_replay_does_no_network(monkeypatch):
    """In replay mode, requests.Session.get / requests.get must never fire."""
    import requests

    def _boom(*a, **k):
        raise AssertionError("network call during replay mode")

    monkeypatch.setattr(requests, "get", _boom)
    monkeypatch.setattr(requests.Session, "get", _boom)

    result = collect(ROUTES, replay=True)
    assert set(result.cells.keys()) == {f"{r['pol_code']}->{r['pod_code']}" for r in ROUTES}


def test_stub_contributes_no_cells():
    """dd_scraper is a stub -> its cols (X-AC) must be absent from every cell map."""
    stub_cols = {"X", "Y", "Z", "AA", "AB", "AC"}
    result = collect(ROUTES, replay=True)
    for carriers in result.cells.values():
        for cells in carriers.values():
            assert not (stub_cols & cells.keys()), "stub source leaked cells"


def test_replay_market_is_empty():
    """Replay yields no run-level Market Index Row data (FreightPulse has no cache)."""
    result = collect(ROUTES, replay=True)
    assert result.market == {}


def test_freightpulse_status_reflects_key(monkeypatch):
    from fowarder.harness.adapters import FreightPulseSource
    src = FreightPulseSource()
    monkeypatch.setattr("fowarder.harness.adapters.FP_API_KEY", "")
    assert src.status() is SourceStatus.ERROR
