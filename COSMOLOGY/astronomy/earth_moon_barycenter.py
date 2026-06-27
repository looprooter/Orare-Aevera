"""Earth–Moon Barycenter (EMB) — Phase 12 additive foundation layer."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Optional

from COSMOLOGY.astronomy.meeus_ch47_tables import KM_PER_AU
from COSMOLOGY.core.state_vector import EarthReferenceStates, StateVector
from COSMOLOGY.ephemeris.planet_pipeline import PlanetState
from COSMOLOGY.reference.planetary_masses import PLANETARY_MASS_RATIO
from COSMOLOGY.utils.frames import CoordinateFrame, ReferenceCenter
from COSMOLOGY.utils.vectors import Vector3

if TYPE_CHECKING:
    from COSMOLOGY.core.engine import CosmicEngine

SOURCE_TAG = "EMB_MASS_WEIGHTED"

# M_moon / M_earth from JPL mass ratios (DE441 family)
_MOON_M_SUN = 1.52592493e-8
_EARTH_SYSTEM_M_SUN = PLANETARY_MASS_RATIO["earth"]
_EARTH_M_SUN = _EARTH_SYSTEM_M_SUN - _MOON_M_SUN
MOON_EARTH_MASS_RATIO: float = _MOON_M_SUN / _EARTH_M_SUN
EMB_OFFSET_FACTOR: float = MOON_EARTH_MASS_RATIO / (1.0 + MOON_EARTH_MASS_RATIO)


@dataclass(frozen=True)
class EmbState:
    """Heliocentric Earth–Moon barycenter kinematics."""

    position_au: Vector3
    velocity_au_per_day: Optional[Vector3]
    offset_from_geocenter_au: Vector3
    offset_from_geocenter_km: float
    mass_ratio_mu: float
    frame: CoordinateFrame
    source: str


def compute_emb(
    earth_geocenter_state: PlanetState | StateVector,
    moon_geocentric_state: StateVector | Vector3,
) -> EmbState:
    """
    Earth–Moon barycenter offset from Earth geocenter.

    μ = M_moon / M_earth
    r_emb = (μ * r_moon) / (1 + μ)  relative to Earth center (geocentric frame).

    Heliocentric EMB = r_earth_helio + r_emb_geocentric.
    """
    if isinstance(earth_geocenter_state, PlanetState):
        earth_pos = earth_geocenter_state.position_au
        earth_vel = earth_geocenter_state.velocity_au_per_day
        frame = earth_geocenter_state.frame
    else:
        earth_pos = earth_geocenter_state.position_au
        earth_vel = earth_geocenter_state.velocity_au_per_day
        frame = earth_geocenter_state.frame

    if isinstance(moon_geocentric_state, Vector3):
        moon_pos = moon_geocentric_state
        moon_vel: Optional[Vector3] = None
    else:
        moon_pos = moon_geocentric_state.position_au
        moon_vel = moon_geocentric_state.velocity_au_per_day

    offset = moon_pos.scale(EMB_OFFSET_FACTOR)
    emb_pos = earth_pos + offset
    emb_vel: Optional[Vector3] = None
    if earth_vel is not None and moon_vel is not None:
        emb_vel = earth_vel + moon_vel.scale(EMB_OFFSET_FACTOR)

    return EmbState(
        position_au=emb_pos,
        velocity_au_per_day=emb_vel,
        offset_from_geocenter_au=offset,
        offset_from_geocenter_km=offset.magnitude() * KM_PER_AU,
        mass_ratio_mu=MOON_EARTH_MASS_RATIO,
        frame=frame,
        source=SOURCE_TAG,
    )


def emb_to_state_vector(emb: EmbState, *, epoch_label: str = "") -> StateVector:
    return StateVector(
        name="earth_emb",
        position_au=emb.position_au,
        velocity_au_per_day=emb.velocity_au_per_day,
        origin=ReferenceCenter.HELIOCENTRIC,
        frame=emb.frame,
        source=emb.source,
        epoch_label=epoch_label,
    )


def compute_earth_reference_states(
    engine: CosmicEngine,
    t: float,
    *,
    epoch_label: str = "",
) -> EarthReferenceStates:
    """Geocenter (authoritative) and EMB (additive) heliocentric Earth references."""
    earth = engine.compute_planet_state("earth", t)
    moon_body = engine.backend.moon_position(t)
    moon_sv = StateVector(
        name="moon",
        position_au=moon_body.position_au,
        velocity_au_per_day=moon_body.velocity_au_per_day,
        origin=ReferenceCenter.GEOCENTRIC,
        frame=moon_body.frame,
        source=getattr(moon_body.ephemeris_source, "value", str(moon_body.ephemeris_source)),
        epoch_label=epoch_label or f"t={t}",
    )
    emb = compute_emb(earth, moon_sv)
    label = epoch_label or f"t={t}"
    geocenter = StateVector(
        name="earth",
        position_au=earth.position_au,
        velocity_au_per_day=earth.velocity_au_per_day,
        origin=ReferenceCenter.HELIOCENTRIC,
        frame=earth.frame,
        source=earth.source,
        epoch_label=label,
    )
    return EarthReferenceStates(
        geocenter=geocenter,
        emb=emb_to_state_vector(emb, epoch_label=label),
        frame=earth.frame,
        source=earth.source,
        epoch_label=label,
        emb_offset_km=emb.offset_from_geocenter_km,
        mass_ratio_mu=emb.mass_ratio_mu,
    )


def compute_emb_at_time(engine: CosmicEngine, t: float) -> EmbState:
    earth = engine.compute_planet_state("earth", t)
    moon = engine.backend.moon_position(t)
    moon_sv = StateVector(
        name="moon",
        position_au=moon.position_au,
        velocity_au_per_day=moon.velocity_au_per_day,
        origin=ReferenceCenter.GEOCENTRIC,
        frame=moon.frame,
        source=getattr(moon.ephemeris_source, "value", str(moon.ephemeris_source)),
        epoch_label=f"t={t}",
    )
    return compute_emb(earth, moon_sv)
