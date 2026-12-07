"""CLI entrypoint for eudr-traces-geojson-bridge."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from .engine import (
    compute_geodesic_ring_area_hectares,
    validate_eudr_geojson,
    verify_eudr_receipt,
)
from .license_guard import check_license_status


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="eudr-traces-geojson-bridge",
        description="EUDR TRACES NT WGS84 GeoJSON Polygon & 4-Hectare Compliance Bridge",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_val = sub.add_parser("validate", help="Validate a GeoJSON file for EUDR TRACES NT")
    p_val.add_argument("geojson_file", type=Path)
    p_val.add_argument("--format", choices=["json", "text"], default="json")

    p_area = sub.add_parser("area", help="Compute geodesic area in hectares for a GeoJSON file")
    p_area.add_argument("geojson_file", type=Path)

    p_rec = sub.add_parser("verify-receipt", help="Verify canonical SHA-256 audit receipt")
    p_rec.add_argument("geojson_file", type=Path)
    p_rec.add_argument("sha256")

    p_lic = sub.add_parser("license", help="Check offline commercial/community license status")
    p_lic.add_argument("--license-key", default=None)
    p_lic.add_argument("--employees", type=int, default=None)
    p_lic.add_argument("--arr-usd", type=int, default=None)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run CLI and return POSIX exit code."""
    parser = _build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)

    if args.command == "validate":
        path: Path = args.geojson_file
        if not path.is_file():
            print(json.dumps({"error": f"File not found: {path}"}), file=sys.stderr)
            return 2
        data = json.loads(path.read_text(encoding="utf-8"))
        report = validate_eudr_geojson(data)
        if args.format == "json":
            print(json.dumps(report.to_dict(), indent=2))
        else:
            status = "VALID" if report.valid else "INVALID"
            print(
                f"{status} plots={report.feature_count} "
                f"area_ha={report.total_area_hectares:.4f} receipt={report.receipt_sha256}"
            )
        return 0 if report.valid else 1

    if args.command == "area":
        path = args.geojson_file
        if not path.is_file():
            print(json.dumps({"error": f"File not found: {path}"}), file=sys.stderr)
            return 2
        data = json.loads(path.read_text(encoding="utf-8"))
        coords = data.get("geometry", data).get("coordinates", [])
        area_ha = compute_geodesic_ring_area_hectares(coords[0]) if coords else 0.0
        print(json.dumps({"area_hectares": round(area_ha, 6)}))
        return 0

    if args.command == "verify-receipt":
        path = args.geojson_file
        if not path.is_file():
            print(json.dumps({"error": f"File not found: {path}"}), file=sys.stderr)
            return 2
        data = json.loads(path.read_text(encoding="utf-8"))
        matched = verify_eudr_receipt(data, args.sha256)
        print(json.dumps({"matched": matched, "expected": args.sha256}))
        return 0 if matched else 1

    if args.command == "license":
        lic = check_license_status(
            license_key=args.license_key,
            employees=args.employees,
            arr_usd=args.arr_usd,
        )
        print(json.dumps(lic.to_dict(), indent=2))
        return 0 if lic.licensed else 1

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
