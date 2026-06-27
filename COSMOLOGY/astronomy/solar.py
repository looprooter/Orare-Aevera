"""Solar apparent longitude with backend abstraction."""

from __future__ import annotations

from COSMOLOGY.ephemeris.base import EphemerisBackend
from COSMOLOGY.orientation.nutation import nutation_longitude
from COSMOLOGY.utils.math import normalize_degrees


def solar_longitude(t: float, backend: EphemerisBackend) -> float:
    """
    Apparent geocentric ecliptic longitude (degrees) via ephemeris backend.

    Includes nutation; aberration applied inside VSOP87 sun_position.
    """
    sun = backend.sun_position(t)
    nut = nutation_longitude(t)
    return normalize_degrees(sun.ecliptic_longitude_deg + nut)


def solar_longitude_kepler(t: float) -> float:
    """Kepler/Meeus solar longitude for fallback backend."""
    import math

    from COSMOLOGY.time.julian_date import julian_century, julian_date

    T = julian_century(julian_date(t))
    l0 = 280.46646 + 36000.76983 * T + 0.0003032 * T * T
    m = 357.52911 + 35999.05029 * T - 0.0001537 * T * T
    m_rad = math.radians(m)
    c = (
        (1.914602 - 0.004817 * T) * math.sin(m_rad)
        + 0.019993 * math.sin(2 * m_rad)
        + 0.000289 * math.sin(3 * m_rad)
    )
    omega = 125.04 - 1934.136 * T
    aberration = -0.00569 - 0.00478 * math.sin(math.radians(omega))
    return normalize_degrees(l0 + c + aberration + nutation_longitude(t))
