"""Phase 12.5 — shared Horizons drift loading for solar audits."""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from COSMOLOGY.observatory.external_reference import ExternalBodyReference, _body_from_json
from COSMOLOGY.reference.drift_epochs import DRIFT_VALIDATION_EPOCHS
from COSMOLOGY.time.atomic_time import mayan_seconds_since_epoch
from DATA.paths import paths

HISTORICAL_EPOCH_IDS: tuple[str, ...] = (
    "epoch_1600",
    "epoch_1700",
    "epoch_1800",
    "epoch_1900",
    "j2000",
    "epoch_2030",
    "epoch_2500",
    "epoch_3000",
)


def epoch_t_atomic(epoch_id: str) -> float:
    meta = DRIFT_VALIDATION_EPOCHS[epoch_id]
    return mayan_seconds_since_epoch(datetime.fromisoformat(meta["utc_iso"]))


def load_horizons_sun(epoch_id: str) -> ExternalBodyReference | None:
    meta = DRIFT_VALIDATION_EPOCHS[epoch_id]
    hz_file = paths.drift_validation_file(f"horizons_{epoch_id}.json")
    if not hz_file.is_file():
        legacy = meta.get("legacy_horizons_file")
        if legacy:
            hz_file = paths.drift_validation_file(legacy)
    if not hz_file.is_file():
        return None
    data = json.loads(hz_file.read_text(encoding="utf-8"))
    moon = data.get("bodies", {}).get("sun")
    if not moon:
        return None
    return _body_from_json(moon)


def load_horizons_earth_vector(epoch_id: str) -> dict[str, Any] | None:
    path = paths.drift_validation_vector_file(f"{epoch_id}.json")
    if not path.is_file():
        legacy = DRIFT_VALIDATION_EPOCHS[epoch_id].get("legacy_vectors_file")
        if legacy:
            path = paths.drift_validation_vector_file(legacy)
    if not path.is_file():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    return data.get("bodies", {}).get("earth")
