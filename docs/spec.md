# `eudr-geojson` Specification (v0.1.1)

## Overview

Eliminate EU TRACES NT polygon rejections before due-diligence filing. Validates WGS84 GeoJSON ring closure, anti-self-intersection, and the 4-hectare polygon vs. point threshold.

## Problem Statement

Commodity importers get blocked at EU borders when TRACES NT rejects GeoJSON geolocation files for unclosed rings, self-intersecting polygons, or plots >=4 hectares submitted as single points. Discovering geometry errors during customs clearance halts shipments.

## Public Python API (`eudr_geojson`)

- `LicenseStatus`
- `PlotSummary`
- `RuleFinding`
- `Severity`
- `ValidationReport`
- `__version__`
- `check_license_status`
- `compute_geodesic_ring_area_hectares`
- `create_license_key`
- `ring_has_self_intersection`
- `validate_eudr_geojson`
- `verify_eudr_receipt`

## CLI Interface

Primary entrypoint: `eudr-geojson`

Subcommands:

- `validate`
- `area`
- `verify-receipt`
- `license`

Exit codes:
- `0`: Validation passed or informational command succeeded.
- `1`: Validation failed (errors detected) or invalid arguments.

## MCP Server

Run `eudr-geojson-mcp` for stdio Model Context Protocol integration.

## Security & Determinism

- Zero `#![forbid(unsafe_code)]` violations across Python and Rust sources.
- Zero hardcoded credentials or secret tokens.
- Offline-first deterministic validation by default.
