"""Phase 12 lunar model comparison — Meeus vs ELP2000 vs Horizons DE441."""

from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from COSMOLOGY.astronomy.lunar import lunar_position_enhanced
from COSMOLOGY.ephemeris.elp2000_full import elp2000_geocentric_moon
from COSMOLOGY.ephemeris.vsop87 import VSOP87Backend
from COSMOLOGY.observatory.crosscheck import compare_body
from COSMOLOGY.observatory.external_reference import _body_from_json
from COSMOLOGY.reference.drift_epochs import DRIFT_VALIDATION_EPOCHS
from COSMOLOGY.time.atomic_time import mayan_seconds_since_epoch

from DATA.paths import paths


def _stats(vals: list[float]) -> dict[str, float] | None:
    if not vals:
        return None
    n = len(vals)
    return {
        "mean": sum(vals) / n,
        "rms": (sum(v * v for v in vals) / n) ** 0.5,
        "max": max(abs(v) for v in vals),
        "n": n,
    }


def _moon_body_dict(lon: float, lat: float, dist: float, *, frame: str) -> dict[str, float | str]:
    return {
        "ecliptic_longitude_deg": lon,
        "ecliptic_latitude_deg": lat,
        "distance_au": dist,
        "frame": frame,
    }


def build_lunar_comparison_report() -> dict[str, Any]:
    horizons_dir = paths.horizons_drift_validation
    meeus_records: list[dict[str, Any]] = []
    elp_records: list[dict[str, Any]] = []

    for epoch_id, meta in DRIFT_VALIDATION_EPOCHS.items():
        hz_file = horizons_dir / f"horizons_{epoch_id}.json"
        if not hz_file.is_file():
            legacy = meta.get("legacy_horizons_file")
            if legacy:
                hz_file = horizons_dir / legacy
        if not hz_file.is_file():
            continue
        data = json.loads(hz_file.read_text(encoding="utf-8"))
        moon_hz = data.get("bodies", {}).get("moon")
        if not moon_hz:
            continue
        ref = _body_from_json(moon_hz)
        t = mayan_seconds_since_epoch(datetime.fromisoformat(meta["utc_iso"]))
        backend = VSOP87Backend()

        meeus = lunar_position_enhanced(t, backend)
        meeus_cmp = compare_body(
            "moon",
            _moon_body_dict(
                meeus.ecliptic_longitude_deg,
                meeus.ecliptic_latitude_deg,
                meeus.distance_au,
                frame=meeus.frame.value,
            ),
            ref,
            "MEEUS_CH47",
            t,
        )
        meeus_cmp["epoch_id"] = epoch_id
        meeus_cmp["utc_iso"] = meta["utc_iso"]
        meeus_records.append(meeus_cmp)

        elp_lon, elp_lat, elp_dist = elp2000_geocentric_moon(t)
        elp_cmp = compare_body(
            "moon",
            _moon_body_dict(elp_lon, elp_lat, elp_dist, frame="MEAN_ECLIPTIC_OF_DATE"),
            ref,
            "ELP2000_FULL",
            t,
        )
        elp_cmp["epoch_id"] = epoch_id
        elp_cmp["utc_iso"] = meta["utc_iso"]
        elp_records.append(elp_cmp)

    def _summarize(records: list[dict[str, Any]], model: str) -> dict[str, Any]:
        lam = [r["delta_lambda"] for r in records if isinstance(r.get("delta_lambda"), (int, float))]
        beta = [r["delta_beta"] for r in records if isinstance(r.get("delta_beta"), (int, float))]
        dist = [r["delta_distance"] for r in records if isinstance(r.get("delta_distance"), (int, float))]
        return {
            "model": model,
            "epochs_compared": len(records),
            "delta_lambda_deg": _stats(lam),
            "delta_beta_deg": _stats(beta),
            "delta_distance_au": _stats(dist),
            "per_epoch": records,
        }

    meeus_summary = _summarize(meeus_records, "MEEUS_CH47")
    elp_summary = _summarize(elp_records, "ELP2000_FULL")

    improvement_pct = None
    m_rms = (meeus_summary.get("delta_lambda_deg") or {}).get("rms")
    e_rms = (elp_summary.get("delta_lambda_deg") or {}).get("rms")
    if m_rms and e_rms and m_rms > 0:
        improvement_pct = 100.0 * (m_rms - e_rms) / m_rms

    return {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "phase": "phase12",
        "reference": "Horizons DE441 geocentric ecliptic snapshots (drift_validation)",
        "meeus_ch47": meeus_summary,
        "elp2000_full": elp_summary,
        "improvement_elp_vs_meeus_longitude_rms_pct": improvement_pct,
        "head_to_head": {
            "meeus_rms_delta_lambda_deg": m_rms,
            "elp_rms_delta_lambda_deg": e_rms,
            "elp_better": e_rms is not None and m_rms is not None and e_rms < m_rms,
        },
    }


def write_lunar_comparison_report() -> Path:
    paths.audits.mkdir(parents=True, exist_ok=True)
    out = paths.audits / "lunar_comparison_report.json"
    out.write_text(json.dumps(build_lunar_comparison_report(), indent=2) + "\n", encoding="utf-8")
    return out
