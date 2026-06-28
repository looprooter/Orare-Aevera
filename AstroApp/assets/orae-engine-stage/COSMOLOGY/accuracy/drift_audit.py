"""Phase 11 planetary drift audit vs frozen drift_validation Horizons data."""

from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from COSMOLOGY.accuracy.report import (
    METRICS,
    MetricStats,
    _body_to_computed_dict,
    _engine_body,
    _metric_stats,
)
from COSMOLOGY.astronomy.meeus_ch47_tables import KM_PER_AU
from COSMOLOGY.core.engine import CosmicEngine
from COSMOLOGY.ephemeris.vsop87 import VSOP87Backend
from COSMOLOGY.observatory.crosscheck import compare_body
from COSMOLOGY.observatory.external_reference import ExternalBodyReference, _body_from_json
from COSMOLOGY.reference.drift_epochs import (
    DRIFT_BODIES_ALL,
    DRIFT_BODIES_VECTOR,
    DRIFT_VALIDATION_EPOCHS,
    POSITION_THRESHOLDS_KM,
)
from COSMOLOGY.time.atomic_time import mayan_seconds_since_epoch

from DATA.paths import paths

_DRIFT_DIR = paths.horizons_drift_validation
_VECTORS_DIR = _DRIFT_DIR / "vectors"


def _load_drift_horizons(epoch_id: str) -> dict[str, ExternalBodyReference]:
    path = _DRIFT_DIR / f"horizons_{epoch_id}.json"
    if not path.is_file():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    return {n: _body_from_json(b) for n, b in data.get("bodies", {}).items()}


def _load_drift_vectors(epoch_id: str, body: str) -> dict[str, Any] | None:
    path = _VECTORS_DIR / f"{epoch_id}.json"
    if not path.is_file():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    return data.get("bodies", {}).get(body)


def _vector_errors(engine: CosmicEngine, t: float, body: str, ext: dict[str, Any]) -> tuple[float | None, float | None]:
    st = engine.compute_planet_state(body, t).to_body_position()
    if st.velocity_au_per_day is None:
        return None, None
    ex = ext["position"]
    ev = ext.get("velocity") or {}
    dx = (st.position_au.x - ex["x"]) * KM_PER_AU
    dy = (st.position_au.y - ex["y"]) * KM_PER_AU
    dz = (st.position_au.z - ex["z"]) * KM_PER_AU
    pos_err = math.sqrt(dx * dx + dy * dy + dz * dz)
    vel_err = None
    if ev:
        dvx = st.velocity_au_per_day.x - float(ev.get("vx", 0.0))
        dvy = st.velocity_au_per_day.y - float(ev.get("vy", 0.0))
        dvz = st.velocity_au_per_day.z - float(ev.get("vz", 0.0))
        err_au_day = math.sqrt(dvx * dvx + dvy * dvy + dvz * dvz)
        vel_err = err_au_day * KM_PER_AU / 86400.0
    return pos_err, vel_err


def _summary_for_metric(
    records: list[dict[str, Any]],
    field: str,
) -> dict[str, Any] | None:
    values: list[tuple[str, float]] = []
    for rec in records:
        v = rec.get(field)
        if isinstance(v, (int, float)) and math.isfinite(v):
            values.append((rec["epoch_id"], float(v)))
    if not values:
        return None
    nums = [v for _, v in values]
    epoch_max = max(values, key=lambda x: abs(x[1]))[0]
    n = len(nums)
    mean = sum(nums) / n
    rms = math.sqrt(sum(v * v for v in nums) / n)
    return {
        "mean": mean,
        "rms": rms,
        "max": max(nums, key=abs),
        "max_abs": max(abs(v) for v in nums),
        "epoch_of_max": epoch_max,
        "n": n,
    }


def build_drift_audit(engine: CosmicEngine | None = None) -> dict[str, Any]:
    eng = engine or CosmicEngine(VSOP87Backend())
    per_epoch_records: list[dict[str, Any]] = []
    by_body: dict[str, list[dict[str, Any]]] = {b: [] for b in DRIFT_BODIES_ALL}

    for epoch_id, meta in DRIFT_VALIDATION_EPOCHS.items():
        utc = datetime.fromisoformat(meta["utc_iso"])
        t = mayan_seconds_since_epoch(utc)
        ext_map = _load_drift_horizons(epoch_id)

        for body in DRIFT_BODIES_ALL:
            rec: dict[str, Any] = {
                "epoch_id": epoch_id,
                "utc_iso": meta["utc_iso"],
                "year": meta.get("year"),
                "body": body,
                "t_atomic": t,
            }
            if body == "earth":
                ext_v = _load_drift_vectors(epoch_id, "earth")
                if ext_v:
                    pos_err, vel_err = _vector_errors(eng, t, "earth", ext_v)
                    rec["position_error_km"] = pos_err
                    rec["velocity_error_km_per_s"] = vel_err
                    rec["status"] = "vector_only"
                else:
                    rec["status"] = "no_reference"
                per_epoch_records.append(rec)
                by_body[body].append(rec)
                continue

            ext = ext_map.get(body)
            computed = _engine_body(eng, t, body)
            if computed is None:
                rec["status"] = "not_implemented"
                per_epoch_records.append(rec)
                by_body[body].append(rec)
                continue
            if ext is None:
                rec["status"] = "no_reference"
                per_epoch_records.append(rec)
                by_body[body].append(rec)
                continue

            xc = compare_body(
                body,
                _body_to_computed_dict(computed),
                ext,
                "NASA/JPL Horizons DE441",
                t,
            )
            rec["delta_lambda_deg"] = float(xc["delta_lambda"])
            rec["delta_beta_deg"] = float(xc["delta_beta"])
            rec["delta_distance_au"] = float(xc["delta_distance"])
            rec["status"] = "compared"

            if body in DRIFT_BODIES_VECTOR:
                ext_v = _load_drift_vectors(epoch_id, body)
                if ext_v:
                    pos_err, vel_err = _vector_errors(eng, t, body, ext_v)
                    rec["position_error_km"] = pos_err
                    rec["velocity_error_km_per_s"] = vel_err

            per_epoch_records.append(rec)
            by_body[body].append(rec)

    summary_by_body: dict[str, Any] = {}
    for body, recs in by_body.items():
        compared = [r for r in recs if r.get("status") == "compared" or r.get("status") == "vector_only"]
        summary_by_body[body] = {
            "delta_lambda_deg": _summary_for_metric(compared, "delta_lambda_deg"),
            "delta_beta_deg": _summary_for_metric(compared, "delta_beta_deg"),
            "delta_distance_au": _summary_for_metric(compared, "delta_distance_au"),
            "position_error_km": _summary_for_metric(compared, "position_error_km"),
            "velocity_error_km_per_s": _summary_for_metric(compared, "velocity_error_km_per_s"),
            "epochs_compared": len(compared),
        }

    return {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "phase": "phase11",
        "reference": "NASA/JPL Horizons DE441 frozen DATA/horizons/drift_validation",
        "comparison_note": "Validation only — no calibration applied",
        "epochs": {eid: m for eid, m in DRIFT_VALIDATION_EPOCHS.items()},
        "per_epoch_records": per_epoch_records,
        "summary_by_body": summary_by_body,
    }


def build_accuracy_envelope(drift_audit: dict[str, Any] | None = None) -> dict[str, Any]:
    audit = drift_audit or build_drift_audit()
    envelope: dict[str, Any] = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "phase": "phase11",
        "thresholds_km": list(POSITION_THRESHOLDS_KM),
        "note": "Based on heliocentric position_error_km from drift_audit",
        "bodies": {},
    }

    epoch_order = list(DRIFT_VALIDATION_EPOCHS.keys())

    for body in DRIFT_BODIES_VECTOR + ("earth",):
        records = [
            r
            for r in audit["per_epoch_records"]
            if r.get("body") == body and isinstance(r.get("position_error_km"), (int, float))
        ]
        records.sort(key=lambda r: epoch_order.index(r["epoch_id"]) if r["epoch_id"] in epoch_order else 999)
        errs = [(r["epoch_id"], r["utc_iso"], float(r["position_error_km"])) for r in records]
        body_env: dict[str, Any] = {"position_errors_by_epoch": errs}
        if not errs:
            body_env["status"] = "no_vector_data"
            envelope["bodies"][body] = body_env
            continue

        max_err = max(e for _, _, e in errs)
        body_env["max_error_km"] = max_err
        body_env["max_epoch_id"] = max(errs, key=lambda x: x[2])[0]

        for threshold in POSITION_THRESHOLDS_KM:
            key = f"threshold_{threshold}_km"
            exceeded = [(eid, iso, e) for eid, iso, e in errs if e > threshold]
            if not exceeded:
                body_env[key] = {
                    "never_exceeded": True,
                    "max_epoch_tested": errs[-1][0],
                    "max_error_km": max_err,
                }
            else:
                first = exceeded[0]
                body_env[key] = {
                    "never_exceeded": False,
                    "first_exceeded_at": first[0],
                    "utc_iso_at_crossing": first[1],
                    "error_km_at_crossing": first[2],
                }
                # Latest epoch still below threshold
                below = [e for e in errs if e[2] <= threshold]
                if below:
                    body_env[key]["last_epoch_below_km"] = below[-1][0]

        envelope["bodies"][body] = body_env

    return envelope


def write_drift_audit(engine: CosmicEngine | None = None) -> Path:
    paths.audits.mkdir(parents=True, exist_ok=True)
    audit = build_drift_audit(engine)
    out = paths.audits / "drift_audit.json"
    out.write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
    return out


def write_accuracy_envelope(engine: CosmicEngine | None = None) -> Path:
    paths.audits.mkdir(parents=True, exist_ok=True)
    audit = build_drift_audit(engine)
    payload = build_accuracy_envelope(audit)
    out = paths.audits / "accuracy_envelope.json"
    out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return out
