"""Phase 12.2 — per-correction Horizons delta breakdown (expanded from Phase 12.1)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from COSMOLOGY.ephemeris.elp2000_full import elp2000_spherical_arcsec
from COSMOLOGY.observatory.elp_parity import PARITY_EPOCH_SPECS, _t_from_epoch
from COSMOLOGY.observatory.elp_transform_stages import (
    STAGE_IDS,
    STAGE_LABELS,
    compute_transformation_ladder,
    correction_magnitude,
    horizons_delta,
)
from COSMOLOGY.observatory.external_reference import _body_from_json

from DATA.paths import paths

CORRECTION_STAGES = (
    ("pq_rotation", "stage_1_pq_rotation", "stage_0_raw_elp"),
    ("precession", "stage_2_precession", "stage_1_pq_rotation"),
    ("nutation", "stage_3_nutation", "stage_2_precession"),
    ("aberration", "stage_4_aberration", "stage_3_nutation"),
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
    }


def build_elp_correction_breakdown() -> dict[str, Any]:
    per_epoch: list[dict[str, Any]] = []
    aggregate: dict[str, dict[str, list[float]]] = {
        name: {
            "correction_lambda_arcsec": [],
            "horizons_improvement_deg": [],
            "horizons_degradation_deg": [],
        }
        for name, _, _ in CORRECTION_STAGES
    }

    for epoch_id in PARITY_EPOCH_SPECS:
        t_atomic, T, meta = _t_from_epoch(epoch_id)
        hz = _load_horizons_moon(epoch_id)
        lon, lat, dist = elp2000_spherical_arcsec(T)  # type: ignore[misc]
        ladder = compute_transformation_ladder(lon, lat, dist, T, t_atomic)

        corrections: list[dict[str, Any]] = []
        for corr_name, stage_id, prev_id in CORRECTION_STAGES:
            prev = ladder[prev_id]
            curr = ladder[stage_id]
            mag = correction_magnitude(prev, curr)
            entry: dict[str, Any] = {
                "correction": corr_name,
                "stage_id": stage_id,
                "label": STAGE_LABELS[stage_id],
                "absolute_correction": mag,
            }
            if hz:
                prev_hz = horizons_delta(
                    prev, hz["longitude_deg"], hz["latitude_deg"], hz["distance_au"]
                )
                curr_hz = horizons_delta(
                    curr, hz["longitude_deg"], hz["latitude_deg"], hz["distance_au"]
                )
                improvement = abs(prev_hz["delta_lambda_deg"]) - abs(
                    curr_hz["delta_lambda_deg"]
                )
                entry["horizons_before"] = prev_hz
                entry["horizons_after"] = curr_hz
                entry["horizons_delta_lambda_improvement_deg"] = improvement
                entry["horizons_delta_lambda_degradation_deg"] = -improvement
                aggregate[corr_name]["correction_lambda_arcsec"].append(
                    abs(mag["delta_lambda_arcsec"])
                )
                aggregate[corr_name]["horizons_improvement_deg"].append(improvement)
                aggregate[corr_name]["horizons_degradation_deg"].append(-improvement)
            corrections.append(entry)

        per_epoch.append({**meta, "corrections": corrections})

    summary: dict[str, Any] = {}
    dominant = None
    best_mean = float("-inf")
    for corr_name, _, _ in CORRECTION_STAGES:
        vals = aggregate[corr_name]["horizons_improvement_deg"]
        mean_corr = (
            sum(aggregate[corr_name]["correction_lambda_arcsec"]) / len(vals)
            if vals
            else None
        )
        mean_imp = sum(vals) / len(vals) if vals else None
        summary[corr_name] = {
            "mean_absolute_correction_lambda_arcsec": mean_corr,
            "mean_horizons_delta_lambda_improvement_deg": mean_imp,
            "epochs_measured": len(vals),
        }
        if mean_imp is not None and mean_imp > best_mean:
            best_mean = mean_imp
            dominant = corr_name

    return {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "phase": "phase12.2",
        "purpose": (
            "Expanded correction audit: absolute magnitude and Horizons delta "
            "improvement/degradation per transformation"
        ),
        "corrections_audited": [c[0] for c in CORRECTION_STAGES],
        "phase_12_1_note": (
            "Phase 12.1 elp_correction_audit.json documented implementation status; "
            "this artifact adds measured magnitudes and Horizons impact."
        ),
        "per_epoch": per_epoch,
        "summary": summary,
        "dominant_missing_correction": dominant,
        "conclusion": (
            f"Measured Horizons longitude reduction is dominated by '{dominant}' "
            f"when improvement is positive; negative improvement indicates frame mismatch "
            f"at that stage rather than correction error."
            if dominant
            else "Insufficient Horizons coverage for dominance ranking."
        ),
    }


def write_elp_correction_breakdown(path=None) -> str:
    out = path or paths.audits / "elp_correction_breakdown.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    payload = build_elp_correction_breakdown()
    out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return str(out)
