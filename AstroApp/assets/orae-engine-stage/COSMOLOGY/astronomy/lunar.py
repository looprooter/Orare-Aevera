"""Geocentric lunar ephemeris — Meeus Ch. 47 (full tables) with ELP2000 backend hook."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING, Optional

from COSMOLOGY.astronomy.geometry import ecliptic_to_ra_dec
from COSMOLOGY.astronomy.meeus_ch47 import lunar_fundamentals, meeus_geocentric_moon
from COSMOLOGY.ephemeris.base import BodyPosition
from COSMOLOGY.orientation.obliquity import mean_obliquity_deg
from COSMOLOGY.time.j2000 import julian_century_tt
from COSMOLOGY.utils.frames import CoordinateFrame, EphemerisSource, ReferenceCenter
from COSMOLOGY.utils.math import normalize_degrees
from COSMOLOGY.utils.vectors import Vector3, spherical_to_cartesian

if TYPE_CHECKING:
    from COSMOLOGY.ephemeris.base import EphemerisBackend


def lunar_position_enhanced(
    t: float,
    sun_backend: Optional[EphemerisBackend] = None,
) -> BodyPosition:
    """Geocentric Moon via Meeus Ch. 47 (Tables 47.A/47.B, L' + periodic terms)."""
    T = julian_century_tt(t)
    lon_deg, lat_deg, dist = meeus_geocentric_moon(T)
    pos = spherical_to_cartesian(
        math.radians(lon_deg), math.radians(lat_deg), dist
    )
    eps = math.radians(mean_obliquity_deg(t))
    ra, dec = ecliptic_to_ra_dec(pos, eps)
    return BodyPosition(
        name="moon",
        ecliptic_longitude_deg=lon_deg,
        ecliptic_latitude_deg=lat_deg,
        distance_au=dist,
        position_au=pos,
        ra_deg=ra,
        dec_deg=dec,
        frame=CoordinateFrame.MEAN_ECLIPTIC_OF_DATE,
        center=ReferenceCenter.GEOCENTRIC,
        ephemeris_source=EphemerisSource.MEEUS_LUNAR,
    )


def lunar_phase_angle(t: float, sun_backend: EphemerisBackend) -> float:
    moon = lunar_position_enhanced(t, sun_backend)
    sun = sun_backend.sun_position(t)
    return normalize_degrees(moon.ecliptic_longitude_deg - sun.ecliptic_longitude_deg)


def lunar_nodes(t: float) -> tuple[float, float]:
    f = lunar_fundamentals(julian_century_tt(t))
    asc = f.ascending_node_deg
    return asc, normalize_degrees(asc + 180.0)


# Re-export for diagnostics
_fundamentals = lunar_fundamentals
