"""Collect Direct Metrics from CosmicEngine at time t (only layer that calls the engine)."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from COSMOLOGY.diagnostics.lunar import lunar_pipeline_diagnostics
from COSMOLOGY.diagnostics.lunar import lunar_pipeline_to_dict
from COSMOLOGY.diagnostics.metadata import body_quantity_metadata
from COSMOLOGY.diagnostics.serialize import cosmic_state_to_dict
from COSMOLOGY.ephemeris.base import BodyPosition
from COSMOLOGY.ephemeris.planet_velocity import (
    VELOCITY_DT_SECONDS,
    VELOCITY_METHOD,
    VELOCITY_PROVENANCE,
)
from COSMOLOGY.orientation.precession import precession_angle
from COSMOLOGY.output.direct.types import BodyDirectMetrics, DirectMetrics
from COSMOLOGY.time.j2000 import tt_seconds_since_j2000
from COSMOLOGY.utils.constants import PLANETS
from COSMOLOGY.utils.math import normalize_degrees, rad_to_deg
from COSMOLOGY.utils.vectors import Vector3

if TYPE_CHECKING:
    from COSMOLOGY.core.engine import CosmicEngine


def _body_direct(body: BodyPosition) -> BodyDirectMetrics:
    vel = body.velocity_au_per_day
    speed = vel.magnitude() if vel is not None else None
    sv = body.state_vector_dict()
    return BodyDirectMetrics(
        name=body.name,
        ecliptic_longitude_deg=body.ecliptic_longitude_deg,
        ecliptic_latitude_deg=body.ecliptic_latitude_deg,
        distance_au=body.distance_au,
        position_au=body.position_au.as_dict(),
        velocity_au_per_day=vel.as_dict() if vel is not None else None,
        speed_au_per_day=speed,
        ra_deg=body.ra_deg,
        dec_deg=body.dec_deg,
        frame=body.frame.value,
        center=body.center.value,
        ephemeris_source=body.ephemeris_source.value,
        state_vector=sv,
    )


def _moon_velocity_fd(engine: CosmicEngine, t: float) -> Vector3 | None:
    """Central FD on geocentric Moon — collected here, not in frozen compute_state."""
    dt = VELOCITY_DT_SECONDS
    try:
        p_plus = engine.backend.moon_position(t + dt)
        p_minus = engine.backend.moon_position(t - dt)
    except Exception:
        return None
    scale = 86400.0 / (2.0 * dt)
    return Vector3(
        (p_plus.position_au.x - p_minus.position_au.x) * scale,
        (p_plus.position_au.y - p_minus.position_au.y) * scale,
        (p_plus.position_au.z - p_minus.position_au.z) * scale,
    )


def _enrich_moon_velocity(
    engine: CosmicEngine, t: float, moon: BodyDirectMetrics
) -> BodyDirectMetrics:
    vel = _moon_velocity_fd(engine, t)
    if vel is None:
        return moon
    sv = dict(moon.state_vector)
    sv["vx_au_per_day"] = vel.x
    sv["vy_au_per_day"] = vel.y
    sv["vz_au_per_day"] = vel.z
    return BodyDirectMetrics(
        name=moon.name,
        ecliptic_longitude_deg=moon.ecliptic_longitude_deg,
        ecliptic_latitude_deg=moon.ecliptic_latitude_deg,
        distance_au=moon.distance_au,
        position_au=moon.position_au,
        velocity_au_per_day=vel.as_dict(),
        speed_au_per_day=vel.magnitude(),
        ra_deg=moon.ra_deg,
        dec_deg=moon.dec_deg,
        frame=moon.frame,
        center=moon.center,
        ephemeris_source=moon.ephemeris_source,
        state_vector=sv,
    )


def _body_metadata(body: BodyPosition) -> list[dict[str, Any]]:
    return [
        q.to_dict()
        for q in body_quantity_metadata(
            body.name,
            {
                "ecliptic_longitude_deg": body.ecliptic_longitude_deg,
                "ecliptic_latitude_deg": body.ecliptic_latitude_deg,
                "distance_au": body.distance_au,
                "ra_deg": body.ra_deg,
                "dec_deg": body.dec_deg,
            },
            center=body.center,
            source=body.ephemeris_source,
            frame=body.frame,
        )
    ]


def _collect_additive(engine: CosmicEngine, t: float, state) -> dict[str, Any]:
    """Phase 10/12 additive APIs — exhaustive, not optimized."""
    additive: dict[str, Any] = {}
    try:
        ssb = engine.compute_ssb(t)
        additive["solar_system_barycenter"] = {
            "barycenter_position_au": ssb.barycenter_position_au.as_dict(),
            "barycenter_velocity_au_per_day": ssb.barycenter_velocity_au_per_day.as_dict(),
            "distance_from_sun_au": ssb.distance_from_sun_au,
            "distance_from_sun_km": ssb.distance_from_sun_km,
            "total_mass_ratio": ssb.total_mass_ratio,
            "body_contributions_pct": ssb.body_contributions_pct,
            "planetary_mass_contributions_pct": ssb.planetary_mass_contributions_pct,
            "frame": ssb.frame.value,
            "source": ssb.source,
        }
    except Exception as exc:
        additive["solar_system_barycenter_error"] = str(exc)

    try:
        emb = engine.compute_emb_state(t)
        additive["earth_moon_barycenter"] = emb.as_dict()
    except Exception as exc:
        additive["earth_moon_barycenter_error"] = str(exc)

    try:
        earth_refs = engine.compute_earth_reference_states(t, epoch_label=f"t={t}")
        additive["earth_reference_states"] = earth_refs.as_dict()
    except Exception as exc:
        additive["earth_reference_states_error"] = str(exc)

    body_refs: dict[str, Any] = {}
    for name in (*PLANETS, "earth"):
        try:
            refs = engine.compute_body_reference_states(name, t, epoch_label=f"t={t}")
            body_refs[name] = refs.as_dict()
        except Exception as exc:
            body_refs[name] = {"error": str(exc)}
    additive["body_reference_states"] = body_refs

    additive["body_metadata"] = {
        "sun": _body_metadata(state.sun),
        "moon": _body_metadata(state.moon),
        "earth": _body_metadata(state.earth),
        **{n: _body_metadata(p) for n, p in state.planets.items()},
    }

    additive["velocity_provenance"] = {
        **VELOCITY_PROVENANCE,
        "moon_fd_dt_seconds": VELOCITY_DT_SECONDS,
        "moon_fd_method": VELOCITY_METHOD,
    }

    return additive


def collect_direct_metrics(engine: CosmicEngine, t: float) -> DirectMetrics:
    """
    Evaluate the frozen engine at t and export everything known.

    This is the ONLY output-layer entry point that may call CosmicEngine.
    """
    state = engine.compute_state(t)
    serialized = cosmic_state_to_dict(state)
    moon = _enrich_moon_velocity(engine, t, _body_direct(state.moon))
    lunar_diag = lunar_pipeline_diagnostics(t, phase_angle_deg=state.lunar_phase_deg)

    ayanamsha_deg = normalize_degrees(rad_to_deg(state.orientation.precession_rad))
    precession_angles = state.orientation.precession_angles

    return DirectMetrics(
        t=t,
        julian_date=state.julian_date,
        tt_seconds_since_j2000=tt_seconds_since_j2000(t),
        time=serialized["time"],
        sun=_body_direct(state.sun),
        moon=moon,
        earth=_body_direct(state.earth),
        planets={name: _body_direct(body) for name, body in state.planets.items()},
        lunar_phase_deg=state.lunar_phase_deg,
        lunar_nodes={
            "ascending_deg": state.lunar_nodes[0],
            "descending_deg": state.lunar_nodes[1],
            "frame": serialized["lunar_nodes"]["frame"],
        },
        orientation={
            **serialized["orientation"],
            "precession_angles_arcsec": {
                "zeta": precession_angles.zeta_arcsec,
                "z": precession_angles.z_arcsec,
                "theta": precession_angles.theta_arcsec,
            },
        },
        longitude_frames=serialized["longitude_frames"],
        jd_audit=serialized["jd_audit"],
        lunar_pipeline=lunar_pipeline_to_dict(lunar_diag),
        additive=_collect_additive(engine, t, state),
    )
