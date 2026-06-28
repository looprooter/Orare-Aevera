"""Phase 12 EMB validation — engine geocenter + EMB vs Horizons references."""

from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from COSMOLOGY.astronomy.earth_moon_barycenter import compute_emb, MOON_EARTH_MASS_RATIO, EMB_OFFSET_FACTOR
from COSMOLOGY.astronomy.meeus_ch47_tables import KM_PER_AU
from COSMOLOGY.core.engine import CosmicEngine
from COSMOLOGY.core.state_vector import StateVector
from COSMOLOGY.ephemeris.vsop87 import VSOP87Backend
from COSMOLOGY.reference.drift_epochs import DRIFT_VALIDATION_EPOCHS
from COSMOLOGY.time.atomic_time import mayan_seconds_since_epoch
from COSMOLOGY.utils.vectors import Vector3

from DATA.paths import paths

_VECTORS_DIR = paths.horizons_drift_validation / "vectors"


def _load_vector(epoch_id: str, body: str) -> dict[str, Any] | None:
    path = _VECTORS_DIR / f"{epoch_id}.json"
    if not path.is_file():
        legacy = DRIFT_VALIDATION_EPOCHS.get(epoch_id, {}).get("legacy_vectors_file")
        if legacy:
            path = _VECTORS_DIR / legacy
    if not path.is_file():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    return data.get("bodies", {}).get(body)


def _vec_from_pos(d: dict) -> Vector3:
    p = d["position"]
    return Vector3(p["x"], p["y"], p["z"])


def build_emb_validation_report(engine: CosmicEngine | None = None) -> dict[str, Any]:
    eng = engine or CosmicEngine(VSOP87Backend())
    records: list[dict[str, Any]] = []

    for epoch_id, meta in DRIFT_VALIDATION_EPOCHS.items():
        t = mayan_seconds_since_epoch(datetime.fromisoformat(meta["utc_iso"]))
        earth_ext = _load_vector(epoch_id, "earth")
        emb_ext = _load_vector(epoch_id, "emb")
        rec: dict[str, Any] = {
            "epoch_id": epoch_id,
            "utc_iso": meta["utc_iso"],
            "status": "pending",
        }

        earth_planet = eng.compute_planet_state("earth", t)
        moon_body = eng.backend.moon_position(t)
        moon_sv = StateVector(
            name="moon",
            position_au=moon_body.position_au,
            velocity_au_per_day=moon_body.velocity_au_per_day,
            origin=moon_body.center,
            frame=moon_body.frame,
            source="production_moon",
            epoch_label=epoch_id,
        )
        emb = compute_emb(earth_planet, moon_sv)
        earth_refs = eng.compute_earth_reference_states(t, epoch_label=epoch_id)

        rec["engine"] = {
            "geocenter_position_au": earth_planet.position_au.as_dict(),
            "emb_position_au": emb.position_au.as_dict(),
            "emb_offset_from_geocenter_km": emb.offset_from_geocenter_km,
            "mass_ratio_mu": MOON_EARTH_MASS_RATIO,
            "emb_offset_factor": EMB_OFFSET_FACTOR,
            "earth_reference_states": earth_refs.as_dict(),
        }

        if earth_ext:
            ext_earth = _vec_from_pos(earth_ext)
            rec["geocenter_vs_horizons_km"] = (
                earth_planet.position_au - ext_earth
            ).scale(KM_PER_AU).magnitude()

        emb_ref: Vector3 | None = None
        emb_source = "unavailable"
        if emb_ext:
            emb_ref = _vec_from_pos(emb_ext)
            emb_source = "Horizons DE441 EMB"
        elif earth_ext and _load_vector(epoch_id, "moon"):
            moon_ext = _vec_from_pos(_load_vector(epoch_id, "moon"))
            ext_earth = _vec_from_pos(earth_ext)
            emb_ref = ext_earth + (moon_ext - ext_earth).scale(EMB_OFFSET_FACTOR)

        if emb_ref is not None:
            rec["emb_vs_horizons_km"] = (emb.position_au - emb_ref).scale(KM_PER_AU).magnitude()
            rec["geocenter_vs_emb_horizons_km"] = (
                earth_planet.position_au - emb_ref
            ).scale(KM_PER_AU).magnitude()
            rec["emb_reference_source"] = emb_source
            rec["status"] = "measured"
        elif earth_ext:
            rec["status"] = "earth_only"
        else:
            rec["status"] = "no_reference"

        records.append(rec)

    emb_gaps = [
        r["emb_vs_horizons_km"]
        for r in records
        if r.get("emb_vs_horizons_km") is not None and math.isfinite(r["emb_vs_horizons_km"])
    ]
    geo_emb_gaps = [
        r["geocenter_vs_emb_horizons_km"]
        for r in records
        if r.get("geocenter_vs_emb_horizons_km") is not None
    ]

    def _stat(vals: list[float]) -> dict[str, float] | None:
        if not vals:
            return None
        n = len(vals)
        return {"mean": sum(vals) / n, "rms": (sum(v * v for v in vals) / n) ** 0.5, "max": max(vals), "n": n}

    return {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "phase": "phase12",
        "reference": "Horizons DE441 heliocentric vectors (drift_validation/vectors)",
        "formula": "r_emb = (μ/(1+μ)) r_moon_geocentric; helio EMB = r_earth + offset",
        "mass_ratio_mu": MOON_EARTH_MASS_RATIO,
        "per_epoch": records,
        "summary": {
            "emb_position_vs_horizons_km": _stat(emb_gaps),
            "geocenter_vs_emb_horizons_km": _stat(geo_emb_gaps),
        },
    }


def write_emb_validation_report(engine: CosmicEngine | None = None) -> Path:
    paths.audits.mkdir(parents=True, exist_ok=True)
    out = paths.audits / "emb_validation_report.json"
    out.write_text(json.dumps(build_emb_validation_report(engine), indent=2) + "\n", encoding="utf-8")
    return out
