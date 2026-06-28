"""Phase 12.5 — Earth orbital model dependency for solar error."""

from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from typing import Any

from COSMOLOGY.astronomy.meeus_ch47_tables import KM_PER_AU
from COSMOLOGY.ephemeris.planet_pipeline import compute_vsop87b_planet_state
from COSMOLOGY.observatory.solar_audit_common import (
    epoch_t_atomic,
    load_horizons_earth_vector,
    load_horizons_sun,
)
from COSMOLOGY.observatory.solar_pipeline_stages import (
    compute_solar_from_earth_vector,
    horizons_longitude_delta,
    pearson_correlation,
    rms,
    signed_delta_deg,
    stats,
)
from COSMOLOGY.reference.drift_epochs import DRIFT_VALIDATION_EPOCHS
from COSMOLOGY.utils.math import normalize_degrees, rad_to_deg
from COSMOLOGY.utils.vectors import Vector3, cartesian_to_spherical
from DATA.paths import paths


def _earth_vector_errors(
    oracle_pos: Vector3, hz_pos: dict[str, float]
) -> tuple[float, float, float, float]:
    hx = float(hz_pos["x"])
    hy = float(hz_pos["y"])
    hz = float(hz_pos["z"])
    dx = (oracle_pos.x - hx) * KM_PER_AU
    dy = (oracle_pos.y - hy) * KM_PER_AU
    dz = (oracle_pos.z - hz) * KM_PER_AU
    pos_km = math.sqrt(dx * dx + dy * dy + dz * dz)
    olon, _, _ = cartesian_to_spherical(oracle_pos)
    hlon, _, _ = cartesian_to_spherical(Vector3(hx, hy, hz))
    lon_err = signed_delta_deg(normalize_degrees(rad_to_deg(olon)), normalize_degrees(rad_to_deg(hlon)))
    return lon_err, pos_km, dx, dy


def build_solar_earth_dependency() -> dict[str, Any]:
    per_epoch: list[dict[str, Any]] = []
    earth_lon_errors: list[float] = []
    sun_lon_errors: list[float] = []
    earth_pos_km: list[float] = []

    for epoch_id in DRIFT_VALIDATION_EPOCHS:
        t = epoch_t_atomic(epoch_id)
        meta = DRIFT_VALIDATION_EPOCHS[epoch_id]
        hz_sun = load_horizons_sun(epoch_id)
        hz_earth = load_horizons_earth_vector(epoch_id)
        if not hz_sun or not hz_earth:
            continue

        earth = compute_vsop87b_planet_state("earth", t)
        pos = hz_earth["position"]
        earth_lon_err, pos_km, _, _ = _earth_vector_errors(earth.position_au, pos)
        sun_oracle = compute_solar_from_earth_vector(earth.position_au, t)
        sun_hd = horizons_longitude_delta(
            sun_oracle, hz_sun.ecliptic_longitude_deg, t
        )

        earth_lon_errors.append(earth_lon_err)
        sun_lon_errors.append(sun_hd["delta_lambda_deg"])
        earth_pos_km.append(pos_km)

        per_epoch.append(
            {
                "epoch_id": epoch_id,
                "utc_iso": meta["utc_iso"],
                "year": meta.get("year"),
                "earth_heliocentric_longitude_error_deg": earth_lon_err,
                "earth_heliocentric_position_error_km": pos_km,
                "sun_production_longitude_error_deg": sun_hd["delta_lambda_deg"],
            }
        )

    corr = pearson_correlation(earth_lon_errors, sun_lon_errors)
    worst = max(per_epoch, key=lambda e: abs(e["sun_production_longitude_error_deg"]))

    return {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "phase": "phase12.5",
        "purpose": "Determine whether solar error tracks Earth heliocentric error",
        "correlation_earth_lon_vs_sun_lon": corr,
        "earth_longitude_error_stats": stats(earth_lon_errors),
        "sun_longitude_error_stats": stats(sun_lon_errors),
        "earth_position_error_km_stats": stats(earth_pos_km),
        "worst_epoch": {
            "epoch_id": worst["epoch_id"],
            "sun_delta_lambda_deg": worst["sun_production_longitude_error_deg"],
            "earth_position_error_km": worst["earth_heliocentric_position_error_km"],
        },
        "improving_earth_alone_would_help": (
            corr is not None and abs(corr) > 0.5
        ),
        "per_epoch": per_epoch,
        "conclusion": (
            "Solar geocentric longitude error is strongly coupled to Earth heliocentric "
            "orbital error (antipodal geometry) when VSOP87 Earth is the error source."
            if corr and abs(corr) > 0.7
            else "Solar and Earth longitude errors show measurable coupling; "
            "frame/correction terms also contribute."
        ),
    }


def write_solar_earth_dependency(path=None) -> str:
    out = path or paths.audits / "solar_earth_dependency.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(build_solar_earth_dependency(), indent=2), encoding="utf-8")
    return str(out)
