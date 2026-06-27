"""Phase 12.5 — solar apparent pipeline ladder vs Horizons."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from COSMOLOGY.observatory.solar_audit_common import epoch_t_atomic, load_horizons_sun
from COSMOLOGY.observatory.solar_pipeline_stages import (
    STAGE_IDS,
    STAGE_LABELS,
    compute_solar_pipeline,
    correction_magnitude,
    horizons_longitude_delta,
)
from COSMOLOGY.reference.drift_epochs import DRIFT_VALIDATION_EPOCHS
from DATA.paths import paths


def build_solar_apparent_pipeline() -> dict[str, Any]:
    per_epoch: list[dict[str, Any]] = []
    for epoch_id in DRIFT_VALIDATION_EPOCHS:
        t = epoch_t_atomic(epoch_id)
        meta = DRIFT_VALIDATION_EPOCHS[epoch_id]
        hz = load_horizons_sun(epoch_id)
        if not hz:
            continue
        ladder = compute_solar_pipeline(t)
        stages: list[dict[str, Any]] = []
        prev = None
        prev_hz_lam: float | None = None
        for sid in STAGE_IDS:
            stage = ladder[sid]
            hd = horizons_longitude_delta(stage, hz.ecliptic_longitude_deg, t)
            rec: dict[str, Any] = {
                "stage_id": sid,
                "label": STAGE_LABELS[sid],
                **stage.as_dict(),
                "horizons": {
                    "reference_longitude_deg": hz.ecliptic_longitude_deg,
                    **hd,
                },
            }
            if prev:
                rec["incremental_from_previous"] = correction_magnitude(prev, stage)
            if prev_hz_lam is not None:
                rec["horizons"]["delta_lambda_improvement_deg"] = abs(prev_hz_lam) - abs(
                    hd["delta_lambda_deg"]
                )
            prev_hz_lam = hd["delta_lambda_deg"]
            stages.append(rec)
            prev = stage

        per_epoch.append(
            {
                "epoch_id": epoch_id,
                "utc_iso": meta["utc_iso"],
                "year": meta.get("year"),
                "stages": stages,
            }
        )

    return {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "phase": "phase12.5",
        "purpose": "Solar apparent pipeline ladder vs Horizons DE441",
        "lineage": [
            "VSOP87 Earth heliocentric",
            "Geometric geocentric Sun (−Earth)",
            "Light-time distance",
            "Annual aberration (longitude)",
            "IAU 2006 precession → mean ecliptic of date",
            "IAU 2000B nutation → apparent ecliptic of date",
            "Production harmonization (J2000+aberration + Observatory precession/nutation)",
        ],
        "stages_documented": STAGE_LABELS,
        "per_epoch": per_epoch,
    }


def write_solar_apparent_pipeline(path=None) -> str:
    out = path or paths.audits / "solar_apparent_pipeline.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(build_solar_apparent_pipeline(), indent=2), encoding="utf-8")
    return str(out)
