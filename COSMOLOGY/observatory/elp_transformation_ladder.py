"""Phase 12.2 — ELP transformation ladder vs Horizons (diagnostic only)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from COSMOLOGY.ephemeris.elp2000_full import elp2000_spherical_arcsec
from COSMOLOGY.ephemeris.elp_imcce_reference import compute_imcce_spherical_arcsec
from COSMOLOGY.observatory.elp_parity import PARITY_EPOCH_SPECS, _t_from_epoch
from COSMOLOGY.observatory.elp_transform_stages import (
    STAGE_IDS,
    STAGE_LABELS,
    compute_transformation_ladder,
    correction_magnitude,
    horizons_delta,
    parity_delta,
)
from COSMOLOGY.observatory.external_reference import _body_from_json

from DATA.paths import paths

MISSION = (
    "Measure lunar coordinates after each cumulative transformation stage; "
    "compare against JPL Horizons DE441 without fitting or calibration."
)


def _load_horizons_moon(epoch_id: str) -> dict[str, float] | None:
    meta = PARITY_EPOCH_SPECS.get(epoch_id) or {}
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
        "frame": ref.frame,
    }


def build_elp_transformation_ladder() -> dict[str, Any]:
    records: list[dict[str, Any]] = []
    stage_improvements: dict[str, list[float]] = {sid: [] for sid in STAGE_IDS[1:]}

    for epoch_id in PARITY_EPOCH_SPECS:
        t_atomic, T, meta = _t_from_epoch(epoch_id)
        hz = _load_horizons_moon(epoch_id)

        oracle_lon, oracle_lat, oracle_dist = elp2000_spherical_arcsec(T)  # type: ignore[misc]
        imcce_lon, imcce_lat, imcce_dist = compute_imcce_spherical_arcsec(T)  # type: ignore[misc]

        oracle_ladder = compute_transformation_ladder(
            oracle_lon, oracle_lat, oracle_dist, T, t_atomic
        )
        imcce_ladder = compute_transformation_ladder(
            imcce_lon, imcce_lat, imcce_dist, T, t_atomic
        )

        stages: list[dict[str, Any]] = []
        prev_hz_lam: float | None = None
        for sid in STAGE_IDS:
            o_stage = oracle_ladder[sid]
            i_stage = imcce_ladder[sid]
            stage_rec: dict[str, Any] = {
                "stage_id": sid,
                "label": STAGE_LABELS[sid],
                "oracle": o_stage.as_dict(),
                "imcce": i_stage.as_dict(),
                "oracle_vs_imcce": parity_delta(o_stage, i_stage),
            }
            idx = STAGE_IDS.index(sid)
            if idx > 0:
                prev_sid = STAGE_IDS[idx - 1]
                stage_rec["incremental_correction"] = {
                    "oracle": correction_magnitude(oracle_ladder[prev_sid], o_stage),
                    "imcce": correction_magnitude(imcce_ladder[prev_sid], i_stage),
                }
            if hz:
                hd = horizons_delta(
                    o_stage, hz["longitude_deg"], hz["latitude_deg"], hz["distance_au"]
                )
                stage_rec["horizons"] = {
                    "reference": hz,
                    **hd,
                }
                if prev_hz_lam is not None:
                    improvement = abs(prev_hz_lam) - abs(hd["delta_lambda_deg"])
                    stage_rec["horizons"]["delta_lambda_improvement_deg"] = improvement
                    stage_rec["horizons"]["delta_lambda_degradation_deg"] = -improvement
                    stage_improvements[sid].append(improvement)
                prev_hz_lam = hd["delta_lambda_deg"]
            stages.append(stage_rec)

        records.append({**meta, "stages": stages})

    dominant_stage = None
    best_mean = float("-inf")
    for sid in STAGE_IDS[1:]:
        vals = stage_improvements[sid]
        if not vals:
            continue
        mean_imp = sum(vals) / len(vals)
        if mean_imp > best_mean:
            best_mean = mean_imp
            dominant_stage = sid

    return {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "phase": "phase12.2",
        "mission": MISSION,
        "horizons_reference": "JPL Horizons DE441 drift-validation exports (ECLIPTIC_OF_DATE apparent)",
        "stages_documented": {sid: STAGE_LABELS[sid] for sid in STAGE_IDS},
        "per_epoch": records,
        "summary": {
            "epochs_with_horizons": sum(1 for r in records if any("horizons" in s for s in r["stages"])),
            "mean_delta_lambda_improvement_by_stage": {
                sid: (sum(stage_improvements[sid]) / len(stage_improvements[sid]))
                if stage_improvements[sid]
                else None
                for sid in STAGE_IDS[1:]
            },
            "dominant_horizons_reduction_stage": dominant_stage,
            "dominant_stage_label": STAGE_LABELS.get(dominant_stage or "", ""),
        },
        "note": (
            "Stages are cumulative. Stage 4 applies Meeus annual aberration as a diagnostic "
            "longitude hook for geocentric Moon; Horizons uses full relativistic/light-time "
            "apparent pipeline. No coefficient fitting applied."
        ),
    }


def write_elp_transformation_ladder(path=None) -> str:
    out = path or paths.audits / "elp_transformation_ladder.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    payload = build_elp_transformation_ladder()
    out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return str(out)
