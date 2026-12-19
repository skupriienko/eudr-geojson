# `eudr-geojson`

![Version](https://img.shields.io/badge/version-0.1.1-blue)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-blue.svg)](https://www.python.org/downloads/)

**EU Deforestation Regulation (EUDR) TRACES GeoJSON Bridge** — Eliminate EU TRACES NT polygon rejections before due-diligence filing. Validates WGS84 GeoJSON ring closure, anti-self-intersection, and the 4-hectare polygon vs. point threshold.

## Why This Exists

Commodity importers get blocked at EU borders when TRACES NT rejects GeoJSON geolocation files for unclosed rings, self-intersecting polygons, or plots >=4 hectares submitted as single points. Discovering geometry errors during customs clearance halts shipments.

## Quickstart & Verified Examples

Install editable or from source in Python 3.11+:

```bash
pip install -e .
eudr-geojson license --json
python examples/quickstart.py
```

Key capabilities:

- **Zero Runtime Python Dependencies:** Runs on Python `>=3.11` standard library.
- **Deterministic Validation:** Repeatable pass/fail outputs suited for CI/CD gates and pre-flight audits.
- **MCP Server (`eudr-geojson-mcp`):** Exposes deterministic validation tools over stdio MCP.

## Technical Architecture & Specialist Reference

See [docs/spec.md](docs/spec.md) for the full technical specification, schema rules, and exit codes.

- `src/eudr_geojson/__init__.py`: Public Python API (12 exported symbols).
- `src/eudr_geojson/cli.py`: CLI entrypoint supporting `validate, area, verify-receipt, license` subcommands.
- `src/eudr_geojson/mcp_server.py`: Stdio MCP server entrypoint (`eudr-geojson-mcp`).
- `examples/quickstart.py`: Runnable end-to-end verification script.
- `tests/`: Unit, integration, property, and mutation/fuzz test suites.

## When NOT to Use

- **Not a TRACES NT API Client:** Validates and repairs GeoJSON locally; it does not submit Due Diligence Statements to EU TRACES NT.
- **Not a Satellite Deforestation Classifier:** Checks polygon topology, CRS bounds, and area thresholds rather than analyzing Sentinel imagery.
- **Not a General GIS Suite:** Focused strictly on EUDR Article 9 geolocation compliance.

## Maintainer

Serhii Kupriienko (@skupriienko) — https://github.com/skupriienko · https://skupriienko.github.io/
