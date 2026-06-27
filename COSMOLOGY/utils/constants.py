"""Physical constants and epoch anchors."""

from __future__ import annotations

from datetime import datetime, timezone

# ── J2000 mathematical origin (TT) ─────────────────────────────────────────
# All VSOP87 / IAU precession-nutation series are evaluated relative to J2000.0 TT.
J2000_JD: float = 2451545.0
J2000_TT_LABEL: str = "2000-01-01 12:00:00 TT"

# ── Mayan Epoch (calendrical / symbolic anchor, t = 0) ─────────────────────
# Symbolic foundation of Cosmology_v1. NOT the mathematical origin for ephemeris series.
MAYAN_EPOCH: datetime = datetime(2012, 12, 21, 11, 11, 37, tzinfo=timezone.utc)

# ── December 2012 winter solstice (published JPL Horizons reference) ─────────
# Sun apparent ecliptic longitude = 270° at this instant (DE430/441 interpolation).
# Source: JPL Horizons geocentric ecliptic-of-date, survival.org.au / NASA Horizons.
WINTER_SOLSTICE_2012_UTC: datetime = datetime(
    2012, 12, 21, 11, 11, 37, 627000, tzinfo=timezone.utc
)

SECONDS_PER_DAY: float = 86400.0
VSOP_TJY: float = 365250.0  # VSOP87: Julian millennia since J2000

# TT − TAI (constant; leap seconds applied only at UTC boundary)
TT_MINUS_TAI_SECONDS: float = 32.184

_UNIX_EPOCH_JD: float = 2440587.5
_UNIX_EPOCH: datetime = datetime(1970, 1, 1, 0, 0, 0, tzinfo=timezone.utc)

# Speed of light / AU per day for light-time hooks (approx)
C_AU_PER_DAY: float = 173.144632674489

# Earth fallback Kepler elements (J2000)
EARTH_ECCENTRICITY: float = 0.01671123
EARTH_ORBITAL_PERIOD_DAYS: float = 365.256363004
EARTH_MEAN_ANOMALY_J2000_DEG: float = 357.5291092
EARTH_LONGITUDE_PERIHELION_J2000_DEG: float = 102.9376819

PLANETS: tuple[str, ...] = (
    "mercury",
    "venus",
    "mars",
    "jupiter",
    "saturn",
    "uranus",
    "neptune",
)

OUTER_BODIES: tuple[str, ...] = ("uranus", "neptune", "pluto")


def _jd_from_utc_datetime(dt: datetime) -> float:
    delta_days = (dt - _UNIX_EPOCH).total_seconds() / SECONDS_PER_DAY
    return _UNIX_EPOCH_JD + delta_days


JD_EPOCH: float = _jd_from_utc_datetime(MAYAN_EPOCH)
J2000_JD_TT: float = J2000_JD
