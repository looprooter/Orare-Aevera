"""Phase 11 machine-readable drift curve datasets."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from COSMOLOGY.accuracy.drift_audit import build_drift_audit
from COSMOLOGY.core.engine import CosmicEngine
from COSMOLOGY.ephemeris.vsop87 import VSOP87Backend
from COSMOLOGY.observatory.barycentric_validation import build_barycentric_validation_report
from COSMOLOGY.reference.drift_epochs import DRIFT_BODIES_VECTOR, DRIFT_VALIDATION_EPOCHS

from DATA.paths import paths

_CURVES_DIR = paths.audits / "drift_curves"


def build_drift_curves(
    engine: CosmicEngine | None = None,
    drift_audit: dict[str, Any] | None = None,
) -> dict[str, Path]:
    eng = engine or CosmicEngine(VSOP87Backend())
    audit = drift_audit or build_drift_audit(eng)
    _CURVES_DIR.mkdir(parents=True, exist_ok=True)
    epoch_order = list(DRIFT_VALIDATION_EPOCHS.keys())

    pos_curves: dict[str, list] = {b: [] for b in DRIFT_BODIES_VECTOR}
    vel_curves: dict[str, list] = {b: [] for b in DRIFT_BODIES_VECTOR}
    lunar: list = []
    bary: list = []

    for rec in sorted(
        audit["per_epoch_records"],
        key=lambda r: epoch_order.index(r["epoch_id"]) if r["epoch_id"] in epoch_order else 999,
    ):
        eid = rec["epoch_id"]
        if rec.get("body") == "moon" and rec.get("status") == "compared":
            lunar.append(
                {
                    "epoch_id": eid,
                    "utc_iso": rec["utc_iso"],
                    "delta_lambda_deg": rec.get("delta_lambda_deg"),
                    "delta_beta_deg": rec.get("delta_beta_deg"),
                    "delta_distance_au": rec.get("delta_distance_au"),
                }
            )
        body = rec.get("body")
        if body in DRIFT_BODIES_VECTOR or body == "earth":
            if isinstance(rec.get("position_error_km"), (int, float)):
                pos_curves.setdefault(body, []).append(
                    {
                        "epoch_id": eid,
                        "utc_iso": rec["utc_iso"],
                        "position_error_km": rec["position_error_km"],
                    }
                )
            if isinstance(rec.get("velocity_error_km_per_s"), (int, float)):
                vel_curves.setdefault(body, []).append(
                    {
                        "epoch_id": eid,
                        "utc_iso": rec["utc_iso"],
                        "velocity_error_km_per_s": rec["velocity_error_km_per_s"],
                    }
                )

    # Barycentric drift at overlap epochs
    try:
        bary_rep = build_barycentric_validation_report(eng)
        for eid in DRIFT_VALIDATION_EPOCHS:
            if eid not in bary_rep.get("epochs", {}):
                continue
            sun_ep = bary_rep["bodies"].get("sun", {}).get("epochs", {}).get(eid, {})
            earth_ep = bary_rep["bodies"].get("earth", {}).get("epochs", {}).get(eid, {})
            if sun_ep.get("position_error_km") is not None:
                bary.append(
                    {
                        "epoch_id": eid,
                        "utc_iso": DRIFT_VALIDATION_EPOCHS[eid]["utc_iso"],
                        "sun_position_error_km": sun_ep.get("position_error_km"),
                        "earth_barycentric_error_km": earth_ep.get("position_error_km"),
                    }
                )
    except Exception:
        pass

    outputs = {
        "planetary_position_drift.json": pos_curves,
        "planetary_velocity_drift.json": vel_curves,
        "lunar_drift.json": lunar,
        "barycentric_drift.json": bary,
    }
    written: dict[str, Path] = {}
    for name, data in outputs.items():
        payload = {
            "generated_utc": datetime.now(timezone.utc).isoformat(),
            "phase": "phase11",
            "data": data,
        }
        path = _CURVES_DIR / name
        path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        written[name] = path
    return written


def write_drift_curves(engine: CosmicEngine | None = None) -> dict[str, Path]:
    return build_drift_curves(engine)
