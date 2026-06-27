"""Velocity stability audit vs Horizons vectors (Phase 9)."""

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
from DATA.paths import paths

STABILITY_EPOCHS: dict[str, str] = {
    "epoch_1900": "1900-01-01T12:00:00+00:00",
    "j2000": "2000-01-01T12:00:00+00:00",
    "oracle_epoch": "2012-12-21T11:11:37+00:00",
    "winter_solstice_2012": "2012-12-21T11:11:37.627000+00:00",
    "blue_moon_2026": "2026-05-31T08:45:12.463000+00:00",
    "epoch_2030": "2030-01-01T12:00:00+00:00",
    "epoch_2100": "2100-01-01T12:00:00+00:00",
    "epoch_2200": "2200-01-01T12:00:00+00:00",
    "epoch_2500": "2500-01-01T12:00:00+00:00",
}

PLANETS = (
    "mercury",
    "venus",
    "earth",
    "mars",
    "jupiter",
    "saturn",
    "uranus",
    "neptune",
)


def _load_horizons_vector(epoch_id: str, body: str) -> dict[str, Any] | None:
    path = paths.horizons_vectors / f"{epoch_id}.json"
    if not path.exists():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    return data.get("bodies", {}).get(body)


def build_velocity_stability_report(engine: CosmicEngine | None = None) -> dict[str, Any]:
    eng = engine or CosmicEngine(VSOP87Backend())
    report: dict[str, Any] = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "phase": "phase9",
        "epochs": STABILITY_EPOCHS,
        "bodies": {},
    }

    for body in PLANETS:
        body_data: dict[str, Any] = {"epochs": {}}
        for epoch_id, utc_iso in STABILITY_EPOCHS.items():
            t = mayan_seconds_since_epoch(datetime.fromisoformat(utc_iso))
            st = eng.compute_planet_state(body, t)
            v = st.velocity_au_per_day
            speed_au_day = math.sqrt(v.x * v.x + v.y * v.y + v.z * v.z)
            entry: dict[str, Any] = {
                "engine_vx_au_per_day": v.x,
                "engine_vy_au_per_day": v.y,
                "engine_vz_au_per_day": v.z,
                "engine_speed_au_per_day": speed_au_day,
                "engine_speed_km_per_s": speed_au_day * KM_PER_AU / 86400.0,
                "position_au": {
                    "x": st.position_au.x,
                    "y": st.position_au.y,
                    "z": st.position_au.z,
                },
                "distance_au": st.distance_au,
            }
            ext = _load_horizons_vector(epoch_id, body)
            if ext is None:
                entry["horizons_status"] = "no_frozen_vector"
            else:
                ev = ext.get("velocity") or {}
                ex = ext["position"]
                dvx = v.x - float(ev.get("vx", 0.0))
                dvy = v.y - float(ev.get("vy", 0.0))
                dvz = v.z - float(ev.get("vz", 0.0))
                err_au_day = math.sqrt(dvx * dvx + dvy * dvy + dvz * dvz)
                dx = (st.position_au.x - ex["x"]) * KM_PER_AU
                dy = (st.position_au.y - ex["y"]) * KM_PER_AU
                dz = (st.position_au.z - ex["z"]) * KM_PER_AU
                entry.update(
                    {
                        "horizons_status": "compared",
                        "velocity_error_km_per_s": err_au_day * KM_PER_AU / 86400.0,
                        "position_error_km": math.sqrt(dx * dx + dy * dy + dz * dz),
                        "horizons_vx_au_per_day": ev.get("vx"),
                        "horizons_vy_au_per_day": ev.get("vy"),
                        "horizons_vz_au_per_day": ev.get("vz"),
                    }
                )
            body_data["epochs"][epoch_id] = entry
        report["bodies"][body] = body_data

    return report


def write_velocity_stability_report(engine: CosmicEngine | None = None) -> Path:
    paths.audits.mkdir(parents=True, exist_ok=True)
    out = paths.audits / "velocity_stability_report.json"
    out.write_text(
        json.dumps(build_velocity_stability_report(engine), indent=2) + "\n",
        encoding="utf-8",
    )
    return out
