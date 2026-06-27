"""Lunar pipeline diagnostics — full Meeus Ch. 47 transparency."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from COSMOLOGY.astronomy.lunar import lunar_nodes
from COSMOLOGY.astronomy.meeus_ch47 import lunar_fundamentals, meeus_geocentric_moon
from COSMOLOGY.time.j2000 import julian_century_tt
from COSMOLOGY.utils.math import normalize_degrees


@dataclass(frozen=True)
class LunarPipelineDiagnostics:
    julian_century: float
    mean_longitude_deg: float
    mean_elongation_deg: float
    sun_mean_anomaly_deg: float
    moon_mean_anomaly_deg: float
    argument_of_latitude_deg: float
    ascending_node_deg: float
    argument_of_perigee_deg: float
    earth_eccentricity: float
    true_longitude_deg: float
    latitude_deg: float
    distance_au: float
    phase_angle_deg: float | None
    model: str
    model_notes: str
    bug_fixed: str


def lunar_pipeline_diagnostics(t: float, phase_angle_deg: float | None = None) -> LunarPipelineDiagnostics:
    T = julian_century_tt(t)
    f = lunar_fundamentals(T)
    lon, lat, dist = meeus_geocentric_moon(T)
    asc, _desc = lunar_nodes(t)

    return LunarPipelineDiagnostics(
        julian_century=T,
        mean_longitude_deg=f.mean_longitude_deg,
        mean_elongation_deg=f.mean_elongation_deg,
        sun_mean_anomaly_deg=f.sun_mean_anomaly_deg,
        moon_mean_anomaly_deg=f.moon_mean_anomaly_deg,
        argument_of_latitude_deg=f.argument_of_latitude_deg,
        ascending_node_deg=asc,
        argument_of_perigee_deg=f.argument_of_perigee_deg,
        earth_eccentricity=f.earth_eccentricity,
        true_longitude_deg=lon,
        latitude_deg=lat,
        distance_au=dist,
        phase_angle_deg=phase_angle_deg,
        model="Meeus Ch. 47 (Tables 47.A/47.B)",
        model_notes=(
            "Periodic terms applied to mean longitude L' (not mean anomaly M'). "
            "60 longitude/distance terms + 60 latitude terms. "
            "Frame: mean ecliptic of date (Meeus). ELP2000Backend delegates here."
        ),
        bug_fixed=(
            "Phase 3 used mp+M' as longitude base; Phase 4 uses L'+sigma_l per Meeus 47.6."
        ),
    )


def lunar_pipeline_to_dict(diag: LunarPipelineDiagnostics) -> dict[str, Any]:
    return {
        "julian_century": diag.julian_century,
        "mean_longitude_deg": diag.mean_longitude_deg,
        "mean_elongation_deg": diag.mean_elongation_deg,
        "sun_mean_anomaly_deg": diag.sun_mean_anomaly_deg,
        "moon_mean_anomaly_deg": diag.moon_mean_anomaly_deg,
        "argument_of_latitude_deg": diag.argument_of_latitude_deg,
        "ascending_node_deg": diag.ascending_node_deg,
        "argument_of_perigee_deg": diag.argument_of_perigee_deg,
        "earth_eccentricity": diag.earth_eccentricity,
        "true_longitude_deg": diag.true_longitude_deg,
        "latitude_deg": diag.latitude_deg,
        "distance_au": diag.distance_au,
        "phase_angle_deg": diag.phase_angle_deg,
        "model": diag.model,
        "model_notes": diag.model_notes,
        "bug_fixed": diag.bug_fixed,
    }
