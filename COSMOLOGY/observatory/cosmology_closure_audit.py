"""Phase 13 — COSMOLOGY scientific closure and certification (documentation only)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from COSMOLOGY.models.lunar.registry import recommended_lunar_model
from DATA.paths import paths

PHASE_AUDIT_SOURCES = (
    "drift_audit.json",
    "accuracy_report.json",
    "accuracy_envelope.json",
    "scientific_validity_statement.json",
    "scorecard.json",
    "barycentric_validation_report.json",
    "barycentric_stability_report.json",
    "lunar_model_recommendation.json",
    "elp_closure_report.json",
    "solar_phase12_5_summary.json",
    "solar_accuracy_report.json",
    "planetary_accuracy_history.json",
    "lunar_accuracy_history.json",
    "barycentric_accuracy_history.json",
)


def _load(name: str) -> dict[str, Any] | None:
    path = paths.audits / name
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def build_cosmology_closure_report() -> dict[str, Any]:
    drift = _load("drift_audit.json") or {}
    lunar_rec = _load("lunar_model_recommendation.json") or {}
    elp_closure = _load("elp_closure_report.json") or {}
    solar = _load("solar_phase12_5_summary.json") or {}

    return {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "phase": "phase13",
        "cosmology_status": "SCIENTIFICALLY_MATURE",
        "planetary_status": "COMPLETE",
        "solar_status": "COMPLETE",
        "lunar_status": "COMPLETE",
        "barycentric_status": "COMPLETE",
        "validation_status": "COMPLETE",
        "recommended_lunar_model": recommended_lunar_model(),
        "recommended_planetary_model": "VSOP87B",
        "recommended_barycentric_model": "MASS_WEIGHTED_SSB",
        "recommended_solar_model": "EARTH_DERIVED_GEOCENTRIC",
        "recommended_earth_model": "VSOP87B_HELIOCENTRIC",
        "ready_for_calendar": True,
        "development_cycle_closed": True,
        "phases_completed": [
            "phase9_planetary_fidelity",
            "phase10_barycentric_foundation",
            "phase11_long_term_validation",
            "phase12_lunar_investigation",
            "phase12_1_elp_parity",
            "phase12_2_elp_transformation",
            "phase12_25_elp_frame_audit",
            "phase12_3_elp_closure",
            "phase12_5_solar_decomposition",
            "phase13_cosmology_certification",
        ],
        "production_configuration": {
            "planetary": "VSOP87B via COSMOLOGY.ephemeris.planet_pipeline",
            "earth": "VSOP87B heliocentric (legacy production path)",
            "moon": "Meeus Chapter 47 via VSOP87Backend.moon_position",
            "sun": "Geocentric negated Earth + light-time + Meeus aberration",
            "barycentric": "Mass-weighted SSB (Phase 10)",
            "validation_reference": "Frozen NASA/JPL Horizons DE441 (Observatory only)",
        },
        "closure_evidence": {
            "lunar_recommendation_audit": "lunar_model_recommendation.json",
            "elp_investigation_closed": elp_closure.get("formal_conclusion"),
            "solar_primary_limit": solar.get("question_3_primary_limit", {}).get("label"),
            "drift_epochs_validated": len(drift.get("epochs", {})),
        },
        "architecture_certification": {
            "COSMOLOGY_role": "Computes physical celestial state only",
            "CALENDAR_role": "Computes symbolic time structures (separate package)",
            "DIVINATION_role": "Computes meaning (separate package)",
            "AstroApp_role": "Displays results (separate package)",
            "DATA_role": "Stores frozen artifacts and reference coefficients",
            "cross_layer_violations": "None documented",
            "observatory_modifies_engine": False,
            "horizons_used_for": "Validation and comparison only — no calibration",
        },
        "source_audits": [a for a in PHASE_AUDIT_SOURCES if (paths.audits / a).is_file()],
        "documentation": [
            "docs/COSMOLOGY_SCIENTIFIC_STATUS.md",
            "docs/COSMOLOGY_VALIDATED_RANGE.md",
            "docs/COSMOLOGY_LIMITATIONS.md",
            "docs/COSMOLOGY_MODEL_REGISTRY.md",
        ],
    }


def build_cosmology_capabilities() -> dict[str, Any]:
    return {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "phase": "phase13",
        "package": "COSMOLOGY",
        "production_capabilities": [
            {
                "id": "compute_state",
                "module": "COSMOLOGY.core.engine.CosmicEngine",
                "description": "Full solar-system snapshot at atomic time t",
                "bodies": ["sun", "moon", "earth", "mercury", "venus", "mars", "jupiter", "saturn", "uranus", "neptune"],
            },
            {
                "id": "compute_planet_state",
                "module": "COSMOLOGY.core.engine.CosmicEngine",
                "description": "Canonical VSOP87B heliocentric pipeline per body",
            },
            {
                "id": "sun_position",
                "module": "COSMOLOGY.ephemeris.vsop87.VSOP87Backend",
                "description": "Geocentric Sun derived from Earth heliocentric state",
            },
            {
                "id": "moon_position",
                "module": "COSMOLOGY.ephemeris.vsop87.VSOP87Backend",
                "description": "Geocentric Moon via Meeus Ch. 47",
            },
            {
                "id": "compute_ssb",
                "module": "COSMOLOGY.core.engine.CosmicEngine",
                "description": "Solar System Barycenter mass-weighted state (Phase 10)",
            },
            {
                "id": "compute_body_reference_states",
                "module": "COSMOLOGY.core.engine.CosmicEngine",
                "description": "Heliocentric and barycentric views for one body",
            },
            {
                "id": "compute_emb_state",
                "module": "COSMOLOGY.core.engine.CosmicEngine",
                "description": "Earth–Moon barycenter heliocentric state (additive Phase 12)",
            },
            {
                "id": "compute_earth_reference_states",
                "module": "COSMOLOGY.core.engine.CosmicEngine",
                "description": "Geocenter + EMB dual-reference Earth states (additive Phase 12)",
            },
            {
                "id": "orientation",
                "module": "COSMOLOGY.orientation",
                "description": "IAU 2006 precession + IAU 2000B nutation in EarthOrientation",
            },
            {
                "id": "finite_difference_velocity",
                "module": "COSMOLOGY.ephemeris.planet_velocity",
                "description": "Central FD heliocentric velocity (60 s step)",
            },
        ],
        "research_only_capabilities": [
            {
                "id": "ELP2000_FULL",
                "module": "COSMOLOGY.ephemeris.elp2000_full",
                "description": "Full ELP2000-82B lunar backend — IMCCE-validated, not production",
            },
            {
                "id": "elp_observatory_audits",
                "module": "COSMOLOGY.observatory",
                "description": "Phase 12.x ELP parity and frame audit generators",
            },
            {
                "id": "solar_decomposition_audits",
                "module": "COSMOLOGY.observatory.solar_accuracy_audit",
                "description": "Phase 12.5 solar pipeline decomposition (measurement only)",
            },
        ],
        "observatory_capabilities": [
            {
                "id": "crosscheck",
                "module": "COSMOLOGY.observatory.crosscheck",
                "description": "Compare engine output vs frozen Horizons with frame harmonization",
            },
            {
                "id": "drift_validation",
                "module": "DATA/horizons/drift_validation",
                "description": "1600–3000 CE frozen DE441 comparison grid",
            },
        ],
        "explicitly_not_production": [
            "Horizons DE441 import or calibration",
            "SPICE kernel backend",
            "ELP2000_FULL in compute_state()",
            "EMB as default Earth reference in compute_state()",
        ],
    }


def build_cosmology_error_envelope() -> dict[str, Any]:
    drift = _load("drift_audit.json") or {}
    accuracy = _load("accuracy_report.json") or {}
    envelope = _load("accuracy_envelope.json") or {}
    bary_val = _load("barycentric_validation_report.json") or {}
    solar_rep = _load("solar_accuracy_report.json") or {}
    summary = drift.get("summary_by_body", {})

    def _body_envelope(name: str) -> dict[str, Any]:
        s = summary.get(name, {})
        return {
            "source": "drift_audit.json",
            "epochs_compared": s.get("epochs_compared"),
            "delta_lambda_deg": s.get("delta_lambda_deg"),
            "delta_beta_deg": s.get("delta_beta_deg"),
            "delta_distance_au": s.get("delta_distance_au"),
            "position_error_km": s.get("position_error_km"),
            "velocity_error_km_per_s": s.get("velocity_error_km_per_s"),
        }

    sun_j2000 = None
    sun_stats = accuracy.get("bodies", {}).get("sun", {}).get("statistics", {})
    moon_stats = accuracy.get("bodies", {}).get("moon", {}).get("statistics", {})

    sun_epochs = accuracy.get("bodies", {}).get("sun", {}).get("epochs", {})
    if "j2000" in sun_epochs:
        sun_j2000 = {"delta_lambda_deg": sun_epochs["j2000"].get("delta_lambda")}

    bary_sun_j2000 = (
        bary_val.get("bodies", {}).get("sun", {}).get("epochs", {}).get("j2000", {})
    )
    bary_earth_j2000 = (
        bary_val.get("bodies", {}).get("earth", {}).get("epochs", {}).get("j2000", {})
    )

    scorecard = _load("scorecard.json") or {}
    solar_summary = _load("solar_phase12_5_summary.json") or {}
    bary_stab = _load("barycentric_stability_report.json") or {}

    return {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "phase": "phase13",
        "reference": "NASA/JPL Horizons DE441 frozen exports — no calibration applied",
        "validated_epoch_range": "1600–3000 CE (drift_validation grid)",
        "planetary_envelope": {
            "bodies": {
                b: _body_envelope(b)
                for b in (
                    "mercury",
                    "venus",
                    "mars",
                    "jupiter",
                    "saturn",
                    "uranus",
                    "neptune",
                )
            },
            "earth_heliocentric": _body_envelope("earth"),
            "accuracy_envelope_km": envelope.get("bodies"),
            "scorecard_planetary_position": scorecard.get("planetary_position_accuracy"),
        },
        "lunar_envelope": {
            "production_model": "MEEUS_CH47",
            "drift_grid": _body_envelope("moon"),
            "near_term_epochs": {
                "delta_lambda_deg": moon_stats.get("delta_lambda"),
                "source": "accuracy_report.json (6 core epochs)",
            },
        },
        "solar_envelope": {
            "production_model": "EARTH_DERIVED_GEOCENTRIC",
            "drift_grid": _body_envelope("sun"),
            "near_term_epochs": {
                "delta_lambda_deg": sun_stats.get("delta_lambda"),
                "source": "accuracy_report.json (6 core epochs)",
            },
            "j2000": sun_j2000,
            "historical_subset": solar_rep.get("historical_delta_lambda_deg"),
            "primary_limit": solar_summary.get("question_3_primary_limit"),
        },
        "barycentric_envelope": {
            "model": "MASS_WEIGHTED_SSB",
            "stability_years": bary_stab.get("years_tested"),
            "sun_at_ssb_j2000": {
                "position_error_km": bary_sun_j2000.get("position_error_km"),
            },
            "earth_at_ssb_j2000": {
                "position_error_km": bary_earth_j2000.get("position_error_km"),
            },
            "source": "barycentric_validation_report.json",
        },
    }


def write_cosmology_closure_report(path=None) -> str:
    out = path or paths.audits / "cosmology_closure_report.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(build_cosmology_closure_report(), indent=2), encoding="utf-8")
    return str(out)


def write_cosmology_capabilities(path=None) -> str:
    out = path or paths.audits / "cosmology_capabilities.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(build_cosmology_capabilities(), indent=2), encoding="utf-8")
    return str(out)


def write_cosmology_error_envelope(path=None) -> str:
    out = path or paths.audits / "cosmology_error_envelope.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(build_cosmology_error_envelope(), indent=2), encoding="utf-8")
    return str(out)


def write_all_cosmology_closure_audits() -> dict[str, str]:
    return {
        "cosmology_closure_report.json": write_cosmology_closure_report(),
        "cosmology_capabilities.json": write_cosmology_capabilities(),
        "cosmology_error_envelope.json": write_cosmology_error_envelope(),
    }
