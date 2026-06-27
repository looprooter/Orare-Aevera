"""Phase 12.5 — solar error decomposition vs Horizons."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any
from COSMOLOGY.ephemeris.planet_pipeline import compute_vsop87b_planet_state
from COSMOLOGY.observatory.solar_audit_common import (
    epoch_t_atomic,
    load_horizons_earth_vector,
    load_horizons_sun,
)
from COSMOLOGY.observatory.solar_pipeline_stages import (
    compute_solar_from_earth_vector,
    compute_solar_pipeline,
    horizons_longitude_delta,
    rms,
    signed_delta_deg,
    stats,
)
from COSMOLOGY.orientation.nutation import nutation_longitude
from COSMOLOGY.reference.drift_epochs import DRIFT_VALIDATION_EPOCHS
from COSMOLOGY.utils.math import normalize_degrees
from COSMOLOGY.utils.vectors import Vector3, cartesian_to_spherical
from COSMOLOGY.utils.math import rad_to_deg
from DATA.paths import paths


def build_solar_error_decomposition() -> dict[str, Any]:
    per_epoch: list[dict[str, Any]] = []
    earth_model_residuals: list[float] = []
    correction_residuals: list[float] = []
    production_errors: list[float] = []
    ab_contribs: list[float] = []
    prec_contribs: list[float] = []
    nut_contribs: list[float] = []
    frame_contribs: list[float] = []

    for epoch_id in DRIFT_VALIDATION_EPOCHS:
        t = epoch_t_atomic(epoch_id)
        meta = DRIFT_VALIDATION_EPOCHS[epoch_id]
        hz_sun = load_horizons_sun(epoch_id)
        hz_earth = load_horizons_earth_vector(epoch_id)
        if not hz_sun:
            continue

        ladder = compute_solar_pipeline(t)
        earth = compute_vsop87b_planet_state("earth", t)

        prod_hd = horizons_longitude_delta(
            ladder["stage_5_production_harmonized"], hz_sun.ecliptic_longitude_deg, t
        )
        geo_hd = horizons_longitude_delta(
            ladder["stage_0_geometric_j2000"], hz_sun.ecliptic_longitude_deg, t
        )
        ab_hd = horizons_longitude_delta(
            ladder["stage_2_aberration"], hz_sun.ecliptic_longitude_deg, t
        )
        mean_hd = horizons_longitude_delta(
            ladder["stage_3_mean_ecliptic_of_date"], hz_sun.ecliptic_longitude_deg, t
        )
        app_hd = horizons_longitude_delta(
            ladder["stage_4_true_apparent_ecliptic"], hz_sun.ecliptic_longitude_deg, t
        )

        production_errors.append(prod_hd["delta_lambda_deg"])
        ab_contribs.append(geo_hd["delta_lambda_deg"] - ab_hd["delta_lambda_deg"])
        prec_contribs.append(ab_hd["delta_lambda_deg"] - mean_hd["delta_lambda_deg"])
        nut_contribs.append(mean_hd["delta_lambda_deg"] - app_hd["delta_lambda_deg"])
        frame_contribs.append(app_hd["delta_lambda_deg"] - prod_hd["delta_lambda_deg"])

        earth_model_error_deg = None
        correction_only_error_deg = None
        if hz_earth:
            pos = hz_earth["position"]
            hz_earth_vec = Vector3(float(pos["x"]), float(pos["y"]), float(pos["z"]))
            sun_from_hz_earth = compute_solar_from_earth_vector(hz_earth_vec, t)
            sun_from_oracle_earth = compute_solar_from_earth_vector(
                earth.position_au, t
            )
            hz_earth_hd = horizons_longitude_delta(
                sun_from_hz_earth, hz_sun.ecliptic_longitude_deg, t
            )
            oracle_earth_hd = horizons_longitude_delta(
                sun_from_oracle_earth, hz_sun.ecliptic_longitude_deg, t
            )
            earth_model_error_deg = oracle_earth_hd["delta_lambda_deg"]
            correction_only_error_deg = hz_earth_hd["delta_lambda_deg"]
            earth_model_residuals.append(
                abs(earth_model_error_deg) - abs(correction_only_error_deg)
            )
            correction_residuals.append(correction_only_error_deg)

        # Earth heliocentric longitude sensitivity
        oracle_earth_lon = earth.ecliptic_longitude_deg
        hz_earth_lon = None
        if hz_earth:
            pos = hz_earth["position"]
            lon, _, _ = cartesian_to_spherical(
                Vector3(float(pos["x"]), float(pos["y"]), float(pos["z"]))
            )
            hz_earth_lon = normalize_degrees(rad_to_deg(lon))

        per_epoch.append(
            {
                "epoch_id": epoch_id,
                "utc_iso": meta["utc_iso"],
                "year": meta.get("year"),
                "production_delta_lambda_deg": prod_hd["delta_lambda_deg"],
                "geometric_j2000_delta_lambda_deg": geo_hd["delta_lambda_deg"],
                "aberration_delta_lambda_deg": ab_hd["delta_lambda_deg"],
                "mean_ecliptic_delta_lambda_deg": mean_hd["delta_lambda_deg"],
                "apparent_ecliptic_delta_lambda_deg": app_hd["delta_lambda_deg"],
                "earth_model_only_delta_lambda_deg": earth_model_error_deg,
                "correction_pipeline_with_horizons_earth_deg": correction_only_error_deg,
                "oracle_earth_heliocentric_longitude_deg": oracle_earth_lon,
                "horizons_earth_heliocentric_longitude_deg": hz_earth_lon,
                "earth_longitude_error_deg": (
                    signed_delta_deg(oracle_earth_lon, hz_earth_lon)
                    if hz_earth_lon is not None
                    else None
                ),
            }
        )

    total_rms = rms([abs(v) for v in production_errors]) or 0.0
    mean_ab = sum(ab_contribs) / len(ab_contribs) if ab_contribs else 0.0
    mean_prec = sum(prec_contribs) / len(prec_contribs) if prec_contribs else 0.0
    mean_nut = sum(nut_contribs) / len(nut_contribs) if nut_contribs else 0.0

    earth_rms = stats([abs(v) for v in earth_model_residuals if v is not None])

    return {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "phase": "phase12.5",
        "purpose": "Decompose Sun vs Horizons error by Earth model, corrections, and frame",
        "production_summary": stats(production_errors),
        "category_contributions_mean_deg": {
            "aberration_contribution_deg": mean_ab,
            "precession_contribution_deg": mean_prec,
            "nutation_contribution_deg": mean_nut,
            "frame_harmonization_residual_deg": (
                sum(frame_contribs) / len(frame_contribs) if frame_contribs else 0.0
            ),
        },
        "earth_vs_correction_split": {
            "mean_abs_earth_model_excess_deg": (
                sum(abs(v) for v in earth_model_residuals) / len(earth_model_residuals)
                if earth_model_residuals
                else None
            ),
            "mean_correction_only_error_deg": (
                sum(correction_residuals) / len(correction_residuals)
                if correction_residuals
                else None
            ),
            "earth_model_rms_excess": earth_rms,
        },
        "estimated_percentage_breakdown": _percentage_breakdown(
            production_errors,
            earth_model_residuals,
            ab_contribs,
            prec_contribs,
            nut_contribs,
        ),
        "per_epoch": per_epoch,
        "note": (
            "Contributions are mean incremental |Δλ| changes between pipeline stages "
            "toward Horizons apparent ecliptic. Earth split compares Cosmology_v1 −Earth vs "
            "Horizons −Earth with identical aberration/harmonization."
        ),
    }


def _percentage_breakdown(
    production_errors: list[float],
    earth_excess: list[float],
    ab: list[float],
    prec: list[float],
    nut: list[float],
) -> dict[str, float]:
    """Rough variance attribution from mean absolute stage increments."""
    prod_rms = rms([abs(v) for v in production_errors]) or 1e-12
    earth_mean = (
        sum(abs(v) for v in earth_excess) / len(earth_excess) if earth_excess else 0.0
    )
    ab_mean = sum(abs(v) for v in ab) / len(ab) if ab else 0.0
    prec_mean = sum(abs(v) for v in prec) / len(prec) if prec else 0.0
    nut_mean = sum(abs(v) for v in nut) / len(nut) if nut else 0.0
    total_parts = earth_mean + ab_mean + prec_mean + nut_mean
    if total_parts < 1e-12:
        return {
            "earth_model_pct": 0.0,
            "aberration_pct": 0.0,
            "precession_pct": 0.0,
            "nutation_pct": 0.0,
            "residual_pct": 100.0,
        }
    return {
        "earth_model_pct": 100.0 * earth_mean / total_parts,
        "aberration_pct": 100.0 * ab_mean / total_parts,
        "precession_pct": 100.0 * prec_mean / total_parts,
        "nutation_pct": 100.0 * nut_mean / total_parts,
        "production_rms_delta_lambda_deg": prod_rms,
    }


def write_solar_error_decomposition(path=None) -> str:
    out = path or paths.audits / "solar_error_decomposition.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(build_solar_error_decomposition(), indent=2), encoding="utf-8")
    return str(out)
