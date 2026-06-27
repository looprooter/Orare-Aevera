"""First-class state vectors — vectors primary, coordinates derived."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from COSMOLOGY.utils.frames import CoordinateFrame, ReferenceCenter
from COSMOLOGY.utils.vectors import Vector3, cartesian_to_ra_dec, cartesian_to_spherical


@dataclass(frozen=True)
class StateVector:
    """Cartesian state with explicit origin and frame."""

    name: str
    position_au: Vector3
    velocity_au_per_day: Optional[Vector3]
    origin: ReferenceCenter
    frame: CoordinateFrame
    source: str
    epoch_label: str
    distance_from_ssb_au: Optional[float] = None
    distance_from_ssb_km: Optional[float] = None

    @property
    def distance_au(self) -> float:
        return self.position_au.magnitude()

    def ecliptic_lon_lat_deg(self) -> tuple[float, float]:
        lon, lat, _ = cartesian_to_spherical(self.position_au)
        from COSMOLOGY.utils.math import normalize_degrees, rad_to_deg

        return normalize_degrees(rad_to_deg(lon)), rad_to_deg(lat)

    def ra_dec_deg(self, obliquity_rad: float) -> tuple[float, float]:
        from COSMOLOGY.utils.vectors import ecliptic_to_equatorial

        eq = ecliptic_to_equatorial(self.position_au, obliquity_rad)
        return cartesian_to_ra_dec(eq)

    def as_dict(self) -> dict:
        out = {
            "name": self.name,
            "origin": self.origin.value,
            "frame": self.frame.value,
            "source": self.source,
            "epoch_label": self.epoch_label,
            "position_au": self.position_au.as_dict(),
            "distance_au": self.distance_au,
        }
        if self.velocity_au_per_day is not None:
            out["velocity_au_per_day"] = self.velocity_au_per_day.as_dict()
        if self.distance_from_ssb_au is not None:
            out["distance_from_ssb_au"] = self.distance_from_ssb_au
        if self.distance_from_ssb_km is not None:
            out["distance_from_ssb_km"] = self.distance_from_ssb_km
        return out


@dataclass(frozen=True)
class EarthReferenceStates:
    """Heliocentric Earth geocenter (authoritative) and EMB (additive Phase 12)."""

    geocenter: StateVector
    emb: StateVector
    frame: CoordinateFrame
    source: str
    epoch_label: str
    emb_offset_km: float
    mass_ratio_mu: float

    def as_dict(self) -> dict:
        return {
            "frame": self.frame.value,
            "source": self.source,
            "epoch_label": self.epoch_label,
            "emb_offset_km": self.emb_offset_km,
            "mass_ratio_mu": self.mass_ratio_mu,
            "geocenter": self.geocenter.as_dict(),
            "emb": self.emb.as_dict(),
        }


@dataclass(frozen=True)
class BodyReferenceStates:
    """Heliocentric and barycentric views of one body at the same epoch."""

    name: str
    heliocentric: StateVector
    barycentric: StateVector
    frame: CoordinateFrame
    source: str
    epoch_label: str

    def as_dict(self) -> dict:
        return {
            "name": self.name,
            "frame": self.frame.value,
            "source": self.source,
            "epoch_label": self.epoch_label,
            "heliocentric": self.heliocentric.as_dict(),
            "barycentric": self.barycentric.as_dict(),
        }
