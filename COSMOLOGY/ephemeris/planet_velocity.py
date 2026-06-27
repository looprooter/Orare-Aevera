"""Finite-difference velocity for VSOP87 bodies (Phase 7)."""

from __future__ import annotations

from COSMOLOGY.ephemeris.base import BodyPosition, EphemerisBackend
from COSMOLOGY.utils.vectors import Vector3

# Central difference step: 60 s — balances JPL comparison noise vs truncation error
VELOCITY_DT_SECONDS: float = 60.0
VELOCITY_METHOD = "central_finite_difference"
VELOCITY_PROVENANCE = {
    "method": VELOCITY_METHOD,
    "dt_seconds": VELOCITY_DT_SECONDS,
    "formula": "v = (r(t+dt) - r(t-dt)) / (2*dt) scaled to AU/day",
    "rationale": (
        "60 s step: small enough for smooth VSOP87 motion, large enough to avoid "
        "float cancellation at ~1e-5 AU scale. Analytical VSOP87 derivatives may replace later."
    ),
    "units": "AU/day",
}


def velocity_au_per_day(
    backend: EphemerisBackend,
    t: float,
    position_fn,
) -> Vector3:
    """Central finite-difference velocity from any position_fn(t) -> BodyPosition."""
    dt = VELOCITY_DT_SECONDS
    p_plus = position_fn(t + dt)
    p_minus = position_fn(t - dt)
    scale = 86400.0 / (2.0 * dt)
    return Vector3(
        (p_plus.position_au.x - p_minus.position_au.x) * scale,
        (p_plus.position_au.y - p_minus.position_au.y) * scale,
        (p_plus.position_au.z - p_minus.position_au.z) * scale,
    )


def attach_velocity(
    body: BodyPosition,
    backend: EphemerisBackend,
    t: float,
    position_fn,
) -> BodyPosition:
    vel = velocity_au_per_day(backend, t, position_fn)
    return BodyPosition(
        name=body.name,
        ecliptic_longitude_deg=body.ecliptic_longitude_deg,
        ecliptic_latitude_deg=body.ecliptic_latitude_deg,
        distance_au=body.distance_au,
        position_au=body.position_au,
        velocity_au_per_day=vel,
        ra_deg=body.ra_deg,
        dec_deg=body.dec_deg,
        frame=body.frame,
        center=body.center,
        ephemeris_source=body.ephemeris_source,
    )
