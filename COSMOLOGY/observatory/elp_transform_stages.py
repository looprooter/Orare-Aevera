"""Phase 12.2 — cumulative ELP transformation stages (audit-only, no production changes)."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

from COSMOLOGY.astronomy.frame_transform import (
    J2000_MEAN_OBLIQUITY_DEG,
    _mat3_mul,
    ecliptic_to_equatorial,
    equatorial_to_ecliptic,
    nutation_matrix_true_equator,
    precession_matrix_mean_equator,
)
from COSMOLOGY.astronomy.geometry import aberration_longitude_deg
from COSMOLOGY.astronomy.meeus_ch47_tables import KM_PER_AU
from COSMOLOGY.orientation.obliquity import mean_obliquity_deg, true_obliquity_deg
from COSMOLOGY.utils.math import DEG_TO_RAD, normalize_degrees, rad_to_deg
from COSMOLOGY.utils.vectors import Vector3, cartesian_to_spherical, spherical_to_cartesian

ARCSEC_PER_RAD = 648000.0 / math.pi

STAGE_IDS: tuple[str, ...] = (
    "stage_0_raw_elp",
    "stage_1_pq_rotation",
    "stage_2_precession",
    "stage_3_nutation",
    "stage_4_aberration",
    "stage_5_apparent",
)

STAGE_LABELS: dict[str, str] = {
    "stage_0_raw_elp": "Raw ELP output (internal reference frame)",
    "stage_1_pq_rotation": "ELP + Laskar p,q rotation to J2000 dynamical ecliptic",
    "stage_2_precession": "ELP + IAU 2006 precession to mean ecliptic of date",
    "stage_3_nutation": "ELP + IAU 2000B nutation to true ecliptic of date",
    "stage_4_aberration": "ELP + Meeus annual aberration (longitude diagnostic hook)",
    "stage_5_apparent": "Full apparent ecliptic of date (diagnostic pipeline terminus)",
}


@dataclass(frozen=True)
class StageCoordinates:
    longitude_deg: float
    latitude_deg: float
    distance_au: float
    frame: str

    def as_dict(self) -> dict[str, float | str]:
        return {
            "longitude_deg": self.longitude_deg,
            "latitude_deg": self.latitude_deg,
            "distance_au": self.distance_au,
            "frame": self.frame,
        }


def signed_delta_deg(computed: float, reference: float) -> float:
    err = computed - reference
    if err > 180.0:
        err -= 360.0
    elif err < -180.0:
        err += 360.0
    return err


def horizons_delta(
    stage: StageCoordinates, hz_lon: float, hz_lat: float, hz_dist: float
) -> dict[str, float]:
    return {
        "delta_lambda_deg": signed_delta_deg(stage.longitude_deg, hz_lon),
        "delta_beta_deg": stage.latitude_deg - hz_lat,
        "delta_distance_au": stage.distance_au - hz_dist,
        "delta_lambda_arcsec": signed_delta_deg(stage.longitude_deg, hz_lon) * 3600.0,
        "delta_beta_arcsec": (stage.latitude_deg - hz_lat) * 3600.0,
    }


def parity_delta(
    oracle: StageCoordinates, imcce: StageCoordinates
) -> dict[str, float]:
    return {
        "delta_lambda_arcsec": signed_delta_deg(oracle.longitude_deg, imcce.longitude_deg)
        * 3600.0,
        "delta_beta_arcsec": (oracle.latitude_deg - imcce.latitude_deg) * 3600.0,
        "delta_distance_au": oracle.distance_au - imcce.distance_au,
    }


def _spherical_arcsec_to_cartesian_km(lon_arcsec: float, lat_arcsec: float, dist_km: float) -> Vector3:
    lon_r = lon_arcsec * math.pi / ARCSEC_PER_RAD
    lat_r = lat_arcsec * math.pi / ARCSEC_PER_RAD
    return spherical_to_cartesian(lon_r, lat_r, dist_km)


def _pq_rotate_j2000(x: float, y: float, z: float, t: float) -> tuple[float, float, float]:
    p = (
        0.10180391e-4 * t
        + 0.47020439e-6 * t * t
        - 0.5417367e-9 * t * t * t
        - 0.2507948e-11 * t * t * t * t
        + 0.463486e-14 * t * t * t * t * t
    )
    q = (
        -0.113469002e-3 * t
        + 0.12372674e-6 * t * t
        + 0.12654170e-8 * t * t * t
        - 0.1371808e-11 * t * t * t * t
        - 0.320334e-14 * t * t * t * t * t
    )
    tw = 2.0 * math.sqrt(max(0.0, 1.0 - p * p - q * q))
    xj = (1 - 2 * p * p) * x + 2 * p * q * y + p * tw * z
    yj = 2 * p * q * x + (1 - 2 * q * q) * y - q * tw * z
    zj = -p * tw * x + q * tw * y + (1 - 2 * p * p - 2 * q * q) * z
    return xj, yj, zj


def _vector_km_to_stage(v: Vector3, frame: str) -> StageCoordinates:
    lon, lat, r_km = cartesian_to_spherical(v)
    return StageCoordinates(
        longitude_deg=normalize_degrees(rad_to_deg(lon)),
        latitude_deg=rad_to_deg(lat),
        distance_au=r_km / KM_PER_AU,
        frame=frame,
    )


def _ecliptic_j2000_km_to_mean_ecliptic(v_km: Vector3, t: float) -> Vector3:
    v_au = v_km.scale(1.0 / KM_PER_AU)
    eps0 = J2000_MEAN_OBLIQUITY_DEG * DEG_TO_RAD
    v_eq = ecliptic_to_equatorial(v_au, eps0)
    p = precession_matrix_mean_equator(t)
    v_mean_eq = _mat3_mul(p, v_eq)
    eps_mean = mean_obliquity_deg(t) * DEG_TO_RAD
    v_mean_ecl = equatorial_to_ecliptic(v_mean_eq, eps_mean)
    return v_mean_ecl.scale(KM_PER_AU)


def _mean_ecliptic_km_to_true_ecliptic(v_km: Vector3, t: float) -> Vector3:
    v_au = v_km.scale(1.0 / KM_PER_AU)
    eps_mean = mean_obliquity_deg(t) * DEG_TO_RAD
    v_mean_eq = ecliptic_to_equatorial(v_au, eps_mean)
    n = nutation_matrix_true_equator(t)
    v_true_eq = _mat3_mul(n, v_mean_eq)
    eps_true = true_obliquity_deg(t) * DEG_TO_RAD
    v_true_ecl = equatorial_to_ecliptic(v_true_eq, eps_true)
    return v_true_ecl.scale(KM_PER_AU)


def compute_transformation_ladder(
    lon_arcsec: float,
    lat_arcsec: float,
    dist_km: float,
    t_century: float,
    t_atomic: float,
) -> dict[str, StageCoordinates]:
    """Cumulative diagnostic pipeline from raw ELP spherical arcsec."""
    stage0 = StageCoordinates(
        longitude_deg=normalize_degrees(lon_arcsec / 3600.0),
        latitude_deg=lat_arcsec / 3600.0,
        distance_au=dist_km / KM_PER_AU,
        frame="ELP_INTERNAL_REFERENCE",
    )

    v_ref = _spherical_arcsec_to_cartesian_km(lon_arcsec, lat_arcsec, dist_km)
    xj, yj, zj = _pq_rotate_j2000(v_ref.x, v_ref.y, v_ref.z, t_century)
    stage1 = _vector_km_to_stage(Vector3(xj, yj, zj), "J2000_MEAN_DYNAMICAL_ECLIPTIC")

    v_mean = _ecliptic_j2000_km_to_mean_ecliptic(Vector3(xj, yj, zj), t_century)
    stage2 = _vector_km_to_stage(v_mean, "MEAN_ECLIPTIC_OF_DATE")

    v_true = _mean_ecliptic_km_to_true_ecliptic(v_mean, t_century)
    stage3 = _vector_km_to_stage(v_true, "TRUE_ECLIPTIC_OF_DATE")

    ab_corr = aberration_longitude_deg(t_atomic, Vector3(0.0, 0.0, 0.0))
    stage4 = StageCoordinates(
        longitude_deg=normalize_degrees(stage3.longitude_deg + ab_corr),
        latitude_deg=stage3.latitude_deg,
        distance_au=stage3.distance_au,
        frame="TRUE_ECLIPTIC_OF_DATE_WITH_ABERRATION",
    )

    stage5 = StageCoordinates(
        longitude_deg=stage4.longitude_deg,
        latitude_deg=stage4.latitude_deg,
        distance_au=stage4.distance_au,
        frame="ECLIPTIC_OF_DATE_APPARENT_DIAGNOSTIC",
    )

    return {
        STAGE_IDS[0]: stage0,
        STAGE_IDS[1]: stage1,
        STAGE_IDS[2]: stage2,
        STAGE_IDS[3]: stage3,
        STAGE_IDS[4]: stage4,
        STAGE_IDS[5]: stage5,
    }


def correction_magnitude(prev: StageCoordinates, curr: StageCoordinates) -> dict[str, float]:
    return {
        "delta_lambda_deg": signed_delta_deg(curr.longitude_deg, prev.longitude_deg),
        "delta_beta_deg": curr.latitude_deg - prev.latitude_deg,
        "delta_distance_au": curr.distance_au - prev.distance_au,
        "delta_lambda_arcsec": signed_delta_deg(curr.longitude_deg, prev.longitude_deg)
        * 3600.0,
        "delta_beta_arcsec": (curr.latitude_deg - prev.latitude_deg) * 3600.0,
    }


def stage_summary_entry(
    stage_id: str,
    stage: StageCoordinates,
    *,
    hz_lon: float | None = None,
    hz_lat: float | None = None,
    hz_dist: float | None = None,
    prev_hz_delta_lambda: float | None = None,
) -> dict[str, Any]:
    entry: dict[str, Any] = {
        "stage_id": stage_id,
        "label": STAGE_LABELS[stage_id],
        **stage.as_dict(),
    }
    if hz_lon is not None and hz_lat is not None and hz_dist is not None:
        deltas = horizons_delta(stage, hz_lon, hz_lat, hz_dist)
        entry["horizons"] = {
            "reference_longitude_deg": hz_lon,
            "reference_latitude_deg": hz_lat,
            "reference_distance_au": hz_dist,
            **deltas,
        }
        if prev_hz_delta_lambda is not None:
            improvement = prev_hz_delta_lambda - deltas["delta_lambda_deg"]
            entry["horizons"]["delta_lambda_improvement_deg"] = improvement
            entry["horizons"]["delta_lambda_degradation_deg"] = -improvement
    return entry
