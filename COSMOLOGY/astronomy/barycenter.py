"""Solar System barycenter — backward-compatible re-exports (Phase 10)."""

from __future__ import annotations

from typing import Any, Dict, Optional

from COSMOLOGY.astronomy.solar_system_barycenter import (
    SolarSystemBarycenterState,
    compute_solar_system_barycenter,
    compute_ssb_at_time,
    heliocentric_to_barycentric,
    ssb_diagnostics_dict,
    sun_barycentric_state,
)
from COSMOLOGY.utils.frames import ReferenceCenter, StateVectorOrigin
from COSMOLOGY.utils.vectors import Vector3

# Legacy alias for code expecting BarycenterState name
BarycenterState = SolarSystemBarycenterState


def approximate_ssb_offset_au(
    planet_positions: Dict[str, Vector3],
    planet_velocities: Dict[str, Vector3] | None = None,
) -> SolarSystemBarycenterState:
    """Mass-weighted SSB from heliocentric positions (registry masses)."""
    vels = planet_velocities or {k: Vector3(0.0, 0.0, 0.0) for k in planet_positions}
    return compute_solar_system_barycenter(planet_positions, vels)


def sun_offset_from_ssb_au(ssb_offset: Vector3) -> Vector3:
    """Sun position relative to SSB (negation of SSB offset from Sun)."""
    return -ssb_offset


def barycenter_diagnostics(
    planet_positions: Dict[str, Vector3],
    *,
    planet_velocities: Dict[str, Vector3] | None = None,
    origin: StateVectorOrigin = StateVectorOrigin.SUN,
) -> dict[str, Any]:
    """SSB diagnostics for Observatory layer (does not alter ephemeris)."""
    ssb = approximate_ssb_offset_au(planet_positions, planet_velocities)
    diag = ssb_diagnostics_dict(ssb)
    diag["requested_origin"] = origin.value
    diag["supported_origins"] = [o.value for o in StateVectorOrigin]
    diag["note"] = (
        "Mass-weighted SSB from VSOP87B heliocentric states "
        "(Phase 10 barycentric foundation)"
    )
    diag["distance_ssb_offset_au"] = ssb.distance_from_sun_au
    # Legacy nested keys
    sun_rel = sun_offset_from_ssb_au(ssb.barycenter_position_au)
    diag["sun_offset_from_barycenter_au"] = sun_rel.as_dict()
    diag["distance_sun_to_barycenter_au"] = sun_rel.magnitude()
    return diag


def reorigin_vector(
    position: Vector3,
    velocity: Optional[Vector3],
    from_origin: StateVectorOrigin,
    to_origin: StateVectorOrigin,
    *,
    earth_heliocentric: Optional[Vector3] = None,
    ssb_offset: Optional[Vector3] = None,
) -> tuple[Vector3, Optional[Vector3]]:
    """Translate state between SUN, EARTH, and SOLAR_SYSTEM_BARYCENTER origins."""
    if from_origin == to_origin:
        return position, velocity

    if ssb_offset is None:
        ssb_offset = Vector3(0.0, 0.0, 0.0)

    delta = Vector3(0.0, 0.0, 0.0)
    if from_origin == StateVectorOrigin.SUN and to_origin == StateVectorOrigin.SOLAR_SYSTEM_BARYCENTER:
        delta = -ssb_offset
    elif from_origin == StateVectorOrigin.SOLAR_SYSTEM_BARYCENTER and to_origin == StateVectorOrigin.SUN:
        delta = ssb_offset
    elif earth_heliocentric is not None:
        if from_origin == StateVectorOrigin.SUN and to_origin == StateVectorOrigin.EARTH:
            delta = earth_heliocentric
        elif from_origin == StateVectorOrigin.EARTH and to_origin == StateVectorOrigin.SUN:
            delta = -earth_heliocentric

    new_pos = position + delta
    return new_pos, velocity
