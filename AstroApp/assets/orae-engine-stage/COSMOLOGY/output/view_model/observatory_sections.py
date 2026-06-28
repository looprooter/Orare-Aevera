"""
Observatory section layout — grouping only, no astronomy math.

Organizes Direct + Derived fields into platform-specific UI projections.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from COSMOLOGY.output.direct.types import DirectMetrics
from COSMOLOGY.output.derived.human_units import propagate_barycentric_human
from COSMOLOGY.output.derived.types import DerivedMetrics
from COSMOLOGY.output.view_model.astrology_sections import build_astrology_platform
from COSMOLOGY.output.view_model.astronomy_sections import build_astronomy_platform
from COSMOLOGY.output.view_model.sidereal_frames import build_sidereal_reference_frames


def _build_developer_platform(
    direct: DirectMetrics,
    derived: DerivedMetrics,
    time_scales: dict[str, Any],
) -> dict[str, Any]:
    """Full inspection surface — current Observatory (Phase 17C)."""
    return {
        "platform": "developer",
        "live_time": {
            "ast_mayan_atomic_s": direct.t,
            "utc_iso": time_scales.get("utc_iso"),
            "tai_iso": time_scales.get("tai_iso"),
            "tt_iso": time_scales.get("tt_iso"),
            "tdb_iso": time_scales.get("tdb_iso"),
            "t_atomic": time_scales.get("t_atomic"),
            "t_utc": time_scales.get("t_utc"),
            "t_tai": time_scales.get("t_tai"),
            "t_tt": time_scales.get("t_tt"),
            "t_tdb": time_scales.get("t_tdb"),
            "jd": direct.julian_date,
            "jd_utc": time_scales.get("jd_utc"),
            "jd_tt": time_scales.get("jd_tt"),
            "jd_tdb": time_scales.get("jd_tdb"),
            "jd_epoch": time_scales.get("jd_epoch"),
            "tt_seconds_since_j2000": direct.tt_seconds_since_j2000,
            "offsets": time_scales.get("offsets"),
            "leap_second_note": time_scales.get("note"),
            "update_timestamp_utc": datetime.now(timezone.utc).isoformat(),
        },
        "diagnostics": {
            "pipeline": "cosmology_live_v1",
            "engine": "cosmology_v1",
            "jd_audit": direct.jd_audit,
            "longitude_frames": direct.longitude_frames,
            "lunar_phase_deg": direct.lunar_phase_deg,
            "phase_audit_fields": {
                "sun_longitude_deg": direct.sun.ecliptic_longitude_deg,
                "moon_longitude_deg": direct.moon.ecliptic_longitude_deg,
                "phase_angle_deg": direct.lunar_phase_deg,
            },
            "velocity_provenance": direct.additive.get("velocity_provenance"),
            "body_metadata": direct.additive.get("body_metadata"),
            "lunar_pipeline": direct.lunar_pipeline,
        },
        "heliocentric_states": derived.heliocentric_human,
        "geocentric_states": derived.geocentric_bodies,
        "lunar_metrics": derived.lunar,
        "planetary_motion": derived.motion,
        "aspects_and_separations": {
            "pair_aspects": derived.pair_aspects,
            "all_major_aspects": derived.aspects,
            "separations": derived.separations,
        },
        "eclipse_screening": derived.screening,
        "orbital_metrics": derived.orbital,
        "earth_orientation": {
            **direct.orientation,
            "sidereal_reference_frames": build_sidereal_reference_frames(
                direct.orientation.get("precession_since_j2000_deg")
            ),
        },
        "barycentric_systems": propagate_barycentric_human(
            {
                "solar_system_barycenter": direct.additive.get("solar_system_barycenter"),
                "solar_system_barycenter_error": direct.additive.get(
                    "solar_system_barycenter_error"
                ),
                "earth_moon_barycenter": direct.additive.get("earth_moon_barycenter"),
                "earth_moon_barycenter_error": direct.additive.get(
                    "earth_moon_barycenter_error"
                ),
                "earth_reference_states": direct.additive.get("earth_reference_states"),
                "earth_reference_states_error": direct.additive.get(
                    "earth_reference_states_error"
                ),
                "body_reference_states": direct.additive.get("body_reference_states"),
            }
        ),
        "section_defaults": {},
    }


def _build_astronomy_platform(
    direct: DirectMetrics,
    derived: DerivedMetrics,
    time_scales: dict[str, Any],
) -> dict[str, Any]:
    """Scientific observation view — curated derived metrics (Phase 17H.C)."""
    return build_astronomy_platform(
        time_scales=time_scales,
        julian_date=direct.julian_date,
        tt_seconds_since_j2000=direct.tt_seconds_since_j2000,
        ast_mayan_atomic_s=direct.t,
        orientation=direct.orientation,
        derived=derived,
    )


def _build_astrology_platform(
    direct: DirectMetrics,
    derived: DerivedMetrics,
    time_scales: dict[str, Any],
) -> dict[str, Any]:
    """Interpretive view — pruned astronomy curation (Phase 17I.B)."""
    astronomy = _build_astronomy_platform(direct, derived, time_scales)
    return build_astrology_platform(astronomy)


def build_observatory_sections(
    direct: DirectMetrics,
    derived: DerivedMetrics,
) -> dict[str, Any]:
    """Platform projections of the same View Model — grouping only."""
    time_scales = direct.time
    return {
        "developer": _build_developer_platform(direct, derived, time_scales),
        "astronomy": _build_astronomy_platform(direct, derived, time_scales),
        "astrology": _build_astrology_platform(direct, derived, time_scales),
    }
