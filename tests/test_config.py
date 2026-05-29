"""Smoke tests for config structure."""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from freightify.config import ROUTES, COLUMNS, LOCODE_TO_COUNTRY, FORWARDER_VESSEL_MAP


def test_columns_count():
    assert len(COLUMNS) == 33, f"Expected 33 columns, got {len(COLUMNS)}"


def test_routes_structure():
    assert len(ROUTES) > 0
    for route in ROUTES:
        assert "pol_code" in route
        assert "pod_code" in route
        assert "pol_name" in route
        assert "pod_name" in route
        assert "carriers" in route
        assert len(route["carriers"]) > 0


def test_routes_locodes_in_locode_map():
    for route in ROUTES:
        assert route["pol_code"] in LOCODE_TO_COUNTRY, \
            f"POL {route['pol_code']} missing from LOCODE_TO_COUNTRY"
        assert route["pod_code"] in LOCODE_TO_COUNTRY, \
            f"POD {route['pod_code']} missing from LOCODE_TO_COUNTRY"


def test_forwarder_vessel_map_keys_match_routes():
    route_keys = {f"{r['pol_code']}->{r['pod_code']}" for r in ROUTES}
    for key in FORWARDER_VESSEL_MAP:
        assert key in route_keys, \
            f"FORWARDER_VESSEL_MAP key {key!r} has no matching route"
