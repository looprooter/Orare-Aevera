"""Canonical VSOP87B planetary state pipeline (Phase 7.1).

Every major planet and Earth MUST use this module for heliocentric state.
No L-only shortcuts, no R=1 AU placeholders, no implicit B=0.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable, Sequence

from COSMOLOGY.ephemeris.planet_velocity import (
    VELOCITY_DT_SECONDS,
    VELOCITY_METHOD,
    VELOCITY_PROVENANCE,
    velocity_au_per_day,
)
from COSMOLOGY.ephemeris.vsop87_data import (
    EARTH_B0,
    EARTH_L0,
    EARTH_L1,
    EARTH_L2,
    EARTH_R0,
    EARTH_R1,
)
from COSMOLOGY.ephemeris.vsop87_series_index import (
    IMPLEMENTATION_LEVEL,
    PLANET_B_SERIES,
    PLANET_L_SERIES,
    PLANET_R_SERIES,
)
from COSMOLOGY.astronomy.geometry import ecliptic_to_ra_dec
from COSMOLOGY.orientation.obliquity import mean_obliquity_deg
from COSMOLOGY.time.julian_date import julian_date, vsop87_tau
from COSMOLOGY.utils.constants import PLANETS
from COSMOLOGY.utils.frames import CoordinateFrame, ReferenceCenter
from COSMOLOGY.utils.math import normalize_degrees, rad_to_deg
from COSMOLOGY.utils.vectors import Vector3, spherical_to_cartesian

VSOP_SCALE = 1e-8
SOURCE_TAG = "VSOP87B_FULL"
SOURCE_LEVEL = IMPLEMENTATION_LEVEL

EARTH_MEAN_L: tuple[float, float] = (1.75347045953, 6283.0758499914)
EARTH_L0_CONSTANT: float = 175347046.0

CANONICAL_PLANET_BODIES: tuple[str, ...] = PLANETS + ("earth",)


def _sum_terms(tau: float, terms: Sequence[tuple[float, float, float]]) -> float:
    return sum(a * math.cos(b + c * tau) for a, b, c in terms)


def _eval_series(
    tau: float,
    level_terms: Sequence[Sequence[tuple[float, float, float]]],
) -> float:
    total = 0.0
    p = 1.0
    for terms in level_terms:
        total += _sum_terms(tau, terms) * p
        p *= tau
    return total * VSOP_SCALE


def _eval_series_physical(
    tau: float,
    level_terms: Sequence[Sequence[tuple[float, float, float]]],
) -> float:
    total = 0.0
    p = 1.0
    for terms in level_terms:
        total += _sum_terms(tau, terms) * p
        p *= tau
    return total


def evaluate_vsop87b_lbr(body: str, t: float) -> tuple[float, float, float]:
    """Full VSOP87B L, B, R (rad, rad, AU) for body at atomic time t."""
    key = body.lower()
    if key not in CANONICAL_PLANET_BODIES:
        raise ValueError(f"Not a canonical pipeline body: {body}")
    tau = vsop87_tau(julian_date(t))
    if key == "earth":
        l0, l1 = EARTH_MEAN_L
        lon = l0 + l1 * tau
        lon += _eval_series(tau, [EARTH_L0, EARTH_L1, EARTH_L2]) - EARTH_L0_CONSTANT * VSOP_SCALE
        lat = _eval_series(tau, [EARTH_B0])
        dist = _eval_series(tau, [EARTH_R0, EARTH_R1])
        return lon % (2.0 * math.pi), lat, dist
    lon = _eval_series_physical(tau, PLANET_L_SERIES[key])
    lon %= 2.0 * math.pi
    lat = _eval_series_physical(tau, PLANET_B_SERIES[key])
    dist = _eval_series_physical(tau, PLANET_R_SERIES[key])
    return lon, lat, dist


def position_from_lbr(
    body: str,
    lon: float,
    lat: float,
    dist: float,
    t: float,
) -> tuple[Vector3, float, float, float, float, float]:
    """Cartesian heliocentric J2000 ecliptic from full spherical state."""
    pos = spherical_to_cartesian(lon, lat, dist)
    eps = math.radians(mean_obliquity_deg(t))
    ra, dec = ecliptic_to_ra_dec(pos, eps)
    lon_deg = normalize_degrees(rad_to_deg(lon))
    lat_deg = rad_to_deg(lat)
    return pos, lon_deg, lat_deg, dist, ra, dec


@dataclass(frozen=True)
class PlanetState:
    """Uniform heliocentric planetary state (production)."""

    name: str
    position_au: Vector3
    velocity_au_per_day: Vector3
    heliocentric: bool
    frame: CoordinateFrame
    source: str
    ecliptic_longitude_deg: float
    ecliptic_latitude_deg: float
    distance_au: float
    ra_deg: float
    dec_deg: float

    def to_body_position(self):
        from COSMOLOGY.ephemeris.base import BodyPosition
        from COSMOLOGY.utils.frames import EphemerisSource

        return BodyPosition(
            name=self.name,
            ecliptic_longitude_deg=self.ecliptic_longitude_deg,
            ecliptic_latitude_deg=self.ecliptic_latitude_deg,
            distance_au=self.distance_au,
            position_au=self.position_au,
            velocity_au_per_day=self.velocity_au_per_day,
            ra_deg=self.ra_deg,
            dec_deg=self.dec_deg,
            frame=self.frame,
            center=ReferenceCenter.HELIOCENTRIC,
            ephemeris_source=EphemerisSource.VSOP87B_FULL,
        )


def _position_only(body: str, t: float) -> PlanetState:
    lon, lat, dist = evaluate_vsop87b_lbr(body, t)
    pos, lon_deg, lat_deg, dist_au, ra, dec = position_from_lbr(body, lon, lat, dist, t)
    zero = Vector3(0.0, 0.0, 0.0)
    return PlanetState(
        name=body.lower(),
        position_au=pos,
        velocity_au_per_day=zero,
        heliocentric=True,
        frame=CoordinateFrame.ECLIPTIC_J2000,
        source=SOURCE_TAG,
        ecliptic_longitude_deg=lon_deg,
        ecliptic_latitude_deg=lat_deg,
        distance_au=dist_au,
        ra_deg=ra,
        dec_deg=dec,
    )


def compute_vsop87b_planet_state(body: str, t: float) -> PlanetState:
    """
    Canonical pipeline: L/B/R → Cartesian (AU) → central FD velocity (AU/day).
    """
    key = body.lower()
    if key not in CANONICAL_PLANET_BODIES:
        raise ValueError(f"Not a canonical pipeline body: {body}")

    def position_fn(tt: float) -> PlanetState:
        return _position_only(key, tt)

    base = position_fn(t)

    def _fd_position_fn(tt: float):
        st = position_fn(tt)
        from COSMOLOGY.ephemeris.base import BodyPosition
        from COSMOLOGY.utils.frames import EphemerisSource

        return BodyPosition(
            name=st.name,
            ecliptic_longitude_deg=st.ecliptic_longitude_deg,
            ecliptic_latitude_deg=st.ecliptic_latitude_deg,
            distance_au=st.distance_au,
            position_au=st.position_au,
            frame=st.frame,
            center=ReferenceCenter.HELIOCENTRIC,
            ephemeris_source=EphemerisSource.VSOP87B_FULL,
        )

    vel = velocity_au_per_day(None, t, _fd_position_fn)
    return PlanetState(
        name=base.name,
        position_au=base.position_au,
        velocity_au_per_day=vel,
        heliocentric=True,
        frame=CoordinateFrame.ECLIPTIC_J2000,
        source=SOURCE_TAG,
        ecliptic_longitude_deg=base.ecliptic_longitude_deg,
        ecliptic_latitude_deg=base.ecliptic_latitude_deg,
        distance_au=base.distance_au,
        ra_deg=base.ra_deg,
        dec_deg=base.dec_deg,
    )


def pipeline_provenance() -> dict:
    return {
        "source": SOURCE_TAG,
        "implementation_level": SOURCE_LEVEL,
        "steps": ["VSOP87B_LBR", "cartesian_AU", "velocity_finite_difference"],
        "velocity": {
            **VELOCITY_PROVENANCE,
            "units": "AU/day",
        },
    }
