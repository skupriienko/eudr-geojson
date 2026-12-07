"""Fuzz tests for malformed GeoJSON inputs and MCP 4 MiB payload guard."""

from __future__ import annotations

from eudr_traces_geojson_bridge.engine import validate_eudr_geojson
from eudr_traces_geojson_bridge.mcp_server import MAX_PAYLOAD_BYTES, handle_raw_line


def test_fuzz_malformed_geojson_never_crashes() -> None:
    for bad in (
        {},
        {"type": "FeatureCollection", "features": []},
        {"type": "Feature", "geometry": {"type": "Polygon", "coordinates": ["bad"]}},
        {"type": "Feature", "geometry": {"type": "Point", "coordinates": [True, False]}},
        {"type": "Feature", "geometry": {"type": "MultiPolygon", "coordinates": []}},
    ):
        report = validate_eudr_geojson(bad)
        assert report.valid is False
        assert len(report.receipt_sha256) == 64


def test_fuzz_mcp_oversized_payload_guard() -> None:
    oversized = '{"jsonrpc":"2.0","id":1,"method":"ping","params":{"pad":"' + (
        "A" * (MAX_PAYLOAD_BYTES + 64)
    ) + '"}}'
    resp = handle_raw_line(oversized)
    assert resp is not None
    assert resp["error"]["code"] == -32600
