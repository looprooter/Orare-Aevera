"""Kepler fallback backend — V1-class approximations for validation."""

from __future__ import annotations

import math

from COSMOLOGY.astronomy.lunar import lunar_position_enhanced
from COSMOLOGY.astronomy.solar import solar_longitude_kepler
from COSMOLOGY.ephemeris.base import BodyPosition, EphemerisBackend
from COSMOLOGY.ephemeris.vsop87 import VSOP87Backend
from COSMOLOGY.orientation.obliquity import mean_obliquity_deg
from COSMOLOGY.time.julian_date import julian_date
from COSMOLOGY.utils.constants import (
    EARTH_ECCENTRICITY,
    EARTH_LONGITUDE_PERIHELION_J2000_DEG,
    EARTH_MEAN_ANOMALY_J2000_DEG,
    EARTH_ORBITAL_PERIOD_DAYS,
    PLANETS,
    SECONDS_PER_DAY,
)
from COSMOLOGY.utils.math import (
    deg_to_rad,
    normalize_degrees,
    rad_to_deg,
    solve_kepler,
    true_anomaly_from_eccentric,
)
from COSMOLOGY.astronomy.geometry import ecliptic_to_ra_dec
from COSMOLOGY.utils.vectors import Vector3, spherical_to_cartesian

# Mean orbital elements at J2000 (fallback)
_PLANET_MEAN: dict[str, tuple[float, float, float]] = {
    "mercury": (252.250906, 7.005, 0.387098),
    "venus": (181.979801, 3.395, 0.723330),
    "mars": (355.433, 1.850, 1.523688),
    "jupiter": (34.351519, 1.303, 5.20260),
    "saturn": (50.077444, 2.489, 9.55475),
    "uranus": (314.055005, 0.773, 19.21814),
    "neptune": (304.348665, 1.770, 30.11039),
}


def _earth_kepler_state(t: float) -> tuple[float, float, float]:
    days = t / SECONDS_PER_DAY
    n = 360.0 / EARTH_ORBITAL_PERIOD_DAYS
    m_deg = normalize_degrees(EARTH_MEAN_ANOMALY_J2000_DEG + n * days)
    m_rad = deg_to_rad(m_deg)
    e_rad = solve_kepler(m_rad, EARTH_ECCENTRICITY)
    nu_rad = true_anomaly_from_eccentric(e_rad, EARTH_ECCENTRICITY)
    lon = normalize_degrees(
        EARTH_LONGITUDE_PERIHELION_J2000_DEG + rad_to_deg(nu_rad)
    )
    return lon, 0.0, 1.0


_NON_PRODUCTION_PLANET_MSG = (
    "KeplerFallbackBackend is not a production planetary pipeline; use VSOP87Backend."
)


class KeplerFallbackBackend(EphemerisBackend):
    """Low-precision Kepler/Meeus backend — Sun/Moon only; not for planets."""

    def __init__(self) -> None:
        self._vsop = VSOP87Backend()

    def compute_planet_state(self, body: str, t: float):
        raise RuntimeError(_NON_PRODUCTION_PLANET_MSG)

    def earth_heliocentric(self, t: float) -> BodyPosition:
        raise RuntimeError(_NON_PRODUCTION_PLANET_MSG)

    def _earth_kepler_body(self, t: float) -> BodyPosition:
        lon_deg, lat_deg, dist = _earth_kepler_state(t)
        pos = spherical_to_cartesian(deg_to_rad(lon_deg), deg_to_rad(lat_deg), dist)
        eps = math.radians(mean_obliquity_deg(t))
        ra, dec = ecliptic_to_ra_dec(pos, eps)
        return BodyPosition(
            name="earth",
            ecliptic_longitude_deg=lon_deg,
            ecliptic_latitude_deg=lat_deg,
            distance_au=dist,
            position_au=pos,
            ra_deg=ra,
            dec_deg=dec,
        )

    def sun_position(self, t: float) -> BodyPosition:
        lon = solar_longitude_kepler(t)
        lat = 0.0
        dist = 1.0
        pos = spherical_to_cartesian(deg_to_rad(lon), 0.0, dist)
        eps = math.radians(mean_obliquity_deg(t))
        ra, dec = ecliptic_to_ra_dec(pos, eps)
        return BodyPosition(
            name="sun",
            ecliptic_longitude_deg=lon,
            ecliptic_latitude_deg=lat,
            distance_au=dist,
            position_au=pos,
            ra_deg=ra,
            dec_deg=dec,
        )

    def moon_position(self, t: float) -> BodyPosition:
        return lunar_position_enhanced(t, sun_backend=self)

    def planet_position(self, planet: str, t: float) -> BodyPosition:
        raise RuntimeError(_NON_PRODUCTION_PLANET_MSG)
