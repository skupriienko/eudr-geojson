"""EUDR TRACES NT WGS84 GeoJSON topology, 4-hectare threshold, and ring validator."""

from __future__ import annotations

from .engine import (
    compute_geodesic_ring_area_hectares,
    ring_has_self_intersection,
    validate_eudr_geojson,
    verify_eudr_receipt,
)
from .license_guard import LicenseStatus, check_license_status, create_license_key
from .models import PlotSummary, RuleFinding, Severity, ValidationReport

__version__ = "0.1.1"

__all__ = [
    "LicenseStatus",
    "PlotSummary",
    "RuleFinding",
    "Severity",
    "ValidationReport",
    "__version__",
    "check_license_status",
    "compute_geodesic_ring_area_hectares",
    "create_license_key",
    "ring_has_self_intersection",
    "validate_eudr_geojson",
    "verify_eudr_receipt",
]
