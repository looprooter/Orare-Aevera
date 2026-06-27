"""Append-only barycentric accuracy history (Phase 10 baseline)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from COSMOLOGY.core.engine import CosmicEngine
from COSMOLOGY.ephemeris.vsop87 import VSOP87Backend
from COSMOLOGY.observatory.barycentric_validation import (
    VALIDATION_BODIES,
    VALIDATION_EPOCHS,
    build_barycentric_validation_report,
)
from COSMOLOGY.time.atomic_time import mayan_seconds_since_epoch

from DATA.paths import paths

PHASE_ID = "phase10"


def _phase10_entry(engine: CosmicEngine | None = None) -> dict[str, Any]:
    eng = engine or CosmicEngine(VSOP87Backend())
    validation = build_barycentric_validation_report(eng)
    records: list[dict[str, Any]] = []
    for epoch_id, utc_iso in VALIDATION_EPOCHS.items():
        t = mayan_seconds_since_epoch(datetime.fromisoformat(utc_iso))
        ssb_meta = validation["ssb_engine"].get(epoch_id, {})
        for body in VALIDATION_BODIES:
            epoch_data = (
                validation.get("bodies", {})
                .get(body, {})
                .get("epochs", {})
                .get(epoch_id, {})
            )
            records.append(
                {
                    "phase": PHASE_ID,
                    "epoch_id": epoch_id,
                    "utc_iso": utc_iso,
                    "t_atomic": t,
                    "body": body,
                    "position_error_km": epoch_data.get("position_error_km"),
                    "velocity_error_km_per_s": epoch_data.get("velocity_error_km_per_s"),
                    "delta_x_km": epoch_data.get("delta_x_km"),
                    "delta_y_km": epoch_data.get("delta_y_km"),
                    "delta_z_km": epoch_data.get("delta_z_km"),
                    "sun_distance_from_ssb_km": ssb_meta.get("sun_distance_from_ssb_km"),
                }
            )
    return {
        "phase": PHASE_ID,
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "reference": validation.get("reference"),
        "records": records,
    }


def write_barycentric_accuracy_history(engine: CosmicEngine | None = None) -> Path:
    paths.audits.mkdir(parents=True, exist_ok=True)
    out = paths.audits / "barycentric_accuracy_history.json"
    new_entry = _phase10_entry(engine)

    if out.exists():
        data = json.loads(out.read_text(encoding="utf-8"))
        entries: list[dict[str, Any]] = list(data.get("entries", []))
        replaced = False
        for i, entry in enumerate(entries):
            if entry.get("phase") == PHASE_ID:
                entries[i] = new_entry
                replaced = True
                break
        if not replaced:
            entries.append(new_entry)
        payload = {
            "artifact": "barycentric_accuracy_history",
            "note": "Append-only phase baselines; prior phases are never removed",
            "entries": entries,
        }
    else:
        payload = {
            "artifact": "barycentric_accuracy_history",
            "note": "Append-only phase baselines; prior phases are never removed",
            "entries": [new_entry],
        }

    out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return out
