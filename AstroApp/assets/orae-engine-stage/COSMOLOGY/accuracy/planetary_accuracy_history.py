"""Planetary accuracy history artifact (Phase 9)."""

from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from COSMOLOGY.accuracy.report import VALIDATION_EPOCHS, _engine_body, _load_horizons_epoch
from COSMOLOGY.core.engine import CosmicEngine
from COSMOLOGY.ephemeris.vsop87 import VSOP87Backend
from COSMOLOGY.observatory.crosscheck import compare_body
from COSMOLOGY.observatory.vector_validation import (
    EPOCHS as VECTOR_EPOCHS,
    build_vector_validation_report,
)
from COSMOLOGY.time.atomic_time import mayan_seconds_since_epoch
from DATA.paths import paths

PLANETS = (
    "mercury",
    "venus",
    "mars",
    "jupiter",
    "saturn",
    "uranus",
    "neptune",
)

_EPOCH_MAP = {
    "j2000": "j2000",
    "oracle_epoch": "oracle_epoch",
    "winter_solstice_2012": "winter_solstice_2012",
    "blue_moon_2026": "blue_moon_2026",
    "epoch_1900": "epoch_1900",
    "epoch_2030": "epoch_2030",
}


def build_planetary_accuracy_history(engine: CosmicEngine | None = None) -> dict[str, Any]:
    eng = engine or CosmicEngine(VSOP87Backend())
    vector_rep = build_vector_validation_report(eng)
    records: list[dict[str, Any]] = []

    for epoch_id, meta in VALIDATION_EPOCHS.items():
        if epoch_id not in _EPOCH_MAP:
            continue
        utc = datetime.fromisoformat(meta["utc_iso"])
        t = mayan_seconds_since_epoch(utc)
        ext_map = _load_horizons_epoch(epoch_id)

        for body in PLANETS:
            ext = ext_map.get(body)
            computed = _engine_body(eng, t, body)
            delta_lambda = None
            if ext and computed:
                xc = compare_body(
                    body,
                    {
                        "ecliptic_longitude_deg": computed.ecliptic_longitude_deg,
                        "ecliptic_latitude_deg": computed.ecliptic_latitude_deg,
                        "distance_au": computed.distance_au,
                        "frame": computed.frame.value,
                    },
                    ext,
                    "NASA/JPL Horizons DE441",
                    t,
                )
                delta_lambda = float(xc["delta_lambda"])

            vec_epoch = vector_rep["bodies"].get(body, {}).get("epochs", {}).get(epoch_id, {})
            records.append(
                {
                    "phase": "phase9",
                    "epoch_id": epoch_id,
                    "epoch_label": meta.get("label", epoch_id),
                    "utc_iso": meta["utc_iso"],
                    "body": body,
                    "delta_lambda_deg": delta_lambda,
                    "position_error_km": vec_epoch.get("position_error_km"),
                    "velocity_error_km_per_s": vec_epoch.get("velocity_error_km_per_s"),
                }
            )

    return {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "phase": "phase9",
        "reference": "NASA/JPL Horizons DE441 frozen DATA/horizons",
        "note": "Geocentric delta_lambda; heliocentric vector errors from vector_validation",
        "epochs": list(_EPOCH_MAP.keys()),
        "records": records,
    }


def write_planetary_accuracy_history(engine: CosmicEngine | None = None) -> Path:
    paths.audits.mkdir(parents=True, exist_ok=True)
    out = paths.audits / "planetary_accuracy_history.json"
    out.write_text(
        json.dumps(build_planetary_accuracy_history(engine), indent=2) + "\n",
        encoding="utf-8",
    )
    return out
