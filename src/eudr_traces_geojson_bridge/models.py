"""Data models for eudr-traces-geojson-bridge."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


class Severity(StrEnum):
    """Finding severity levels."""

    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


@dataclass(frozen=True, slots=True)
class PlotSummary:
    """Normalized summary of a validated EUDR plot feature."""

    plot_id: str
    geometry_type: str
    area_hectares: float
    ring_count: int
    vertex_count: int

    def to_dict(self) -> dict[str, Any]:
        """Serialize plot summary to dictionary."""
        return {
            "plot_id": self.plot_id,
            "geometry_type": self.geometry_type,
            "area_hectares": round(self.area_hectares, 6),
            "ring_count": self.ring_count,
            "vertex_count": self.vertex_count,
        }


@dataclass(frozen=True, slots=True)
class RuleFinding:
    """Single deterministic EUDR compliance finding."""

    rule_id: str
    severity: Severity
    message: str
    location: str = "geojson"

    def to_dict(self) -> dict[str, Any]:
        """Serialize finding to dictionary."""
        return {
            "rule_id": self.rule_id,
            "severity": self.severity.value,
            "message": self.message,
            "location": self.location,
        }


@dataclass(frozen=True, slots=True)
class ValidationReport:
    """Complete deterministic EUDR TRACES NT validation report."""

    valid: bool
    feature_count: int
    total_area_hectares: float
    plots: tuple[PlotSummary, ...] = field(default_factory=tuple)
    findings: tuple[RuleFinding, ...] = field(default_factory=tuple)
    receipt_sha256: str = ""
    rules_evaluated: tuple[str, ...] = field(default_factory=tuple)

    @property
    def error_count(self) -> int:
        """Count error-level findings."""
        return sum(1 for f in self.findings if f.severity == Severity.ERROR)

    def to_dict(self) -> dict[str, Any]:
        """Serialize report to dictionary."""
        return {
            "valid": self.valid,
            "feature_count": self.feature_count,
            "total_area_hectares": round(self.total_area_hectares, 6),
            "error_count": self.error_count,
            "plots": [p.to_dict() for p in self.plots],
            "rules_evaluated": list(self.rules_evaluated),
            "findings": [f.to_dict() for f in self.findings],
            "receipt_sha256": self.receipt_sha256,
        }
