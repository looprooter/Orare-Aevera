"""Append Phase 11 entries to accuracy history artifacts."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from COSMOLOGY.accuracy.drift_audit import build_drift_audit
from COSMOLOGY.core.engine import CosmicEngine
from COSMOLOGY.ephemeris.vsop87 import VSOP87Backend
from COSMOLOGY.observatory.barycentric_validation import build_barycentric_validation_report
from COSMOLOGY.reference.drift_epochs import DRIFT_VALIDATION_EPOCHS

from DATA.paths import paths

PHASE_ID = "phase11"


def _append_entry(path: Path, new_entry: dict[str, Any]) -> None:
    if path.exists():
        data = json.loads(path.read_text(encoding="utf-8"))
        if "entries" in data:
            entries: list = list(data["entries"])
        else:
            # Legacy single-phase file — preserve as prior entry
            entries = [data] if data.get("phase") else []
        replaced = False
        for i, entry in enumerate(entries):
            if entry.get("phase") == PHASE_ID:
                entries[i] = new_entry
                replaced = True
                break
        if not replaced:
            entries.append(new_entry)
        payload = {
            "artifact": path.stem,
            "note": "Append-only phase baselines; prior phases are never removed",
            "entries": entries,
        }
    else:
        payload = {
            "artifact": path.stem,
            "note": "Append-only phase baselines; prior phases are never removed",
            "entries": [new_entry],
        }
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def build_phase11_planetary_history(engine: CosmicEngine | None = None) -> dict[str, Any]:
    eng = engine or CosmicEngine(VSOP87Backend())
    drift = build_drift_audit(eng)
    records: list[dict[str, Any]] = []
    for rec in drift["per_epoch_records"]:
        if rec.get("body") not in (
            "mercury",
            "venus",
            "mars",
            "jupiter",
            "saturn",
            "uranus",
            "neptune",
        ):
            continue
        records.append(
            {
                "phase": PHASE_ID,
                "epoch_id": rec["epoch_id"],
                "utc_iso": rec["utc_iso"],
                "body": rec["body"],
                "delta_lambda_deg": rec.get("delta_lambda_deg"),
                "position_error_km": rec.get("position_error_km"),
                "velocity_error_km_per_s": rec.get("velocity_error_km_per_s"),
            }
        )
    return {
        "phase": PHASE_ID,
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "reference": drift.get("reference"),
        "epochs": list(DRIFT_VALIDATION_EPOCHS.keys()),
        "records": records,
    }


def build_phase11_barycentric_history(engine: CosmicEngine | None = None) -> dict[str, Any]:
    eng = engine or CosmicEngine(VSOP87Backend())
    validation = build_barycentric_validation_report(eng)
    records: list[dict[str, Any]] = []
    for epoch_id in DRIFT_VALIDATION_EPOCHS:
        if epoch_id not in validation.get("epochs", {}):
            continue
        ssb_meta = validation["ssb_engine"].get(epoch_id, {})
        for body in ("sun", "earth", "jupiter", "saturn"):
            ep = (
                validation.get("bodies", {})
                .get(body, {})
                .get("epochs", {})
                .get(epoch_id, {})
            )
            if ep.get("position_error_km") is None:
                continue
            records.append(
                {
                    "phase": PHASE_ID,
                    "epoch_id": epoch_id,
                    "body": body,
                    "position_error_km": ep.get("position_error_km"),
                    "velocity_error_km_per_s": ep.get("velocity_error_km_per_s"),
                    "sun_distance_from_ssb_km": ssb_meta.get("sun_distance_from_ssb_km"),
                }
            )
    return {
        "phase": PHASE_ID,
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "reference": validation.get("reference"),
        "records": records,
    }


def write_planetary_accuracy_history_phase11(engine: CosmicEngine | None = None) -> Path:
    paths.audits.mkdir(parents=True, exist_ok=True)
    out = paths.audits / "planetary_accuracy_history.json"
    _append_entry(out, build_phase11_planetary_history(engine))
    return out


def write_barycentric_accuracy_history_phase11(engine: CosmicEngine | None = None) -> Path:
    paths.audits.mkdir(parents=True, exist_ok=True)
    out = paths.audits / "barycentric_accuracy_history.json"
    _append_entry(out, build_phase11_barycentric_history(engine))
    return out
