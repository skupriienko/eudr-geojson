"""Property-based invariant tests for WGS84 geodesic area & receipt determinism."""

from __future__ import annotations

import random

from eudr_traces_geojson_bridge.engine import (
    compute_geodesic_ring_area_hectares,
    validate_eudr_geojson,
)
from tests.unit.test_eudr_rules import VALID_POLYGON_FEATURE


def test_property_receipt_determinism() -> None:
    first = validate_eudr_geojson(VALID_POLYGON_FEATURE)
    for _ in range(10):
        nxt = validate_eudr_geojson(VALID_POLYGON_FEATURE)
        assert nxt.receipt_sha256 == first.receipt_sha256
        assert nxt.total_area_hectares == first.total_area_hectares


def test_property_geodesic_area_positive_and_monotonic() -> None:
    rng = random.Random(2026)
    for _ in range(25):
        lon = rng.uniform(-60.0, 60.0)
        lat = rng.uniform(-40.0, 40.0)
        d_small = 0.001
        d_large = 0.002
        ring_small = [
            [lon, lat],
            [lon + d_small, lat],
            [lon + d_small, lat + d_small],
            [lon, lat + d_small],
            [lon, lat],
        ]
        ring_large = [
            [lon, lat],
            [lon + d_large, lat],
            [lon + d_large, lat + d_large],
            [lon, lat + d_large],
            [lon, lat],
        ]
        a_small = compute_geodesic_ring_area_hectares(ring_small)
        a_large = compute_geodesic_ring_area_hectares(ring_large)
        assert a_small > 0.0
        assert a_large > a_small * 3.5


def test_property_point_4ha_threshold_invariant() -> None:
    for ha in (4.0, 4.1, 10.0, 100.0):
        feat = {
            "type": "Feature",
            "properties": {"area_hectares": ha},
            "geometry": {"type": "Point", "coordinates": [10.0, 10.0]},
        }
        report = validate_eudr_geojson(feat)
        assert report.valid is False
        assert any(f.rule_id == "EUDR-AREA-03" for f in report.findings)
