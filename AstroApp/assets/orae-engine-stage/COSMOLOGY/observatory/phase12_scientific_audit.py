"""Phase 12 scientific audit — lunar models, EMB, SSB/Sun effects, production decision."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from COSMOLOGY.astronomy.earth_moon_barycenter import compute_emb_at_time
from COSMOLOGY.astronomy.meeus_ch47_tables import KM_PER_AU
from COSMOLOGY.astronomy.solar_system_barycenter import compute_ssb_at_time
from COSMOLOGY.core.engine import CosmicEngine
from COSMOLOGY.ephemeris.vsop87 import VSOP87Backend
from COSMOLOGY.models.lunar.registry import recommended_lunar_model
from COSMOLOGY.observatory.emb_validation import build_emb_validation_report
from COSMOLOGY.observatory.lunar_comparison import build_lunar_comparison_report
from COSMOLOGY.reference.drift_epochs import DRIFT_VALIDATION_EPOCHS
from COSMOLOGY.time.atomic_time import mayan_seconds_since_epoch

from DATA.paths import paths


def build_phase12_scientific_audit(engine: CosmicEngine | None = None) -> dict[str, Any]:
    eng = engine or CosmicEngine(VSOP87Backend())
    lunar = build_lunar_comparison_report()
    emb_report = build_emb_validation_report(eng)

    meeus = lunar.get("meeus_ch47", {})
    elp = lunar.get("elp2000_full", {})
    m_rms = (meeus.get("delta_lambda_deg") or {}).get("rms")
    e_rms = (elp.get("delta_lambda_deg") or {}).get("rms")
    m_max = (meeus.get("delta_lambda_deg") or {}).get("max")
    e_max = (elp.get("delta_lambda_deg") or {}).get("max")

    improvement_rms_pct = None
    improvement_max_pct = None
    if m_rms and e_rms and m_rms > 0:
        improvement_rms_pct = 100.0 * (m_rms - e_rms) / m_rms
    if m_max and e_max and m_max > 0:
        improvement_max_pct = 100.0 * (m_max - e_max) / m_max

    ssb_effects: list[dict[str, Any]] = []
    for epoch_id, meta in list(DRIFT_VALIDATION_EPOCHS.items())[:4]:
        t = mayan_seconds_since_epoch(datetime.fromisoformat(meta["utc_iso"]))
        ssb_geo = compute_ssb_at_time(eng, t)
        emb_state = compute_emb_at_time(eng, t)
        from COSMOLOGY.astronomy.solar_system_barycenter import (
            collect_barycenter_inputs,
            compute_solar_system_barycenter,
        )

        pos, vel = collect_barycenter_inputs(eng, t)
        pos_emb = dict(pos)
        pos_emb["earth"] = emb_state.position_au
        ssb_emb_state = compute_solar_system_barycenter(pos_emb, vel)
        delta_km = (
            ssb_emb_state.barycenter_position_au - ssb_geo.barycenter_position_au
        ).scale(KM_PER_AU).magnitude()
        sun_geo = eng.backend.sun_position(t)
        ssb_effects.append(
            {
                "epoch_id": epoch_id,
                "ssb_offset_delta_km_geocenter_vs_emb_earth": delta_km,
                "emb_offset_from_geocenter_km": emb_state.offset_from_geocenter_km,
                "sun_longitude_deg": sun_geo.ecliptic_longitude_deg,
            }
        )

    elp_better = e_rms is not None and m_rms is not None and e_rms < m_rms
    meets_target = e_rms is not None and e_rms < 0.003 and (e_max or 999) < 0.008
    recommended = "ELP2000_FULL" if elp_better and meets_target else "MEEUS_CH47"

    audit = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "phase": "phase12",
        "lunar_comparison": {
            "meeus_ch47": meeus.get("delta_lambda_deg"),
            "elp2000_full": elp.get("delta_lambda_deg"),
            "improvement_rms_pct": improvement_rms_pct,
            "improvement_max_pct": improvement_max_pct,
        },
        "emb_validation_summary": emb_report.get("summary"),
        "ssb_emb_effects_sample": ssb_effects,
        "sun_geometry": {
            "note": "Sun path unchanged — production compute_state uses VSOP87 geocenter Earth",
            "emb_ssb_shift_order_km": "sub-km to few-km depending on epoch (Earth mass distribution)",
        },
        "targets": {
            "lunar_rms_delta_lambda_deg": {"phase11": 0.0055, "target": 0.003, "elp_measured": e_rms, "meeus_measured": m_rms},
            "lunar_max_delta_lambda_deg": {"phase11": 0.014, "target": 0.008, "elp_measured": e_max, "meeus_measured": m_max},
        },
        "production_decision": {
            "recommended_model": recommended,
            "elp_beats_meeus": elp_better,
            "meets_phase12_targets": meets_target,
            "rationale": (
                "ELP2000_FULL promoted only if audit shows clear RMS improvement and "
                "meets Phase 12 targets without calibration."
                if recommended == "ELP2000_FULL"
                else "MEEUS_CH47 retained — ELP2000_FULL parallel backend does not yet beat "
                "production Meeus vs Horizons across drift epochs."
            ),
            "recommended_lunar_model_fn": recommended_lunar_model.__name__,
        },
        "architecture": {
            "cosmic_engine_preserved": True,
            "compute_state_moon_backend": "MEEUS_CH47 (VSOP87Backend.moon_position)",
            "additive_apis": [
                "compute_emb_state",
                "compute_earth_reference_states",
                "ELP2000Backend.compute_moon_state",
            ],
        },
    }
    return audit


def write_phase12_scientific_audit(engine: CosmicEngine | None = None) -> Path:
    paths.audits.mkdir(parents=True, exist_ok=True)
    out = paths.audits / "phase12_scientific_audit.json"
    report = build_phase12_scientific_audit(engine)
    out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return out


def build_lunar_accuracy_history() -> dict[str, Any]:
    import json as _json

    lunar_cmp_path = paths.audits / "lunar_comparison_report.json"
    phase11_path = paths.audits / "lunar_error_budget.json"
    lunar_cmp = _json.loads(lunar_cmp_path.read_text(encoding="utf-8")) if lunar_cmp_path.is_file() else {}
    phase11 = _json.loads(phase11_path.read_text(encoding="utf-8")) if phase11_path.is_file() else {}

    phase11_meeus = (phase11.get("measured_errors") or {}).get("delta_lambda_deg") or {}
    phase12_meeus = (lunar_cmp.get("meeus_ch47") or {}).get("delta_lambda_deg") or {}
    phase12_elp = (lunar_cmp.get("elp2000_full") or {}).get("delta_lambda_deg") or {}

    m11 = phase11_meeus.get("rms")
    m12 = phase12_meeus.get("rms")
    e12 = phase12_elp.get("rms")
    improvement = None
    if m12 and e12:
        improvement = 100.0 * (m12 - e12) / m12 if m12 else None

    return {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "phases": [
            {
                "phase": "phase11",
                "model": "MEEUS_CH47",
                "delta_lambda_deg": phase11_meeus,
                "source": "lunar_error_budget.json / drift_audit",
            },
            {
                "phase": "phase12",
                "models": {
                    "MEEUS_CH47": phase12_meeus,
                    "ELP2000_FULL": phase12_elp,
                },
                "improvement_elp_vs_meeus_rms_pct": improvement,
                "source": "lunar_comparison_report.json",
            },
        ],
        "summary": {
            "phase11_meeus_rms_deg": m11,
            "phase12_meeus_rms_deg": m12,
            "phase12_elp_rms_deg": e12,
            "elp_improvement_pct": improvement,
        },
    }


def write_lunar_accuracy_history() -> Path:
    paths.audits.mkdir(parents=True, exist_ok=True)
    out = paths.audits / "lunar_accuracy_history.json"
    out.write_text(json.dumps(build_lunar_accuracy_history(), indent=2) + "\n", encoding="utf-8")
    return out
