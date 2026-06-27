"""Barycentric vector validation vs Horizons SSB (Observatory only)."""

from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from COSMOLOGY.astronomy.meeus_ch47_tables import KM_PER_AU
from COSMOLOGY.astronomy.solar_system_barycenter import (
    compute_body_reference_states,
    compute_ssb_at_time,
    sun_barycentric_state,
)
from COSMOLOGY.core.engine import CosmicEngine
from COSMOLOGY.ephemeris.vsop87 import VSOP87Backend
from COSMOLOGY.time.atomic_time import mayan_seconds_since_epoch

from DATA.paths import paths as data_paths

_BARY_DIR = data_paths.horizons / "barycentric"

VALIDATION_EPOCHS = {
    "j2000": "2000-01-01T12:00:00+00:00",
    "blue_moon_2026": "2026-05-31T08:45:12.463000+00:00",
}

VALIDATION_BODIES = ("sun", "earth", "jupiter", "saturn")


def _load_horizons_barycentric(epoch_id: str, body: str) -> dict[str, Any] | None:
    path = _BARY_DIR / f"{epoch_id}.json"
    if not path.exists():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    return data.get("bodies", {}).get(body)


def _vector_delta_km(
    engine_pos: dict[str, float],
    ext_pos: dict[str, float],
) -> tuple[float, float, float, float]:
    dx = (engine_pos["x"] - ext_pos["x"]) * KM_PER_AU
    dy = (engine_pos["y"] - ext_pos["y"]) * KM_PER_AU
    dz = (engine_pos["z"] - ext_pos["z"]) * KM_PER_AU
    err = math.sqrt(dx * dx + dy * dy + dz * dz)
    return dx, dy, dz, err


def _velocity_delta_km_s(
    engine_vel: dict[str, float],
    ext_vel: dict[str, float],
) -> tuple[float, float, float, float]:
    km_s_per_au_day = KM_PER_AU / 86400.0
    dvx = (engine_vel["vx"] - ext_vel["vx"]) * km_s_per_au_day
    dvy = (engine_vel["vy"] - ext_vel["vy"]) * km_s_per_au_day
    dvz = (engine_vel["vz"] - ext_vel["vz"]) * km_s_per_au_day
    err = math.sqrt(dvx * dvx + dvy * dvy + dvz * dvz)
    return dvx, dvy, dvz, err


def build_barycentric_validation_report(
    engine: CosmicEngine | None = None,
) -> dict[str, Any]:
    eng = engine or CosmicEngine(VSOP87Backend())
    report: dict[str, Any] = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "phase": "phase10",
        "reference": "NASA/JPL Horizons DE441 SSB vectors (CENTER=500@0)",
        "units": {
            "position_delta": "km",
            "velocity_delta": "km/s",
        },
        "epochs": VALIDATION_EPOCHS,
        "bodies": {},
        "ssb_engine": {},
    }

    for epoch_id, utc_iso in VALIDATION_EPOCHS.items():
        t = mayan_seconds_since_epoch(datetime.fromisoformat(utc_iso))
        ssb = compute_ssb_at_time(eng, t)
        sun = sun_barycentric_state(ssb)
        report["ssb_engine"].setdefault(epoch_id, {
            "ssb_offset_from_sun_au": ssb.barycenter_position_au.as_dict(),
            "sun_distance_from_ssb_km": sun.distance_from_ssb_km,
            "body_contributions_pct": ssb.body_contributions_pct,
        })

    for body in VALIDATION_BODIES:
        body_rep: dict[str, Any] = {"epochs": {}}
        for epoch_id, utc_iso in VALIDATION_EPOCHS.items():
            ext = _load_horizons_barycentric(epoch_id, body)
            if ext is None:
                body_rep["epochs"][epoch_id] = {"status": "no_horizons_barycentric_vector"}
                continue
            t = mayan_seconds_since_epoch(datetime.fromisoformat(utc_iso))
            if body == "sun":
                comp = sun_barycentric_state(compute_ssb_at_time(eng, t))
                eng_pos = comp.position_au.as_dict()
                eng_vel = (
                    {
                        "vx": comp.velocity_au_per_day.x,
                        "vy": comp.velocity_au_per_day.y,
                        "vz": comp.velocity_au_per_day.z,
                    }
                    if comp.velocity_au_per_day
                    else None
                )
            else:
                refs = compute_body_reference_states(eng, body, t)
                comp = refs.barycentric
                eng_pos = comp.position_au.as_dict()
                eng_vel = (
                    {
                        "vx": comp.velocity_au_per_day.x,
                        "vy": comp.velocity_au_per_day.y,
                        "vz": comp.velocity_au_per_day.z,
                    }
                    if comp.velocity_au_per_day
                    else None
                )

            ex = ext["position"]
            dx, dy, dz, pos_err = _vector_delta_km(eng_pos, ex)
            epoch_entry: dict[str, Any] = {
                "delta_x_km": dx,
                "delta_y_km": dy,
                "delta_z_km": dz,
                "position_error_km": pos_err,
                "engine_position_au": eng_pos,
                "external_position_au": ex,
            }
            ev = ext.get("velocity")
            if ev and eng_vel:
                dvx, dvy, dvz, verr = _velocity_delta_km_s(eng_vel, ev)
                epoch_entry.update(
                    {
                        "delta_vx_km_per_s": dvx,
                        "delta_vy_km_per_s": dvy,
                        "delta_vz_km_per_s": dvz,
                        "velocity_error_km_per_s": verr,
                    }
                )
            body_rep["epochs"][epoch_id] = epoch_entry
        report["bodies"][body] = body_rep

    return report


def write_barycentric_validation_report(engine: CosmicEngine | None = None) -> Path:
    data_paths.audits.mkdir(parents=True, exist_ok=True)
    out = data_paths.audits / "barycentric_validation_report.json"
    out.write_text(
        json.dumps(build_barycentric_validation_report(engine), indent=2) + "\n",
        encoding="utf-8",
    )
    return out
