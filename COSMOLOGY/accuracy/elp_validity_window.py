"""Phase 12.2 — ELP validity window vs Horizons (measured, no hiding failures)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from COSMOLOGY.ephemeris.elp2000_full import elp2000_spherical_arcsec
from COSMOLOGY.ephemeris.elp_imcce_reference import compute_imcce_spherical_arcsec
from COSMOLOGY.observatory.elp_transform_stages import (
    STAGE_IDS,
    compute_transformation_ladder,
    horizons_delta,
    parity_delta,
)
from COSMOLOGY.observatory.external_reference import _body_from_json
from COSMOLOGY.reference.drift_epochs import DRIFT_VALIDATION_EPOCHS
from COSMOLOGY.time.atomic_time import mayan_seconds_since_epoch
from COSMOLOGY.time.j2000 import julian_century_tt
from COSMOLOGY.time.scales import compute_time_scales

from DATA.paths import paths

# Explicit classification criteria (measured behavior, not aspirational accuracy)
IMCCE_PARITY_CRITERIA = {
    "RECOMMENDED": {
        "description": "Cosmology_v1 matches IMCCE within 2 arcsec at raw ELP; |T| ≤ 0.3 cy; finite coords",
        "rules": {
            "max_abs_julian_century_tt": 0.3,
            "max_oracle_imcce_delta_lambda_arcsec": 2.0,
            "require_finite_distance": True,
            "require_abs_latitude_below_deg": 90.0,
        },
    },
    "ACCEPTABLE": {
        "description": "Cosmology_v1 matches IMCCE within 5 arcsec at raw ELP; |T| ≤ 1.0 cy; finite coords",
        "rules": {
            "max_abs_julian_century_tt": 1.0,
            "max_oracle_imcce_delta_lambda_arcsec": 5.0,
            "require_finite_distance": True,
            "require_abs_latitude_below_deg": 90.0,
        },
    },
    "UNSUPPORTED": {
        "description": "Outside ACCEPTABLE IMCCE parity rules or catastrophic series output",
        "rules": {},
    },
}

HORIZONS_RAW_CRITERIA = {
    "RECOMMENDED": {
        "description": (
            "Raw ELP vs Horizons |Δλ| < 3° and |Δβ| < 10° at |T| ≤ 0.3 cy "
            "(documents residual theory/frame gap, not sub-arcsec accuracy)"
        ),
        "rules": {
            "max_abs_julian_century_tt": 0.3,
            "max_horizons_delta_lambda_deg": 3.0,
            "max_abs_horizons_delta_beta_deg": 10.0,
            "require_finite_distance": True,
            "require_abs_latitude_below_deg": 90.0,
        },
    },
    "ACCEPTABLE": {
        "description": "Raw ELP vs Horizons |Δλ| < 15° at |T| ≤ 1.0 cy; finite coords",
        "rules": {
            "max_abs_julian_century_tt": 1.0,
            "max_horizons_delta_lambda_deg": 15.0,
            "max_abs_horizons_delta_beta_deg": 15.0,
            "require_finite_distance": True,
            "require_abs_latitude_below_deg": 90.0,
        },
    },
    "UNSUPPORTED": {
        "description": "Catastrophic raw output or |T| > 1 cy with large Horizons divergence",
        "rules": {},
    },
}


def _load_horizons_moon(epoch_id: str) -> dict[str, float] | None:
    meta = DRIFT_VALIDATION_EPOCHS[epoch_id]
    horizons_dir = paths.horizons_drift_validation
    hz_file = horizons_dir / f"horizons_{epoch_id}.json"
    if not hz_file.is_file():
        legacy = meta.get("legacy_horizons_file")
        if legacy:
            hz_file = horizons_dir / legacy
    if not hz_file.is_file():
        return None
    data = json.loads(hz_file.read_text(encoding="utf-8"))
    moon_hz = data.get("bodies", {}).get("moon")
    if not moon_hz:
        return None
    ref = _body_from_json(moon_hz)
    return {
        "longitude_deg": ref.ecliptic_longitude_deg,
        "latitude_deg": ref.ecliptic_latitude_deg,
        "distance_au": ref.distance_au,
    }


def _coords_finite(stage_coords: dict[str, float]) -> bool:
    lat = abs(stage_coords["latitude_deg"])
    dist = stage_coords["distance_au"]
    return (
        dist > 0
        and lat < 90.0
        and all(
            isinstance(v, (int, float)) and abs(v) < 1e12
            for v in (
                stage_coords["longitude_deg"],
                stage_coords["latitude_deg"],
                dist,
            )
        )
    )


def _classify_with_criteria(
    T: float,
    criteria: dict[str, dict[str, Any]],
    *,
    parity_lam_arcsec: float | None = None,
    hz_delta: dict[str, float] | None = None,
    stage_coords: dict[str, float],
) -> str:
    if not _coords_finite(stage_coords):
        return "UNSUPPORTED"

    for tier in ("RECOMMENDED", "ACCEPTABLE"):
        rules = criteria[tier]["rules"]
        if abs(T) > rules["max_abs_julian_century_tt"]:
            continue
        if parity_lam_arcsec is not None:
            if abs(parity_lam_arcsec) > rules["max_oracle_imcce_delta_lambda_arcsec"]:
                continue
        if hz_delta is not None:
            if abs(hz_delta["delta_lambda_deg"]) > rules["max_horizons_delta_lambda_deg"]:
                continue
            if abs(hz_delta["delta_beta_deg"]) > rules["max_abs_horizons_delta_beta_deg"]:
                continue
        if abs(stage_coords["latitude_deg"]) >= rules["require_abs_latitude_below_deg"]:
            continue
        return tier
    return "UNSUPPORTED"


def build_elp_validity_window() -> dict[str, Any]:
    records: list[dict[str, Any]] = []
    imcce_tier_counts = {"RECOMMENDED": 0, "ACCEPTABLE": 0, "UNSUPPORTED": 0}
    horizons_tier_counts = {"RECOMMENDED": 0, "ACCEPTABLE": 0, "UNSUPPORTED": 0}

    for epoch_id, meta in DRIFT_VALIDATION_EPOCHS.items():
        t_atomic = mayan_seconds_since_epoch(datetime.fromisoformat(meta["utc_iso"]))
        T = julian_century_tt(t_atomic)
        scales = compute_time_scales(t_atomic)

        oracle_lon, oracle_lat, oracle_dist = elp2000_spherical_arcsec(T)  # type: ignore[misc]
        imcce_lon, imcce_lat, imcce_dist = compute_imcce_spherical_arcsec(T)  # type: ignore[misc]

        oracle_ladder = compute_transformation_ladder(
            oracle_lon, oracle_lat, oracle_dist, T, t_atomic
        )
        imcce_ladder = compute_transformation_ladder(
            imcce_lon, imcce_lat, imcce_dist, T, t_atomic
        )

        hz = _load_horizons_moon(epoch_id)
        raw_stage0 = oracle_ladder[STAGE_IDS[0]]
        stage5 = oracle_ladder[STAGE_IDS[-1]]
        raw_parity = parity_delta(raw_stage0, imcce_ladder[STAGE_IDS[0]])
        stage5_parity = parity_delta(stage5, imcce_ladder[STAGE_IDS[-1]])
        raw_hz = (
            horizons_delta(
                raw_stage0, hz["longitude_deg"], hz["latitude_deg"], hz["distance_au"]
            )
            if hz
            else None
        )
        stage5_hz = (
            horizons_delta(stage5, hz["longitude_deg"], hz["latitude_deg"], hz["distance_au"])
            if hz
            else None
        )

        imcce_tier = _classify_with_criteria(
            T,
            IMCCE_PARITY_CRITERIA,
            parity_lam_arcsec=raw_parity["delta_lambda_arcsec"],
            stage_coords=raw_stage0.as_dict(),
        )
        horizons_tier = _classify_with_criteria(
            T,
            HORIZONS_RAW_CRITERIA,
            hz_delta=raw_hz,
            stage_coords=raw_stage0.as_dict(),
        )
        imcce_tier_counts[imcce_tier] += 1
        horizons_tier_counts[horizons_tier] += 1

        records.append(
            {
                "epoch_id": epoch_id,
                "utc_iso": meta["utc_iso"],
                "julian_century_tt": T,
                "jd_tt": scales.jd_tt,
                "classification_imcce_parity": imcce_tier,
                "classification_horizons_raw": horizons_tier,
                "stage_0_raw_elp": {
                    "coordinates": raw_stage0.as_dict(),
                    "oracle_vs_imcce": raw_parity,
                    "horizons": raw_hz,
                },
                "stage_5_apparent": {
                    "coordinates": stage5.as_dict(),
                    "oracle_vs_imcce": stage5_parity,
                    "horizons": stage5_hz,
                },
                "error_growth": {
                    "raw_delta_lambda_deg": raw_hz["delta_lambda_deg"] if raw_hz else None,
                    "apparent_delta_lambda_deg": stage5_hz["delta_lambda_deg"] if stage5_hz else None,
                    "raw_parity_delta_lambda_arcsec": raw_parity["delta_lambda_arcsec"],
                    "stage5_parity_delta_lambda_arcsec": stage5_parity["delta_lambda_arcsec"],
                },
            }
        )

    return {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "phase": "phase12.2",
        "purpose": "Measured ELP validity vs Horizons across drift-validation epochs",
        "horizons_reference": "JPL Horizons DE441 (ECLIPTIC_OF_DATE apparent)",
        "evaluation_stages": {
            "imcce_parity": STAGE_IDS[0],
            "horizons_comparison": STAGE_IDS[0],
            "iau_pipeline_reference": STAGE_IDS[-1],
        },
        "classification_criteria": {
            "imcce_parity": IMCCE_PARITY_CRITERIA,
            "horizons_raw": HORIZONS_RAW_CRITERIA,
        },
        "tier_counts": {
            "imcce_parity": imcce_tier_counts,
            "horizons_raw": horizons_tier_counts,
        },
        "per_epoch": records,
        "explicit_failures": {
            "imcce_parity_unsupported": [
                r for r in records if r["classification_imcce_parity"] == "UNSUPPORTED"
            ],
            "horizons_raw_unsupported": [
                r for r in records if r["classification_horizons_raw"] == "UNSUPPORTED"
            ],
        },
        "note": (
            "IMCCE RECOMMENDED means implementation parity, not Horizons accuracy. "
            "Raw ELP (stage 0) is the meaningful Horizons comparison frame; applying the "
            "IAU p,q→precession→nutation ladder increases Horizons divergence (see ladder audit). "
            "Distant epochs (|T| > 1) show Poisson-series catastrophic growth — failures are shown."
        ),
    }


def write_elp_validity_window(path=None) -> str:
    out = path or paths.audits / "elp_validity_window.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    payload = build_elp_validity_window()
    out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return str(out)
