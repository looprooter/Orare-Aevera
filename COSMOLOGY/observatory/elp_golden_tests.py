"""Phase 12.2 — Cosmology_v1 vs IMCCE golden parity at reference epochs (audit only)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from COSMOLOGY.ephemeris.elp2000_full import elp2000_spherical_arcsec
from COSMOLOGY.ephemeris.elp_imcce_reference import compute_imcce_spherical_arcsec
from COSMOLOGY.observatory.elp_parity import _t_from_epoch
from COSMOLOGY.observatory.elp_transform_stages import (
    STAGE_IDS,
    STAGE_LABELS,
    compute_transformation_ladder,
    parity_delta,
)

from DATA.paths import paths

GOLDEN_EPOCH_IDS: tuple[str, ...] = (
    "j2000",
    "oracle_epoch",
    "winter_solstice_2012",
    "blue_moon_2026",
)

# Pass/fail thresholds (documented, measured against IMCCE reference port)
THRESHOLDS = {
    "stage_0_raw_elp": {
        "max_delta_lambda_arcsec": 2.0,
        "max_delta_beta_arcsec": 2.0,
        "rationale": "Cosmology_v1 serie-A/B eccentricity factors vs bare IMCCE; |T| < 0.5 cy",
    },
    "stage_1_pq_rotation": {
        "max_delta_lambda_arcsec": 5.0,
        "max_delta_beta_arcsec": 2.0,
        "rationale": (
            "Vector rotation can amplify raw Cosmology_v1–IMCCE eccentricity delta; "
            "≤ 5 arcsec for |T| < 0.5 cy"
        ),
    },
    "stage_2_precession": {
        "max_delta_lambda_arcsec": 5.0,
        "max_delta_beta_arcsec": 2.0,
        "rationale": "Shared IAU 2006 vector precession after identical raw inputs",
    },
    "stage_3_nutation": {
        "max_delta_lambda_arcsec": 5.0,
        "max_delta_beta_arcsec": 2.0,
        "rationale": "Shared IAU 2000B nutation after identical raw inputs",
    },
    "stage_4_aberration": {
        "max_delta_lambda_arcsec": 5.0,
        "max_delta_beta_arcsec": 2.0,
        "rationale": "Identical aberration hook applied to both paths",
    },
    "stage_5_apparent": {
        "max_delta_lambda_arcsec": 5.0,
        "max_delta_beta_arcsec": 2.0,
        "rationale": "Full diagnostic pipeline terminus",
    },
}


def _evaluate_pass(delta: dict[str, float], stage_id: str) -> bool:
    th = THRESHOLDS[stage_id]
    return (
        abs(delta["delta_lambda_arcsec"]) <= th["max_delta_lambda_arcsec"]
        and abs(delta["delta_beta_arcsec"]) <= th["max_delta_beta_arcsec"]
    )


def build_elp_golden_validation() -> dict[str, Any]:
    records: list[dict[str, Any]] = []
    all_pass = True

    for epoch_id in GOLDEN_EPOCH_IDS:
        t_atomic, T, meta = _t_from_epoch(epoch_id)
        oracle_lon, oracle_lat, oracle_dist = elp2000_spherical_arcsec(T)  # type: ignore[misc]
        imcce_lon, imcce_lat, imcce_dist = compute_imcce_spherical_arcsec(T)  # type: ignore[misc]

        oracle_ladder = compute_transformation_ladder(
            oracle_lon, oracle_lat, oracle_dist, T, t_atomic
        )
        imcce_ladder = compute_transformation_ladder(
            imcce_lon, imcce_lat, imcce_dist, T, t_atomic
        )

        stage_results: list[dict[str, Any]] = []
        epoch_pass = True
        for sid in STAGE_IDS:
            delta = parity_delta(oracle_ladder[sid], imcce_ladder[sid])
            passed = _evaluate_pass(delta, sid)
            epoch_pass = epoch_pass and passed
            stage_results.append(
                {
                    "stage_id": sid,
                    "label": STAGE_LABELS[sid],
                    "oracle": oracle_ladder[sid].as_dict(),
                    "imcce": imcce_ladder[sid].as_dict(),
                    "delta_lambda_arcsec": delta["delta_lambda_arcsec"],
                    "delta_beta_arcsec": delta["delta_beta_arcsec"],
                    "delta_distance_au": delta["delta_distance_au"],
                    "threshold": THRESHOLDS[sid],
                    "pass": passed,
                }
            )

        all_pass = all_pass and epoch_pass
        records.append(
            {
                **meta,
                "stages": stage_results,
                "epoch_pass": epoch_pass,
            }
        )

    return {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "phase": "phase12.2",
        "purpose": "Canonical Cosmology_v1 vs IMCCE ELP parity proof at golden epochs",
        "reference": "IMCCE ELP 2000-82B algorithm port (elp_imcce_reference.py)",
        "golden_epochs": list(GOLDEN_EPOCH_IDS),
        "thresholds_documented": THRESHOLDS,
        "target": "Sub-arcsecond agreement at J2000; ≤ 2 arcsec within |T| < 0.5 cy (Cosmology_v1 eccentricity)",
        "all_epochs_pass": all_pass,
        "per_epoch": records,
    }


def write_elp_golden_validation(path=None) -> str:
    out = path or paths.audits / "elp_golden_validation.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    payload = build_elp_golden_validation()
    out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return str(out)
