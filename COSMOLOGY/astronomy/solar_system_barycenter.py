"""Solar System Barycenter (SSB) — Phase 10 foundation layer.

Computes mass-weighted barycenter offset from the Sun in the heliocentric frame.
Heliocentric production ephemeris is unchanged; barycentric states are derived.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Mapping, Optional

from COSMOLOGY.astronomy.meeus_ch47_tables import KM_PER_AU
from COSMOLOGY.core.state_vector import BodyReferenceStates, StateVector
from COSMOLOGY.reference.planetary_masses import (
    BARYCENTER_BODIES,
    PLANETARY_MASS_RATIO,
    TOTAL_PLANETARY_MASS_RATIO,
)
from COSMOLOGY.utils.frames import CoordinateFrame, ReferenceCenter
from COSMOLOGY.utils.vectors import Vector3

if TYPE_CHECKING:
    from COSMOLOGY.core.engine import CosmicEngine

SOURCE_TAG = "VSOP87B_SSB_MASS_WEIGHTED"


@dataclass(frozen=True)
class SolarSystemBarycenterState:
    """SSB kinematics in heliocentric J2000 ecliptic (Sun at origin)."""

    barycenter_position_au: Vector3
    barycenter_velocity_au_per_day: Vector3
    distance_from_sun_au: float
    distance_from_sun_km: float
    total_mass_ratio: float
    body_contributions_pct: dict[str, float]
    planetary_mass_contributions_pct: dict[str, float]
    frame: CoordinateFrame
    source: str

    @property
    def offset_from_sun_au(self) -> Vector3:
        """Alias: SSB position relative to Sun (heliocentric)."""
        return self.barycenter_position_au


def _mass_weighted_vector(
    vectors: Mapping[str, Vector3],
    masses: Mapping[str, float],
    *,
    include_solar_mass: bool = True,
) -> tuple[Vector3, float, dict[str, float]]:
    total_m = 1.0 if include_solar_mass else 0.0
    sx = sy = sz = 0.0
    contributions: dict[str, float] = {}
    for name, mass in masses.items():
        if name not in vectors:
            continue
        p = vectors[name]
        total_m += mass
        sx += mass * p.x
        sy += mass * p.y
        sz += mass * p.z
        contributions[name] = mass
    if total_m < 1e-30:
        zero = Vector3(0.0, 0.0, 0.0)
        return zero, 0.0, {}, {}
    result = Vector3(sx / total_m, sy / total_m, sz / total_m)
    pct = {k: 100.0 * v / total_m for k, v in contributions.items()}
    planetary_m = sum(contributions.values())
    planetary_pct = (
        {k: 100.0 * v / planetary_m for k, v in contributions.items()}
        if planetary_m > 0
        else {}
    )
    return result, total_m, pct, planetary_pct


def compute_solar_system_barycenter(
    positions_au: Mapping[str, Vector3],
    velocities_au_per_day: Mapping[str, Vector3],
    *,
    masses: Mapping[str, float] | None = None,
) -> SolarSystemBarycenterState:
    """
    Mass-weighted SSB offset from the Sun (heliocentric frame).

    Sun mass M☉ at origin; planetary masses μ_i = M_i/M☉:

    r_ssb = Σ(μ_i r_i) / (1 + Σ μ_i)
    v_ssb = Σ(μ_i v_i) / (1 + Σ μ_i)
    """
    m = masses or PLANETARY_MASS_RATIO
    pos, total_m, pct, planetary_pct = _mass_weighted_vector(positions_au, m)
    vel, _, _, _ = _mass_weighted_vector(velocities_au_per_day, m)
    dist_au = pos.magnitude()
    return SolarSystemBarycenterState(
        barycenter_position_au=pos,
        barycenter_velocity_au_per_day=vel,
        distance_from_sun_au=dist_au,
        distance_from_sun_km=dist_au * KM_PER_AU,
        total_mass_ratio=total_m,
        body_contributions_pct=pct,
        planetary_mass_contributions_pct=planetary_pct,
        frame=CoordinateFrame.ECLIPTIC_J2000,
        source=SOURCE_TAG,
    )


def sun_barycentric_state(ssb: SolarSystemBarycenterState) -> StateVector:
    """Sun position/velocity relative to SSB (negation of SSB offset in helio frame)."""
    pos = -ssb.barycenter_position_au
    vel = -ssb.barycenter_velocity_au_per_day
    dist_au = pos.magnitude()
    return StateVector(
        name="sun",
        position_au=pos,
        velocity_au_per_day=vel,
        origin=ReferenceCenter.BARYCENTRIC,
        frame=ssb.frame,
        source=ssb.source,
        epoch_label="derived",
        distance_from_ssb_au=dist_au,
        distance_from_ssb_km=dist_au * KM_PER_AU,
    )


def heliocentric_to_barycentric(
    position_au: Vector3,
    velocity_au_per_day: Vector3 | None,
    ssb: SolarSystemBarycenterState,
) -> tuple[Vector3, Vector3 | None]:
    """Translate heliocentric state to SSB-centered coordinates."""
    pos = position_au - ssb.barycenter_position_au
    vel = None
    if velocity_au_per_day is not None:
        vel = velocity_au_per_day - ssb.barycenter_velocity_au_per_day
    return pos, vel


def collect_barycenter_inputs(
    engine: CosmicEngine,
    t: float,
) -> tuple[dict[str, Vector3], dict[str, Vector3]]:
    positions: dict[str, Vector3] = {}
    velocities: dict[str, Vector3] = {}
    for body in BARYCENTER_BODIES:
        st = engine.compute_planet_state(body, t)
        positions[body] = st.position_au
        velocities[body] = st.velocity_au_per_day
    return positions, velocities


def compute_ssb_at_time(engine: CosmicEngine, t: float) -> SolarSystemBarycenterState:
    positions, velocities = collect_barycenter_inputs(engine, t)
    return compute_solar_system_barycenter(positions, velocities)


def compute_body_reference_states(
    engine: CosmicEngine,
    body: str,
    t: float,
    *,
    epoch_label: str = "",
) -> BodyReferenceStates:
    """Heliocentric and barycentric views for one canonical body."""
    key = body.lower()
    planet = engine.compute_planet_state(key, t)
    ssb = compute_ssb_at_time(engine, t)
    return _build_body_reference_states(
        key,
        planet.position_au,
        planet.velocity_au_per_day,
        ssb,
        frame=planet.frame,
        source=planet.source,
        epoch_label=epoch_label or f"t={t}",
    )


def _build_body_reference_states(
    name: str,
    heliocentric_position_au: Vector3,
    heliocentric_velocity_au_per_day: Vector3 | None,
    ssb: SolarSystemBarycenterState,
    *,
    frame: CoordinateFrame,
    source: str,
    epoch_label: str,
) -> BodyReferenceStates:
    helio = StateVector(
        name=name,
        position_au=heliocentric_position_au,
        velocity_au_per_day=heliocentric_velocity_au_per_day,
        origin=ReferenceCenter.HELIOCENTRIC,
        frame=frame,
        source=source,
        epoch_label=epoch_label,
    )
    bary_pos, bary_vel = heliocentric_to_barycentric(
        heliocentric_position_au,
        heliocentric_velocity_au_per_day,
        ssb,
    )
    dist_au = bary_pos.magnitude()
    bary = StateVector(
        name=name,
        position_au=bary_pos,
        velocity_au_per_day=bary_vel,
        origin=ReferenceCenter.BARYCENTRIC,
        frame=frame,
        source=ssb.source,
        epoch_label=epoch_label,
        distance_from_ssb_au=dist_au,
        distance_from_ssb_km=dist_au * KM_PER_AU,
    )
    return BodyReferenceStates(
        name=name,
        heliocentric=helio,
        barycentric=bary,
        frame=frame,
        source=source,
        epoch_label=epoch_label,
    )


def ssb_diagnostics_dict(ssb: SolarSystemBarycenterState) -> dict[str, Any]:
    sun = sun_barycentric_state(ssb)
    sorted_pct = sorted(
        ssb.planetary_mass_contributions_pct.items(),
        key=lambda kv: kv[1],
        reverse=True,
    )
    dominant = sorted_pct[0][0] if sorted_pct else None
    sun_vel = None
    if sun.velocity_au_per_day is not None:
        sun_vel = {
            "vx": sun.velocity_au_per_day.x,
            "vy": sun.velocity_au_per_day.y,
            "vz": sun.velocity_au_per_day.z,
        }
    return {
        "solar_system_barycenter_offset_au": ssb.barycenter_position_au.as_dict(),
        "solar_system_barycenter_velocity_au_per_day": {
            "vx": ssb.barycenter_velocity_au_per_day.x,
            "vy": ssb.barycenter_velocity_au_per_day.y,
            "vz": ssb.barycenter_velocity_au_per_day.z,
        },
        "distance_ssb_from_sun_au": ssb.distance_from_sun_au,
        "distance_ssb_from_sun_km": ssb.distance_from_sun_km,
        "sun_barycentric": {
            "position_au": sun.position_au.as_dict(),
            "velocity_au_per_day": sun_vel,
            "distance_from_ssb_au": sun.distance_from_ssb_au,
            "distance_from_ssb_km": sun.distance_from_ssb_km,
        },
        "body_mass_contributions_pct": dict(sorted_pct),
        "body_mass_contributions_of_system_pct": ssb.body_contributions_pct,
        "dominant_contributor": dominant,
        "total_planetary_mass_ratio": ssb.total_mass_ratio,
        "expected_total_mass_ratio": 1.0 + TOTAL_PLANETARY_MASS_RATIO,
        "frame": ssb.frame.value,
        "source": ssb.source,
    }


def barycenter_finite(ssb: SolarSystemBarycenterState) -> bool:
    for val in (
        ssb.barycenter_position_au.x,
        ssb.barycenter_position_au.y,
        ssb.barycenter_position_au.z,
        ssb.barycenter_velocity_au_per_day.x,
        ssb.barycenter_velocity_au_per_day.y,
        ssb.barycenter_velocity_au_per_day.z,
        ssb.distance_from_sun_au,
        ssb.total_mass_ratio,
    ):
        if not math.isfinite(val):
            return False
    if ssb.total_mass_ratio <= 0:
        return False
    return True
