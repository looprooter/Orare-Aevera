"""Expanded CosmicState for V2."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict

from COSMOLOGY.ephemeris.base import BodyPosition
from COSMOLOGY.orientation.precession import PrecessionAngles
from COSMOLOGY.time.scales import TimeScales


@dataclass(frozen=True)
class EarthOrientation:
    precession_rad: float
    nutation_longitude_deg: float
    nutation_obliquity_deg: float
    obliquity_mean_deg: float
    obliquity_true_deg: float
    precession_angles: PrecessionAngles


@dataclass(frozen=True)
class CosmicState:
    t: float
    time: TimeScales
    sun: BodyPosition
    moon: BodyPosition
    planets: Dict[str, BodyPosition]
    earth: BodyPosition
    lunar_phase_deg: float
    lunar_nodes: tuple[float, float]
    orientation: EarthOrientation
    julian_date: float

    @property
    def sun_longitude(self) -> float:
        return self.sun.ecliptic_longitude_deg

    @property
    def moon_longitude(self) -> float:
        return self.moon.ecliptic_longitude_deg
