"""Unit tests for EUDR TRACES NT WGS84 GeoJSON topology & 4-hectare rules."""

from __future__ import annotations

from eudr_traces_geojson_bridge.engine import (
    compute_geodesic_ring_area_hectares,
    ring_has_self_intersection,
    validate_eudr_geojson,
    verify_eudr_receipt,
)

# ~12.3 ha square near equator
VALID_POLYGON_FEATURE = {
    "type": "Feature",
    "id": "plot-001",
    "properties": {
        "country_of_production": "BR",
        "hs_code": "1201",
        "harvest_date": "2025-08-15",
    },
    "geometry": {
        "type": "Polygon",
        "coordinates": [
            [
                [-55.000, -10.000],
                [-54.997, -10.000],
                [-54.997, -9.997],
                [-55.000, -9.997],
                [-55.000, -10.000],
            ]
        ],
    },
}


def test_valid_eudr_polygon_feature() -> None:
    report = validate_eudr_geojson(VALID_POLYGON_FEATURE)
    assert report.valid is True
    assert report.feature_count == 1
    assert report.total_area_hectares > 4.0
    assert len(report.receipt_sha256) == 64
    assert verify_eudr_receipt(VALID_POLYGON_FEATURE, report.receipt_sha256) is True


def test_valid_small_point_under_4ha() -> None:
    pt = {
        "type": "Feature",
        "id": "small-1",
        "properties": {"area_hectares": 2.5, "country_of_production": "CI", "hs_code": "1801"},
        "geometry": {"type": "Point", "coordinates": [-5.5471, 7.5399]},
    }
    report = validate_eudr_geojson(pt)
    assert report.valid is True


def test_geodesic_area_and_self_intersection_helpers() -> None:
    ring = [
        [0.0, 0.0],
        [0.001, 0.0],
        [0.001, 0.001],
        [0.0, 0.001],
        [0.0, 0.0],
    ]
    area = compute_geodesic_ring_area_hectares(ring)
    assert 1.0 < area < 2.0
    assert ring_has_self_intersection(ring) is False

    bowtie = [
        [0.0, 0.0],
        [1.0, 1.0],
        [1.0, 0.0],
        [0.0, 1.0],
        [0.0, 0.0],
    ]
    assert ring_has_self_intersection(bowtie) is True
