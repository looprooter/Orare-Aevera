"""Coordinate geometry, aberration, and light-time hooks."""

from __future__ import annotations

import math

from COSMOLOGY.time.julian_date import julian_century, julian_date
from COSMOLOGY.utils.constants import C_AU_PER_DAY
from COSMOLOGY.utils.math import normalize_degrees
from COSMOLOGY.utils.vectors import Vector3, cartesian_to_ra_dec, cartesian_to_spherical, ecliptic_to_equatorial


def ecliptic_to_ra_dec(position: Vector3, obliquity_rad: float) -> tuple[float, float]:
    equ = ecliptic_to_equatorial(position, obliquity_rad)
    return cartesian_to_ra_dec(equ)


def apply_light_time_correction(distance_au: float, _t: float) -> float:
    """First-order light-time distance scale (iterative hook for JPL DE)."""
    tau_days = distance_au / C_AU_PER_DAY
    return distance_au * (1.0 - tau_days * 1e-8)


def aberration_longitude_deg(t: float, _earth_pos: Vector3) -> float:
    """Annual aberration (Meeus); velocity hook via earth_pos reserved for JPL."""
    T = julian_century(julian_date(t))
    omega = 125.04 - 1934.136 * T
    return -0.00569 - 0.00478 * math.sin(math.radians(omega))
