"""Structured metadata for human-readable diagnostics."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from COSMOLOGY.utils.frames import CoordinateFrame, EphemerisSource, ReferenceCenter


@dataclass(frozen=True)
class QuantityMetadata:
    """Every displayed quantity: value, unit, meaning, source, frame."""

    name: str
    value: float | str | None
    unit: str
    meaning: str
    source: str
    frame: CoordinateFrame | None = None
    subsystem: str = "engine"

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "value": self.value,
            "unit": self.unit,
            "meaning": self.meaning,
            "source": self.source,
            "frame": self.frame.value if self.frame else None,
            "subsystem": self.subsystem,
        }


def body_quantity_metadata(
    name: str,
    body_dict: dict[str, Any],
    *,
    center: ReferenceCenter,
    source: EphemerisSource,
    frame: CoordinateFrame,
) -> list[QuantityMetadata]:
    """Build metadata rows for a body block."""
    return [
        QuantityMetadata(
            name=f"{name} ecliptic longitude",
            value=body_dict.get("ecliptic_longitude_deg"),
            unit="deg",
            meaning="Apparent ecliptic longitude (λ)",
            source=source.value,
            frame=frame,
        ),
        QuantityMetadata(
            name=f"{name} ecliptic latitude",
            value=body_dict.get("ecliptic_latitude_deg"),
            unit="deg",
            meaning="Apparent ecliptic latitude (β)",
            source=source.value,
            frame=frame,
        ),
        QuantityMetadata(
            name=f"{name} distance",
            value=body_dict.get("distance_au"),
            unit="AU",
            meaning=f"Range from {center.value} center",
            source=source.value,
            frame=None,
        ),
        QuantityMetadata(
            name=f"{name} right ascension",
            value=body_dict.get("ra_deg"),
            unit="deg",
            meaning="Equatorial right ascension (derived from state vector)",
            source=source.value,
            frame=CoordinateFrame.TRUE_EQUATOR_OF_DATE,
        ),
        QuantityMetadata(
            name=f"{name} declination",
            value=body_dict.get("dec_deg"),
            unit="deg",
            meaning="Equatorial declination (derived from state vector)",
            source=source.value,
            frame=CoordinateFrame.TRUE_EQUATOR_OF_DATE,
        ),
    ]
