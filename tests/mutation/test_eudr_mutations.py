"""Mutation tests verifying each EUDR GeoJSON rule catches targeted faults."""

from __future__ import annotations

import copy

from tests.unit.test_eudr_rules import VALID_POLYGON_FEATURE
from eudr_traces_geojson_bridge.engine import validate_eudr_geojson


def test_mutation_out_of_bounds_wgs84_triggers_wgs84_01() -> None:
    mutated = copy.deepcopy(VALID_POLYGON_FEATURE)
    mutated["geometry"]["coordinates"][0][1] = [195.0, -10.0]  # type: ignore[index]
    report = validate_eudr_geojson(mutated)
    assert report.valid is False
    assert any(f.rule_id == "EUDR-WGS84-01" for f in report.findings)


def test_mutation_unclosed_ring_triggers_ring_02() -> None:
    mutated = copy.deepcopy(VALID_POLYGON_FEATURE)
    mutated["geometry"]["coordinates"][0][-1] = [-55.000, -9.998]  # type: ignore[index]
    report = validate_eudr_geojson(mutated)
    assert report.valid is False
    assert any(f.rule_id == "EUDR-RING-02" for f in report.findings)


def test_mutation_self_intersecting_bowtie_triggers_intersect_04() -> None:
    bowtie = {
        "type": "Feature",
        "id": "bowtie-1",
        "geometry": {
            "type": "Polygon",
            "coordinates": [
                [[0.0, 0.0], [0.01, 0.01], [0.01, 0.0], [0.0, 0.01], [0.0, 0.0]]
            ],
        },
    }
    report = validate_eudr_geojson(bowtie)
    assert report.valid is False
    assert any(f.rule_id == "EUDR-INTERSECT-04" for f in report.findings)


def test_mutation_bad_country_and_harvest_date_trigger_traces_05() -> None:
    mutated = copy.deepcopy(VALID_POLYGON_FEATURE)
    mutated["properties"]["country_of_production"] = "BRA"  # type: ignore[index]
    mutated["properties"]["harvest_date"] = "not-a-date"  # type: ignore[index]
    report = validate_eudr_geojson(mutated)
    assert report.valid is False
    traces_findings = [f for f in report.findings if f.rule_id == "EUDR-TRACES-05"]
    assert len(traces_findings) >= 2
