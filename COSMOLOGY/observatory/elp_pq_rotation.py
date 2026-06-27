"""Phase 12.25 — Laskar p,q rotation variants for audit (not production)."""

from __future__ import annotations

import math
from typing import Literal

from COSMOLOGY.astronomy.meeus_ch47_tables import KM_PER_AU
from COSMOLOGY.observatory.elp_transform_stages import (
    ARCSEC_PER_RAD,
    StageCoordinates,
    _spherical_arcsec_to_cartesian_km,
    _vector_km_to_stage,
)
from COSMOLOGY.utils.math import normalize_degrees
from COSMOLOGY.utils.vectors import Vector3

PqVariant = Literal[
    "none",
    "forward_full",
    "inverse_full",
    "partial_p_only",
    "partial_q_only",
    "partial_no_tw",
]


def pq_polynomials(t: float) -> tuple[float, float, float]:
    """Laskar p, q and auxiliary tw at Julian century t (ELP 2000-82B convention)."""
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
    return p, q, tw


def _rotate_matrix(
    x: float,
    y: float,
    z: float,
    *,
    p: float,
    q: float,
    tw: float,
) -> tuple[float, float, float]:
    xj = (1 - 2 * p * p) * x + 2 * p * q * y + p * tw * z
    yj = 2 * p * q * x + (1 - 2 * q * q) * y - q * tw * z
    zj = -p * tw * x + q * tw * y + (1 - 2 * p * p - 2 * q * q) * z
    return xj, yj, zj


def _inverse_rotate_matrix(
    x: float,
    y: float,
    z: float,
    *,
    p: float,
    q: float,
    tw: float,
) -> tuple[float, float, float]:
    """Inverse of Laskar ELP→J2000 rotation (orthogonal matrix transpose)."""
    xi = (1 - 2 * p * p) * x + 2 * p * q * y - p * tw * z
    yi = 2 * p * q * x + (1 - 2 * q * q) * y + q * tw * z
    zi = p * tw * x - q * tw * y + (1 - 2 * p * p - 2 * q * q) * z
    return xi, yi, zi


def apply_pq_variant(
    lon_arcsec: float,
    lat_arcsec: float,
    dist_km: float,
    t: float,
    variant: PqVariant,
) -> StageCoordinates:
    """Apply p,q variant to raw ELP spherical arcsec; return degrees/AU."""
    v = _spherical_arcsec_to_cartesian_km(lon_arcsec, lat_arcsec, dist_km)
    p, q, tw = pq_polynomials(t)

    if variant == "none":
        return StageCoordinates(
            longitude_deg=normalize_degrees(lon_arcsec / 3600.0),
            latitude_deg=lat_arcsec / 3600.0,
            distance_au=dist_km / KM_PER_AU,
            frame="ELP_INTERNAL_REFERENCE",
        )

    if variant == "forward_full":
        xj, yj, zj = _rotate_matrix(v.x, v.y, v.z, p=p, q=q, tw=tw)
        return _vector_km_to_stage(Vector3(xj, yj, zj), "J2000_MEAN_DYNAMICAL_ECLIPTIC")

    if variant == "inverse_full":
        xi, yi, zi = _inverse_rotate_matrix(v.x, v.y, v.z, p=p, q=q, tw=tw)
        return _vector_km_to_stage(
            Vector3(xi, yi, zi), "ELP_INTERNAL_INVERSE_PQ_TEST"
        )

    if variant == "partial_p_only":
        tw_p = 2.0 * math.sqrt(max(0.0, 1.0 - p * p))
        xj, yj, zj = _rotate_matrix(v.x, v.y, v.z, p=p, q=0.0, tw=tw_p)
        return _vector_km_to_stage(Vector3(xj, yj, zj), "PARTIAL_P_ONLY_TEST")

    if variant == "partial_q_only":
        tw_q = 2.0 * math.sqrt(max(0.0, 1.0 - q * q))
        xj, yj, zj = _rotate_matrix(v.x, v.y, v.z, p=0.0, q=q, tw=tw_q)
        return _vector_km_to_stage(Vector3(xj, yj, zj), "PARTIAL_Q_ONLY_TEST")

    if variant == "partial_no_tw":
        xj, yj, zj = _rotate_matrix(v.x, v.y, v.z, p=p, q=q, tw=0.0)
        return _vector_km_to_stage(Vector3(xj, yj, zj), "PARTIAL_NO_TW_TEST")

    raise ValueError(f"Unknown pq variant: {variant}")


def pq_correction_magnitude(
    before: StageCoordinates, after: StageCoordinates
) -> dict[str, float]:
    from COSMOLOGY.observatory.elp_transform_stages import signed_delta_deg

    return {
        "delta_lambda_deg": signed_delta_deg(after.longitude_deg, before.longitude_deg),
        "delta_beta_deg": after.latitude_deg - before.latitude_deg,
        "delta_distance_au": after.distance_au - before.distance_au,
        "delta_lambda_arcsec": signed_delta_deg(after.longitude_deg, before.longitude_deg)
        * 3600.0,
        "delta_beta_arcsec": (after.latitude_deg - before.latitude_deg) * 3600.0,
    }
