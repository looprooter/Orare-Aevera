"""Heliocentric vector validation vs Horizons (Observatory only)."""

from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from COSMOLOGY.astronomy.meeus_ch47_tables import KM_PER_AU
from COSMOLOGY.core.engine import CosmicEngine
from COSMOLOGY.ephemeris.vsop87 import VSOP87Backend
from COSMOLOGY.time.atomic_time import mayan_seconds_since_epoch
from COSMOLOGY.utils.constants import PLANETS

from DATA.paths import paths as data_paths

_OBS = Path(__file__).resolve().parent
_VECTORS_DIR = data_paths.horizons_vectors

PLANETS_HELIO = ("mercury", "venus", "earth", "mars", "jupiter", "saturn", "uranus", "neptune")

EPOCHS = {
    "j2000": "2000-01-01T12:00:00+00:00",
    "oracle_epoch": "2012-12-21T11:11:37+00:00",
    "winter_solstice_2012": "2012-12-21T11:11:37.627000+00:00",
    "blue_moon_2026": "2026-05-31T08:45:12.463000+00:00",
    "epoch_1900": "1900-01-01T12:00:00+00:00",
    "epoch_2030": "2030-01-01T12:00:00+00:00",
}


def _load_horizons_vector(epoch_id: str, body: str) -> dict[str, Any] | None:
    path = _VECTORS_DIR / f"{epoch_id}.json"
    if not path.exists():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    return data.get("bodies", {}).get(body)


def _engine_heliocentric_body(engine: CosmicEngine, t: float, body: str) -> Any:
    return engine.compute_planet_state(body, t).to_body_position()


def build_vector_validation_report(engine: CosmicEngine | None = None) -> dict[str, Any]:
    eng = engine or CosmicEngine(VSOP87Backend())
    report: dict[str, Any] = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "reference": "NASA/JPL Horizons DE441 heliocentric J2000 vectors",
        "units": {
            "position": "AU (engine) vs AU (Horizons)",
            "position_error": "km",
            "velocity_error": "km/s",
        },
        "epochs": EPOCHS,
        "bodies": {},
    }

    for body in PLANETS_HELIO:
        body_rep: dict[str, Any] = {"epochs": {}}
        for epoch_id, utc_iso in EPOCHS.items():
            ext = _load_horizons_vector(epoch_id, body)
            if ext is None:
                body_rep["epochs"][epoch_id] = {"status": "no_horizons_vector"}
                continue
            t = mayan_seconds_since_epoch(datetime.fromisoformat(utc_iso))
            comp = _engine_heliocentric_body(eng, t, body)
            if comp.velocity_au_per_day is None:
                body_rep["epochs"][epoch_id] = {"status": "no_engine_velocity"}
                continue

            ex = ext["position"]
            ev = ext.get("velocity") or {}
            dx = (comp.position_au.x - ex["x"]) * KM_PER_AU
            dy = (comp.position_au.y - ex["y"]) * KM_PER_AU
            dz = (comp.position_au.z - ex["z"]) * KM_PER_AU
            pos_err_km = math.sqrt(dx * dx + dy * dy + dz * dz)

            vel_err_km_s = None
            if ev:
                # Horizons VECTORS with OUT_UNITS=AU-D: velocity in AU/day (see file provenance)
                dvx = comp.velocity_au_per_day.x - float(ev.get("vx", 0.0))
                dvy = comp.velocity_au_per_day.y - float(ev.get("vy", 0.0))
                dvz = comp.velocity_au_per_day.z - float(ev.get("vz", 0.0))
                err_au_day = math.sqrt(dvx * dvx + dvy * dvy + dvz * dvz)
                vel_err_km_s = err_au_day * KM_PER_AU / 86400.0

            body_rep["epochs"][epoch_id] = {
                "position_error_km": pos_err_km,
                "velocity_error_km_per_s": vel_err_km_s,
                "engine_position_au": comp.state_vector_dict(),
                "external_position_au": ex,
            }
        report["bodies"][body] = body_rep

    return report


def write_vector_validation_report(engine: CosmicEngine | None = None) -> Path:
    payload = build_vector_validation_report(engine)
    path = data_paths.audits / "vector_validation_report.json"
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return path
