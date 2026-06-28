"""Geocentric planet apparent state from unified heliocentric pipeline (Observatory only)."""

from __future__ import annotations

import math

from COSMOLOGY.astronomy.geometry import ecliptic_to_ra_dec
from COSMOLOGY.core.engine import CosmicEngine
from COSMOLOGY.ephemeris.base import BodyPosition
from COSMOLOGY.orientation.obliquity import mean_obliquity_deg
from COSMOLOGY.utils.frames import CoordinateFrame, EphemerisSource, ReferenceCenter
from COSMOLOGY.utils.math import normalize_degrees, rad_to_deg
from COSMOLOGY.utils.vectors import cartesian_to_spherical


def geocentric_planet_apparent(
    engine: CosmicEngine, body: str, t: float
) -> BodyPosition:
    """
    Geometric geocentric ecliptic J2000 for validation vs Horizons OBSERVER exports.

    Uses the same heliocentric pipeline as the Core Engine (no separate ephemeris).
    """
    planet = engine.compute_planet_state(body, t)
    earth = engine.compute_planet_state("earth", t)
    pos = planet.position_au - earth.position_au
    lon, lat, dist = cartesian_to_spherical(pos)
    lon_deg = normalize_degrees(rad_to_deg(lon))
    lat_deg = rad_to_deg(lat)
    eps = math.radians(mean_obliquity_deg(t))
    ra, dec = ecliptic_to_ra_dec(pos, eps)
    return BodyPosition(
        name=body.lower(),
        ecliptic_longitude_deg=lon_deg,
        ecliptic_latitude_deg=lat_deg,
        distance_au=dist,
        position_au=pos,
        ra_deg=ra,
        dec_deg=dec,
        frame=CoordinateFrame.ECLIPTIC_J2000,
        center=ReferenceCenter.GEOCENTRIC,
        ephemeris_source=EphemerisSource.VSOP87B_FULL,
    )
