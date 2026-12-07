# eudr-traces-geojson-bridge

Deterministic **EU Deforestation Regulation (EUDR) TRACES NT** WGS84 GeoJSON compliance bridge.

## Features

- **Zero Third-Party Runtime Dependencies**: Pure Python 3.11+ standard library.
- **6 Deterministic Rule Families**:
  1. `EUDR-WGS84-01`: WGS84 coordinate bounds (`-180..180`, `-90..90`).
  2. `EUDR-RING-02`: Polygon ring closure (`ring[0] == ring[-1]`) and minimum 4-vertex LinearRing check.
  3. `EUDR-AREA-03`: Spherical-excess WGS84 geodesic area in hectares; enforces Polygon/MultiPolygon for `>= 4.0 ha` plots.
  4. `EUDR-INTERSECT-04`: Segment-intersection anti-self-intersection detector.
  5. `EUDR-TRACES-05`: TRACES NT DDS country, HS/CN commodity code, and cutoff date checks.
  6. `AUDIT-SHA-06`: Deterministic canonical SHA-256 audit receipt generation and verification.
- **MCP 2026-07-28 Stdio Server**: 4 MiB payload guard, `initialize`, `ping`, `tools/list`, and `tools/call`.
- **Offline Commercial License Guard**: Free for `<200` employees and `<$10M` ARR; offline HMAC-SHA256 key for enterprise.

## Quick Start

```bash
PYTHONPATH=src python3 -m eudr_traces_geojson_bridge.cli validate plots.geojson
PYTHONPATH=src python3 -m eudr_traces_geojson_bridge.mcp_server
PYTHONPATH=src pytest -W error
```

## License

Dual-licensed under Apache-2.0 (`LICENSE`) and Commercial Enterprise Terms (`LICENSE-COMMERCIAL.md`).
