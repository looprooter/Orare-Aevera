"""Coordinate frame and ephemeris source identifiers (Core Engine metadata)."""

from __future__ import annotations

from enum import Enum


class CoordinateFrame(str, Enum):
    ICRF = "ICRF"
    J2000 = "J2000"
    ECLIPTIC_J2000 = "ECLIPTIC_J2000"
    ECLIPTIC_OF_DATE = "ECLIPTIC_OF_DATE"
    MEAN_ECLIPTIC_OF_DATE = "MEAN_ECLIPTIC_OF_DATE"
    TRUE_ECLIPTIC_OF_DATE = "TRUE_ECLIPTIC_OF_DATE"
    TRUE_EQUATOR_OF_DATE = "TRUE_EQUATOR_OF_DATE"
    MEAN_EQUATOR_OF_DATE = "MEAN_EQUATOR_OF_DATE"


class EphemerisSource(str, Enum):
    VSOP87 = "VSOP87"
    VSOP87B_FULL = "VSOP87B_FULL"
    ELP2000 = "ELP2000"
    ELP2000_FULL = "ELP2000_FULL"
    MEEUS_CH47 = "MEEUS_CH47"
    MEEUS_LUNAR = "MEEUS_LUNAR"
    IAU2006_PRECESSION = "IAU2006_PRECESSION"
    IAU2000B_NUTATION = "IAU2000B_NUTATION"
    KEPLER_FALLBACK = "KEPLER_FALLBACK"


class ReferenceCenter(str, Enum):
    GEOCENTRIC = "geocentric"
    HELIOCENTRIC = "heliocentric"
    BARYCENTRIC = "barycentric"


class StateVectorOrigin(str, Enum):
    """Explicit state-vector origin for archives and diagnostics."""

    SUN = "SUN"
    EARTH = "EARTH"
    SOLAR_SYSTEM_BARYCENTER = "SOLAR_SYSTEM_BARYCENTER"
