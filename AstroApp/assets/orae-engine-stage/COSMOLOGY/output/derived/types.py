"""Derived Metrics types — pure interpretation of Direct Metrics."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class DerivedMetrics:
    geocentric_bodies: dict[str, dict[str, Any]]
    motion: dict[str, dict[str, Any]]
    lunar: dict[str, Any]
    aspects: list[dict[str, Any]]
    pair_aspects: list[dict[str, Any]]
    orbital: dict[str, Any]
    screening: dict[str, Any]
    heliocentric_human: dict[str, dict[str, Any]]
    separations: list[dict[str, Any]] = field(default_factory=list)

    # Legacy alias — geocentric planets subset
    @property
    def geocentric_planets(self) -> dict[str, dict[str, Any]]:
        return {
            k: v for k, v in self.geocentric_bodies.items() if k in (
                "mercury", "venus", "mars", "jupiter", "saturn", "uranus", "neptune"
            )
        }
