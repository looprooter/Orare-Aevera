"""
Build UI-facing View Model from Direct + Derived metrics.

No calculations beyond grouping, renaming, and formatting hints.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from COSMOLOGY.output.direct.types import BodyDirectMetrics, DirectMetrics
from COSMOLOGY.output.derived.types import DerivedMetrics
from COSMOLOGY.output.view_model.observatory_sections import build_observatory_sections


@dataclass(frozen=True)
class ViewModel:
    meta: dict[str, Any]
    time: dict[str, Any]
    sun: dict[str, Any]
    moon: dict[str, Any]
    earth: dict[str, Any]
    planets: dict[str, dict[str, Any]]
    orientation: dict[str, Any]
    lunar: dict[str, Any]
    motion: dict[str, Any]
    aspects: dict[str, Any]
    orbital: dict[str, Any]
    screening: dict[str, Any]
    additive: dict[str, Any]
    observatory: dict[str, Any]


def _body_summary(
    body: BodyDirectMetrics,
    *,
    geocentric: dict[str, Any] | None = None,
    motion: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "name": body.name,
        "ecliptic": {
            "longitude_deg": body.ecliptic_longitude_deg,
            "latitude_deg": body.ecliptic_latitude_deg,
        },
        "equatorial": {"ra_deg": body.ra_deg, "dec_deg": body.dec_deg},
        "distance_au": body.distance_au,
        "position_au": body.position_au,
        "velocity_au_per_day": body.velocity_au_per_day,
        "speed_au_per_day": body.speed_au_per_day,
        "frame": body.frame,
        "center": body.center,
        "source": body.ephemeris_source,
        "geocentric": geocentric,
        "motion": motion,
    }


def build_view_model(direct: DirectMetrics, derived: DerivedMetrics) -> ViewModel:
    exact_aspects = [a for a in derived.aspects if a["exact"]]
    retrograde = [name for name, m in derived.motion.items() if m.get("retrograde")]
    geo = derived.geocentric_bodies

    return ViewModel(
        meta={
            "pipeline": "cosmology_live_v1",
            "engine": "cosmology_v1",
            "t": direct.t,
            "julian_date": direct.julian_date,
            "tt_seconds_since_j2000": direct.tt_seconds_since_j2000,
        },
        time={
            "scales": direct.time,
            "jd_audit": direct.jd_audit,
            "longitude_frames": direct.longitude_frames,
        },
        sun=_body_summary(direct.sun, geocentric=geo.get("sun")),
        moon={
            **_body_summary(direct.moon, geocentric=geo.get("moon")),
            "lunar_phase_deg": direct.lunar_phase_deg,
            "nodes": direct.lunar_nodes,
            "pipeline": direct.lunar_pipeline,
            "derived": derived.lunar,
        },
        earth={
            **_body_summary(direct.earth, motion=derived.orbital.get("earth")),
        },
        planets={
            name: _body_summary(
                body,
                geocentric=geo.get(name),
                motion=derived.motion.get(name),
            )
            for name, body in direct.planets.items()
        },
        orientation=direct.orientation,
        lunar={
            "phase_deg": direct.lunar_phase_deg,
            "nodes": direct.lunar_nodes,
            "pipeline": direct.lunar_pipeline,
            **derived.lunar,
        },
        motion={
            "planets": derived.motion,
            "retrograde_planets": retrograde,
        },
        aspects={
            "all": derived.aspects,
            "pair_aspects": derived.pair_aspects,
            "exact_now": exact_aspects,
            "separations": derived.separations,
        },
        orbital=derived.orbital,
        screening=derived.screening,
        additive=direct.additive,
        observatory=build_observatory_sections(direct, derived),
    )
