"""Deterministic EUDR TRACES NT WGS84 GeoJSON validation engine."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import math
import re
from typing import Any

from .models import PlotSummary, RuleFinding, Severity, ValidationReport

RULE_ENGINE_VERSION = "1.0.0"

RULES_EVALUATED: tuple[str, ...] = (
    "EUDR-WGS84-01",
    "EUDR-RING-02",
    "EUDR-AREA-03",
    "EUDR-INTERSECT-04",
    "EUDR-TRACES-05",
    "AUDIT-SHA-06",
)

WGS84_RADIUS_M = 6378137.0
FOUR_HECTARES = 4.0
ISO_COUNTRY_RE = re.compile(r"^[A-Z]{2}$")
EUDR_HS_PREFIXES: tuple[str, ...] = (
    "0102",
    "0201",
    "0202",
    "0901",
    "1201",
    "1511",
    "1801",
    "1803",
    "1804",
    "1805",
    "1806",
    "4001",
    "4401",
    "4403",
    "4407",
    "4408",
    "4410",
    "4411",
    "4412",
    "47",
    "48",
    "49",
)
CUTOFF_DATE = dt.date(2020, 12, 31)


def _is_valid_wgs84_coord(coord: Any) -> tuple[bool, str | None]:
    if not isinstance(coord, list) or len(coord) < 2:
        return False, "Coordinate must be [lon, lat(, alt)] list"
    lon, lat = coord[0], coord[1]
    if not isinstance(lon, (int, float)) or not isinstance(lat, (int, float)):
        return False, "Longitude and latitude must be numeric"
    if isinstance(lon, bool) or isinstance(lat, bool):
        return False, "Longitude and latitude cannot be booleans"
    if not (math.isfinite(lon) and math.isfinite(lat)):
        return False, "Coordinate contains NaN or Inf"
    if lon < -180.0 or lon > 180.0:
        return False, f"Longitude {lon} out of WGS84 bounds [-180, 180]"
    if lat < -90.0 or lat > 90.0:
        return False, f"Latitude {lat} out of WGS84 bounds [-90, 90]"
    return True, None


def compute_geodesic_ring_area_hectares(ring: list[list[float]]) -> float:
    """Compute geodesic area of a closed WGS84 ring in hectares (Chamberlain-Duquette)."""
    if len(ring) < 4:
        return 0.0
    total = 0.0
    for i in range(len(ring) - 1):
        lon1, lat1 = math.radians(ring[i][0]), math.radians(ring[i][1])
        lon2, lat2 = math.radians(ring[i + 1][0]), math.radians(ring[i + 1][1])
        total += (lon2 - lon1) * (2.0 + math.sin(lat1) + math.sin(lat2))
    area_m2 = abs(total * (WGS84_RADIUS_M**2) / 2.0)
    return area_m2 / 10000.0


def _segments_intersect(
    p1: tuple[float, float],
    p2: tuple[float, float],
    q1: tuple[float, float],
    q2: tuple[float, float],
) -> bool:
    def orient(a: tuple[float, float], b: tuple[float, float], c: tuple[float, float]) -> float:
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])

    def on_seg(a: tuple[float, float], b: tuple[float, float], c: tuple[float, float]) -> bool:
        return min(a[0], b[0]) <= c[0] <= max(a[0], b[0]) and min(a[1], b[1]) <= c[1] <= max(
            a[1], b[1]
        )

    o1 = orient(p1, p2, q1)
    o2 = orient(p1, p2, q2)
    o3 = orient(q1, q2, p1)
    o4 = orient(q1, q2, p2)

    if ((o1 > 0 and o2 < 0) or (o1 < 0 and o2 > 0)) and (
        (o3 > 0 and o4 < 0) or (o3 < 0 and o4 > 0)
    ):
        return True
    if o1 == 0 and on_seg(p1, p2, q1):
        return True
    if o2 == 0 and on_seg(p1, p2, q2):
        return True
    if o3 == 0 and on_seg(q1, q2, p1):
        return True
    return bool(o4 == 0 and on_seg(q1, q2, p2))


def ring_has_self_intersection(ring: list[list[float]]) -> bool:
    """Detect non-adjacent segment intersections in a closed GeoJSON LinearRing."""
    n = len(ring) - 1
    if n < 4:
        return False
    segs = [((ring[i][0], ring[i][1]), (ring[i + 1][0], ring[i + 1][1])) for i in range(n)]
    for i in range(n):
        for j in range(i + 2, n):
            if i == 0 and j == n - 1:
                continue
            if _segments_intersect(segs[i][0], segs[i][1], segs[j][0], segs[j][1]):
                return True
    return False


def _validate_polygon_rings(
    rings: Any,
    plot_id: str,
    findings: list[RuleFinding],
) -> tuple[float, int, int]:
    if not isinstance(rings, list) or not rings:
        findings.append(
            RuleFinding(
                "EUDR-RING-02",
                Severity.ERROR,
                f"Plot {plot_id}: Polygon must have at least one LinearRing",
                plot_id,
            )
        )
        return 0.0, 0, 0

    total_area_ha = 0.0
    total_vertices = 0
    for ring_idx, ring in enumerate(rings):
        if not isinstance(ring, list) or len(ring) < 4:
            findings.append(
                RuleFinding(
                    "EUDR-RING-02",
                    Severity.ERROR,
                    f"Plot {plot_id} ring[{ring_idx}]: LinearRing requires >= 4 positions",
                    f"{plot_id}/ring[{ring_idx}]",
                )
            )
            continue

        coords_ok = True
        clean_ring: list[list[float]] = []
        for c_idx, coord in enumerate(ring):
            ok, err = _is_valid_wgs84_coord(coord)
            if not ok:
                coords_ok = False
                findings.append(
                    RuleFinding(
                        "EUDR-WGS84-01",
                        Severity.ERROR,
                        f"Plot {plot_id} ring[{ring_idx}][{c_idx}]: {err}",
                        f"{plot_id}/ring[{ring_idx}]",
                    )
                )
            else:
                clean_ring.append([float(coord[0]), float(coord[1])])

        total_vertices += len(ring)
        if not coords_ok:
            continue

        if clean_ring[0] != clean_ring[-1]:
            findings.append(
                RuleFinding(
                    "EUDR-RING-02",
                    Severity.ERROR,
                    f"Plot {plot_id} ring[{ring_idx}]: Ring is not closed (first != last)",
                    f"{plot_id}/ring[{ring_idx}]",
                )
            )
            continue

        if ring_has_self_intersection(clean_ring):
            findings.append(
                RuleFinding(
                    "EUDR-INTERSECT-04",
                    Severity.ERROR,
                    f"Plot {plot_id} ring[{ring_idx}]: Self-intersecting polygon ring detected",
                    f"{plot_id}/ring[{ring_idx}]",
                )
            )

        ring_area = compute_geodesic_ring_area_hectares(clean_ring)
        if ring_area <= 0.0:
            findings.append(
                RuleFinding(
                    "EUDR-RING-02",
                    Severity.ERROR,
                    f"Plot {plot_id} ring[{ring_idx}]: Degenerate zero-area polygon ring",
                    f"{plot_id}/ring[{ring_idx}]",
                )
            )
        if ring_idx == 0:
            total_area_ha += ring_area
        else:
            total_area_ha = max(0.0, total_area_ha - ring_area)

    return total_area_ha, len(rings), total_vertices


def _compute_receipt(
    feature_count: int,
    total_area_ha: float,
    plots: tuple[PlotSummary, ...],
    findings: tuple[RuleFinding, ...],
) -> str:
    payload: dict[str, Any] = {
        "engine_version": RULE_ENGINE_VERSION,
        "feature_count": feature_count,
        "total_area_hectares": round(total_area_ha, 6),
        "plots": [p.to_dict() for p in plots],
        "findings": [f.to_dict() for f in findings],
    }
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def validate_eudr_geojson(geojson_data: dict[str, Any]) -> ValidationReport:
    """Validate GeoJSON Feature / FeatureCollection against EUDR TRACES NT rules."""
    findings: list[RuleFinding] = []
    plots: list[PlotSummary] = []

    gtype = geojson_data.get("type")
    if gtype == "FeatureCollection":
        raw_features = geojson_data.get("features")
        if not isinstance(raw_features, list) or not raw_features:
            findings.append(
                RuleFinding(
                    "EUDR-RING-02",
                    Severity.ERROR,
                    "FeatureCollection must contain a non-empty 'features' list",
                )
            )
            features: list[dict[str, Any]] = []
        else:
            features = [f for f in raw_features if isinstance(f, dict)]
    elif gtype == "Feature":
        features = [geojson_data]
    else:
        findings.append(
            RuleFinding(
                "EUDR-RING-02",
                Severity.ERROR,
                f"Unsupported GeoJSON root type '{gtype}' (expected Feature/FeatureCollection)",
            )
        )
        features = []

    total_area_ha = 0.0
    for idx, feat in enumerate(features, start=1):
        raw_props = feat.get("properties")
        props: dict[str, Any] = raw_props if isinstance(raw_props, dict) else {}
        plot_id = str(feat.get("id") or props.get("plot_id") or f"plot-{idx}")
        geom = feat.get("geometry")
        if not isinstance(geom, dict):
            findings.append(
                RuleFinding(
                    "EUDR-RING-02",
                    Severity.ERROR,
                    f"Plot {plot_id}: Missing geometry object",
                    plot_id,
                )
            )
            continue

        geom_type = str(geom.get("type", ""))
        coords = geom.get("coordinates")
        declared_area = props.get("area_hectares")

        if geom_type == "Point":
            ok, err = _is_valid_wgs84_coord(coords)
            if not ok:
                findings.append(
                    RuleFinding("EUDR-WGS84-01", Severity.ERROR, f"Plot {plot_id}: {err}", plot_id)
                )
            area_ha = float(declared_area) if isinstance(declared_area, (int, float)) else 0.0
            if area_ha >= FOUR_HECTARES:
                findings.append(
                    RuleFinding(
                        "EUDR-AREA-03",
                        Severity.ERROR,
                        f"Plot {plot_id}: Area {area_ha:.2f} ha >= 4.0 ha requires Polygon "
                        "(Point forbidden under EUDR Art. 9)",
                        plot_id,
                    )
                )
            plots.append(PlotSummary(plot_id, "Point", area_ha, 0, 1))
            total_area_ha += area_ha

        elif geom_type == "Polygon":
            area_ha, r_cnt, v_cnt = _validate_polygon_rings(coords, plot_id, findings)
            plots.append(PlotSummary(plot_id, "Polygon", area_ha, r_cnt, v_cnt))
            total_area_ha += area_ha

        elif geom_type == "MultiPolygon":
            if not isinstance(coords, list) or not coords:
                findings.append(
                    RuleFinding(
                        "EUDR-RING-02",
                        Severity.ERROR,
                        f"Plot {plot_id}: MultiPolygon must contain >= 1 polygon",
                        plot_id,
                    )
                )
                continue
            mp_area = 0.0
            mp_rings = 0
            mp_verts = 0
            for p_idx, poly_coords in enumerate(coords):
                a, r, v = _validate_polygon_rings(poly_coords, f"{plot_id}[{p_idx}]", findings)
                mp_area += a
                mp_rings += r
                mp_verts += v
            plots.append(PlotSummary(plot_id, "MultiPolygon", mp_area, mp_rings, mp_verts))
            total_area_ha += mp_area
        else:
            findings.append(
                RuleFinding(
                    "EUDR-RING-02",
                    Severity.ERROR,
                    f"Plot {plot_id}: Unsupported geometry type '{geom_type}'",
                    plot_id,
                )
            )

        # EUDR-TRACES-05: DDS metadata checks if present
        country = props.get("country_of_production")
        if country is not None and (
            not isinstance(country, str) or not ISO_COUNTRY_RE.match(country)
        ):
            findings.append(
                RuleFinding(
                    "EUDR-TRACES-05",
                    Severity.ERROR,
                    f"Plot {plot_id}: Invalid ISO 3166-1 alpha-2 country '{country}'",
                    f"{plot_id}/properties/country_of_production",
                )
            )
        hs_code = props.get("hs_code")
        if hs_code is not None:
            hs_str = str(hs_code).strip()
            if not hs_str.startswith(EUDR_HS_PREFIXES):
                findings.append(
                    RuleFinding(
                        "EUDR-TRACES-05",
                        Severity.WARNING,
                        f"Plot {plot_id}: HS code '{hs_str}' is outside core EUDR Annex I prefixes",
                        f"{plot_id}/properties/hs_code",
                    )
                )
        harvest_date = props.get("harvest_date")
        if harvest_date is not None:
            try:
                hd = dt.date.fromisoformat(str(harvest_date)[:10])
                if hd < CUTOFF_DATE:
                    findings.append(
                        RuleFinding(
                            "EUDR-TRACES-05",
                            Severity.INFO,
                            f"Plot {plot_id}: Harvest date {hd.isoformat()} predates EUDR cutoff",
                            f"{plot_id}/properties/harvest_date",
                        )
                    )
            except ValueError:
                findings.append(
                    RuleFinding(
                        "EUDR-TRACES-05",
                        Severity.ERROR,
                        f"Plot {plot_id}: Invalid ISO harvest_date '{harvest_date}'",
                        f"{plot_id}/properties/harvest_date",
                    )
                )

    ordered_plots = tuple(plots)
    ordered_findings = tuple(findings)
    receipt = _compute_receipt(len(features), total_area_ha, ordered_plots, ordered_findings)
    is_valid = not any(f.severity == Severity.ERROR for f in ordered_findings)
    return ValidationReport(
        valid=is_valid,
        feature_count=len(features),
        total_area_hectares=total_area_ha,
        plots=ordered_plots,
        findings=ordered_findings,
        receipt_sha256=receipt,
        rules_evaluated=RULES_EVALUATED,
    )


def verify_eudr_receipt(geojson_data: dict[str, Any], expected_sha256: str) -> bool:
    """Recompute canonical SHA-256 receipt for EUDR GeoJSON and compare."""
    cleaned = expected_sha256.strip().lower()
    if len(cleaned) != 64:
        return False
    report = validate_eudr_geojson(geojson_data)
    return report.receipt_sha256 == cleaned
