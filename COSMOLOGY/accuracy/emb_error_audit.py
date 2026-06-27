"""Phase 11 EMB error audit — cost of not implementing Earth–Moon barycenter."""

from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from COSMOLOGY.astronomy.meeus_ch47_tables import KM_PER_AU
from COSMOLOGY.astronomy.solar_system_barycenter import compute_ssb_at_time
from COSMOLOGY.core.engine import CosmicEngine
from COSMOLOGY.ephemeris.vsop87 import VSOP87Backend
from COSMOLOGY.reference.drift_epochs import DRIFT_VALIDATION_EPOCHS
from COSMOLOGY.reference.planetary_masses import PLANETARY_MASS_RATIO
from COSMOLOGY.time.atomic_time import mayan_seconds_since_epoch
from COSMOLOGY.utils.vectors import Vector3

from DATA.paths import paths

_VECTORS_DIR = paths.horizons_drift_validation / "vectors"

# Typical |EMB − Earth geocenter| (JPL order-of-magnitude, km)
_LITERATURE_EMB_OFFSET_KM = 4700.0


def _load_vector(epoch_id: str, body: str) -> dict[str, Any] | None:
    path = _VECTORS_DIR / f"{epoch_id}.json"
    if not path.is_file():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    return data.get("bodies", {}).get(body)


def _vec_from_pos(d: dict) -> Vector3:
    p = d["position"]
    return Vector3(p["x"], p["y"], p["z"])


def _vec_from_vel(d: dict | None) -> Vector3 | None:
    if not d:
        return None
    return Vector3(d["vx"], d["vy"], d["vz"])


def build_emb_error_audit(engine: CosmicEngine | None = None) -> dict[str, Any]:
    eng = engine or CosmicEngine(VSOP87Backend())
    records: list[dict[str, Any]] = []

    for epoch_id, meta in DRIFT_VALIDATION_EPOCHS.items():
        t = mayan_seconds_since_epoch(datetime.fromisoformat(meta["utc_iso"]))
        earth_ext = _load_vector(epoch_id, "earth")
        emb_ext = _load_vector(epoch_id, "emb")
        moon_ext = _load_vector(epoch_id, "moon")

        earth_eng = eng.compute_planet_state("earth", t)
        rec: dict[str, Any] = {
            "epoch_id": epoch_id,
            "utc_iso": meta["utc_iso"],
            "status": "pending",
        }

        if earth_ext is None:
            rec["status"] = "no_earth_reference"
            records.append(rec)
            continue

        eng_pos = earth_eng.position_au
        ext_earth = _vec_from_pos(earth_ext)
        engine_vs_horizons_km = (eng_pos - ext_earth).scale(KM_PER_AU).magnitude()

        emb_ref_pos: Vector3 | None = None
        emb_source = "literature_typical_offset"

        if emb_ext:
            emb_ref_pos = _vec_from_pos(emb_ext)
            emb_source = "Horizons DE441 EMB (COMMAND 3)"
        elif moon_ext and earth_ext:
            moon_pos = _vec_from_pos(moon_ext)
            emb_ref_pos = ext_earth + (moon_pos - ext_earth).scale(
                1.52592493e-8 / 3.0034859207e-6
            )
            emb_source = "estimated from Horizons Earth+Moon heliocentric vectors"

        if emb_ref_pos is not None:
            earth_vs_emb_km = (eng_pos - emb_ref_pos).scale(KM_PER_AU).magnitude()
        else:
            # Geocenter vs EMB: documented typical separation (not vector-comparable mixed frames)
            earth_vs_emb_km = _LITERATURE_EMB_OFFSET_KM
            emb_source = (
                "literature typical |EMB − geocenter| (~4700 km); "
                f"engine_vs_horizons_earth_km={engine_vs_horizons_km:.1f}"
            )

        ssb = compute_ssb_at_time(eng, t)
        ssb_shift_km = _LITERATURE_EMB_OFFSET_KM * PLANETARY_MASS_RATIO["earth"]
        sun_lambda_arcsec = math.degrees(_LITERATURE_EMB_OFFSET_KM / KM_PER_AU) * 3600.0

        rec.update(
            {
                "status": "measured",
                "emb_reference_source": emb_source,
                "engine_vs_horizons_earth_km": engine_vs_horizons_km,
                "earth_vs_emb_position_km": earth_vs_emb_km,
                "literature_emb_geocenter_offset_km": _LITERATURE_EMB_OFFSET_KM,
                "estimated_ssb_shift_km": ssb_shift_km,
                "estimated_sun_longitude_effect_arcsec": abs(sun_lambda_arcsec),
                "ssb_distance_from_sun_km": ssb.distance_from_sun_km,
            }
        )
        records.append(rec)

    pos_vals = [
        r.get("earth_vs_emb_position_km")
        for r in records
        if r.get("status") == "measured" and r.get("earth_vs_emb_position_km") is not None
    ]
    return {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "phase": "phase11",
        "note": "Measures cost of VSOP87 Earth geocenter vs EMB — does NOT implement EMB",
        "emb_offset_ratio_moon": 1.52592493e-8 / 3.0034859207e-6,
        "literature_emb_geocenter_offset_km": _LITERATURE_EMB_OFFSET_KM,
        "records": records,
        "summary": {
            "mean_position_km": sum(pos_vals) / len(pos_vals) if pos_vals else None,
            "max_position_km": max(pos_vals) if pos_vals else None,
            "epochs_measured": len(pos_vals),
        },
        "phase12_recommendation": (
            "EMB implementation justified if earth_vs_emb_position_km consistently "
            "exceeds lunar error budget tolerance across validation epochs."
        ),
    }


def write_emb_error_audit(engine: CosmicEngine | None = None) -> Path:
    paths.audits.mkdir(parents=True, exist_ok=True)
    out = paths.audits / "emb_error_audit.json"
    out.write_text(json.dumps(build_emb_error_audit(engine), indent=2) + "\n", encoding="utf-8")
    return out
