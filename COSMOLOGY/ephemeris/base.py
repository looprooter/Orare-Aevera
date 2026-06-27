"""Abstract ephemeris backend interface."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Optional

from COSMOLOGY.utils.frames import CoordinateFrame, EphemerisSource, ReferenceCenter
from COSMOLOGY.utils.vectors import Vector3


@dataclass(frozen=True)
class BodyPosition:
    """
    Heliocentric or geocentric state.

    Derived spherical coordinates are computed from the Cartesian state vector.
    """

    name: str
    ecliptic_longitude_deg: float
    ecliptic_latitude_deg: float
    distance_au: float
    position_au: Vector3
    velocity_au_per_day: Optional[Vector3] = None
    ra_deg: float = 0.0
    dec_deg: float = 0.0
    frame: CoordinateFrame = CoordinateFrame.ECLIPTIC_J2000
    center: ReferenceCenter = ReferenceCenter.GEOCENTRIC
    ephemeris_source: EphemerisSource = EphemerisSource.VSOP87

    def state_vector_dict(self) -> dict[str, Any]:
        sv: dict[str, Any] = {
            "x_au": self.position_au.x,
            "y_au": self.position_au.y,
            "z_au": self.position_au.z,
        }
        if self.velocity_au_per_day is not None:
            sv["vx_au_per_day"] = self.velocity_au_per_day.x
            sv["vy_au_per_day"] = self.velocity_au_per_day.y
            sv["vz_au_per_day"] = self.velocity_au_per_day.z
        return sv


class EphemerisBackend(ABC):
    """Pluggable ephemeris provider (Core Engine only)."""

    @abstractmethod
    def sun_position(self, t: float) -> BodyPosition:
        """Apparent geocentric Sun (ecliptic J2000)."""

    @abstractmethod
    def moon_position(self, t: float) -> BodyPosition:
        """Apparent geocentric Moon."""

    @abstractmethod
    def planet_position(self, planet: str, t: float) -> BodyPosition:
        """Heliocentric planet position (ecliptic J2000)."""

    @abstractmethod
    def earth_heliocentric(self, t: float) -> BodyPosition:
        """Earth heliocentric ecliptic J2000."""
