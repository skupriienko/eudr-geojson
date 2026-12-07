---
name: eudr-traces-geojson-bridge
description: EU Deforestation Regulation (EUDR) TRACES NT WGS84 GeoJSON Polygon Topology, Ring-Closure, 4-Hectare Area Threshold & Anti-Self-Intersection Bridge.
---

# eudr-traces-geojson-bridge

Validate EUDR TRACES NT GeoJSON plots (`Point`, `Polygon`, `MultiPolygon`) for WGS84 bounds, ring closure, geodesic hectare area (`>= 4.0 ha` polygon requirement), anti-self-intersection, and DDS metadata with zero runtime dependencies.

## CLI Usage

```bash
# Validate a GeoJSON Feature / FeatureCollection for TRACES NT
eudr-traces-geojson-bridge validate plots.geojson --format json

# Compute geodesic area in hectares for a GeoJSON geometry
eudr-traces-geojson-bridge area plot.geojson

# Verify canonical SHA-256 audit receipt
eudr-traces-geojson-bridge verify-receipt plots.geojson <sha256_hex>

# Start MCP stdio JSON-RPC 2.0 server (protocol 2026-07-28)
eudr-traces-geojson-bridge-mcp
```

## Deterministic Rules

1. `EUDR-WGS84-01`: WGS84 coordinate bounds (`-180 <= lon <= 180`, `-90 <= lat <= 90`).
2. `EUDR-RING-02`: Ring closure (`ring[0] == ring[-1]`), >=4 vertices, non-zero area.
3. `EUDR-AREA-03`: Geodesic area in hectares; plots >= 4.0 ha must use Polygon/MultiPolygon (Point forbidden).
4. `EUDR-INTERSECT-04`: Anti-self-intersection check on polygon ring segments.
5. `EUDR-TRACES-05`: TRACES NT DDS metadata (ISO country, EUDR HS/CN commodity, cutoff date).
6. `AUDIT-SHA-06`: Deterministic canonical SHA-256 audit receipt generation and verification.

## MCP Tools (`2026-07-28`)

- `validate_eudr_geojson`: Validate GeoJSON Feature/FeatureCollection against EUDR TRACES NT rules.
- `compute_geodesic_area_ha`: Compute WGS84 geodesic area in hectares for a GeoJSON geometry.
- `verify_audit_receipt`: Recompute and verify canonical SHA-256 receipt for a GeoJSON payload.
- `check_license_status`: Inspect offline commercial/community license status.
