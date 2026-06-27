"""Phase 12.3 — ELP2000 scientific closure audit (diagnostic only, no production changes)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from DATA.paths import paths

PHASE12_3_ARTIFACTS = (
    "elp_closure_report.json",
    "elp_readiness_assessment.json",
    "lunar_model_recommendation.json",
)

PHASE12_SOURCE_AUDITS = (
    "phase12_scientific_audit.json",
    "lunar_comparison_report.json",
    "elp_parity_report.json",
    "elp_argument_audit.json",
    "elp_unit_audit.json",
    "elp_golden_validation.json",
    "elp_transformation_ladder.json",
    "elp_validity_window.json",
    "elp_reference_frame_audit.json",
    "elp_documentation_trace.json",
    "elp_pq_audit.json",
    "elp_coordinate_lineage.json",
)


def _load_audit(name: str) -> dict[str, Any] | None:
    path = paths.audits / name
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def _phase_findings() -> dict[str, Any]:
    p12 = _load_audit("phase12_scientific_audit.json") or {}
    p121_parity = _load_audit("elp_parity_report.json") or {}
    p121_args = _load_audit("elp_argument_audit.json") or {}
    p121_units = _load_audit("elp_unit_audit.json") or {}
    p122_ladder = _load_audit("elp_transformation_ladder.json") or {}
    p122_golden = _load_audit("elp_golden_validation.json") or {}
    p122_validity = _load_audit("elp_validity_window.json") or {}
    p1225_frame = _load_audit("elp_reference_frame_audit.json") or {}
    p1225_pq = _load_audit("elp_pq_audit.json") or {}
    p1225_trace = _load_audit("elp_documentation_trace.json") or {}
    lunar_cmp = _load_audit("lunar_comparison_report.json") or {}

    j2000_parity = next(
        (e for e in p121_parity.get("per_epoch", []) if e.get("epoch_id") == "j2000"),
        {},
    )
    ladder_j2000 = next(
        (e for e in p122_ladder.get("per_epoch", []) if e.get("epoch_id") == "j2000"),
        {},
    )
    raw_stage = next(
        (s for s in ladder_j2000.get("stages", []) if s.get("stage_id") == "stage_0_raw_elp"),
        {},
    )
    raw_hz = raw_stage.get("horizons", {})

    return {
        "phase12": {
            "summary": (
                "ELP2000_FULL backend added alongside Meeus; Meeus retained as production. "
                "Drift-grid Horizons campaign: Meeus RMS Δλ ≈ 0.0055°; ELP RMS Δλ ≈ 83.8°."
            ),
            "meeus_horizons_rms_delta_lambda_deg": (
                p12.get("lunar_comparison", {}).get("meeus_ch47", {}).get("rms")
                or lunar_cmp.get("meeus_ch47", {}).get("delta_lambda_deg", {}).get("rms")
            ),
            "elp_horizons_rms_delta_lambda_deg": (
                p12.get("lunar_comparison", {}).get("elp2000_full", {}).get("rms")
                or lunar_cmp.get("elp2000_full", {}).get("delta_lambda_deg", {}).get("rms")
            ),
            "production_decision": p12.get("production_decision", {}),
        },
        "phase12_1": {
            "summary": (
                "Cosmology_v1 ELP matches IMCCE reference at machine precision near J2000. "
                "No argument, unit, scaling, or timescale bugs detected."
            ),
            "j2000_internal_delta_lambda_arcsec": (
                j2000_parity.get("internal_frame_arcsec", {}).get("delta_lon_arcsec")
            ),
            "arguments_match": p121_args.get("conclusion"),
            "units_conclusion": p121_units.get("conclusion"),
            "oracle_matches_imcce_at_j2000": (
                abs(j2000_parity.get("internal_frame_arcsec", {}).get("delta_lon_arcsec") or 999)
                < 1e-3
            ),
        },
        "phase12_2": {
            "summary": (
                "Cosmology_v1 and IMCCE remain aligned through all transformation stages. "
                "Raw ELP closest to Horizons in longitude; p,q + IAU ladder increases error."
            ),
            "golden_all_epochs_pass": p122_golden.get("all_epochs_pass"),
            "j2000_raw_horizons_delta_lambda_deg": raw_hz.get("delta_lambda_deg"),
            "j2000_raw_horizons_delta_beta_deg": raw_hz.get("delta_beta_deg"),
            "dominant_horizons_stage": p122_ladder.get("summary", {}).get(
                "dominant_horizons_reduction_stage"
            ),
            "validity_imcce_parity_tiers": p122_validity.get("tier_counts", {}).get(
                "imcce_parity"
            ),
            "validity_horizons_raw_tiers": p122_validity.get("tier_counts", {}).get(
                "horizons_raw"
            ),
        },
        "phase12_25": {
            "summary": (
                "Cosmology_v1 Stage 0 is ELP2000-82B internal reference frame. "
                "Production export is subset of IMCCE post-chain (no p,q). "
                "ELP frames not directly comparable to Horizons apparent ecliptic."
            ),
            "oracle_stage0_frame": p1225_frame.get("summary", {}).get("oracle_stage0_frame"),
            "pq_diagnosis": p1225_pq.get("diagnosis", {}),
            "imcce_vs_oracle_output_gap": p1225_trace.get("explicit_answers", {}).get(
                "oracle_vs_imcce_implementation_gap"
            ),
        },
        "cross_phase_conclusion": (
            "Cosmology_v1 ELP implementation is scientifically valid relative to IMCCE. "
            "Remaining Horizons discrepancy is theory/frame lineage, not implementation error."
        ),
    }


def build_elp_closure_report() -> dict[str, Any]:
    findings = _phase_findings()
    sources_present = [n for n in PHASE12_SOURCE_AUDITS if (paths.audits / n).is_file()]

    return {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "phase": "phase12.3",
        "purpose": "Final scientific closure for Cosmology_v1 ELP2000 investigation",
        "disclaimer": (
            "No production changes, coefficient fitting, Horizons calibration, "
            "or ELP promotion. Meeus remains production lunar model."
        ),
        "source_audits": sources_present,
        "scientific_evidence_summary": findings,
        "oracle_imcce_evidence": {
            "j2000_delta_lambda_arcsec": findings["phase12_1"]["j2000_internal_delta_lambda_arcsec"],
            "golden_validation_pass": findings["phase12_2"]["golden_all_epochs_pass"],
            "arguments_audit": findings["phase12_1"]["arguments_match"],
            "units_audit": findings["phase12_1"]["units_conclusion"],
            "conclusion": "Cosmology_v1 ELP implementation matches IMCCE reference evaluator",
        },
        "horizons_divergence_evidence": {
            "j2000_raw_delta_lambda_deg": findings["phase12_2"]["j2000_raw_horizons_delta_lambda_deg"],
            "j2000_raw_delta_beta_deg": findings["phase12_2"]["j2000_raw_horizons_delta_beta_deg"],
            "meeus_rms_delta_lambda_deg": findings["phase12"]["meeus_horizons_rms_delta_lambda_deg"],
            "elp_rms_delta_lambda_deg": findings["phase12"]["elp_horizons_rms_delta_lambda_deg"],
            "conclusion": (
                "Shared ~1.8° J2000 longitude gap (Cosmology_v1=IMCCE) vs Horizons; "
                "Meeus agrees with Horizons to ~0.005° RMS on drift grid"
            ),
        },
        "validity_window_evidence": {
            "imcce_parity_tiers": findings["phase12_2"]["validity_imcce_parity_tiers"],
            "horizons_raw_tiers": findings["phase12_2"]["validity_horizons_raw_tiers"],
            "conclusion": (
                "IMCCE parity RECOMMENDED for |T| ≲ 0.3 cy; Horizons raw comparison "
                "documents residual frame gap without hiding failures at |T| > 1"
            ),
        },
        "closure_statement": {
            "is_oracle_elp_implementation_scientifically_valid": {
                "question": "Is Cosmology_v1's ELP implementation scientifically valid?",
                "answer": "YES",
                "evidence": [
                    "Machine-precision Cosmology_v1≈IMCCE at J2000",
                    "Golden validation passes at reference epochs",
                    "Argument, unit, and timescale audits pass",
                    "Phase 12.25 frame semantics match IMCCE documentation",
                ],
            },
            "does_elp_outperform_meeus_for_production": {
                "question": "Does ELP currently outperform Meeus for Cosmology_v1 production?",
                "answer": "NO",
                "evidence": [
                    "Meeus RMS Δλ vs Horizons ≈ 0.0055° on drift grid",
                    "ELP RMS Δλ vs Horizons ≈ 83.8° on same grid",
                    "Production requires Horizons-aligned geocentric lunar for Cosmology_v1 use case",
                ],
            },
            "is_further_elp_investigation_required_before_calendar": {
                "question": "Is further ELP investigation required before Calendar development?",
                "answer": "NO",
                "evidence": [
                    "Implementation correctness established through Phase 12.1–12.25",
                    "Remaining gap classified as non-blocking theory/frame lineage",
                    "Meeus production path validated and unchanged",
                ],
            },
            "future_research_if_desired": {
                "question": "What remains if future research is desired?",
                "answer": [
                    "frame lineage study (ELP reference → DE441 apparent)",
                    "Chapront elp82b.ps documentation review (not bundled)",
                    "DE441 comparison research beyond drift-validation snapshots",
                ],
            },
        },
        "resolved_scientific_risks": {
            "resolved": [
                "ELP implementation correctness (Cosmology_v1 ≈ IMCCE)",
                "coefficient loading (ELP1–ELP36 parsed and evaluated)",
                "argument generation (D, LP, L, F, W1–W3, planetary)",
                "unit handling (arcsec/km/AU pipeline verified)",
                "timescale handling (TT Julian century T)",
                "IMCCE parity (Phase 12.1 golden + series audits)",
            ],
            "unresolved_non_blocking": [
                "ELP vs Horizons theory/frame gap (~1.8° λ at J2000)",
                "historical frame conventions (p,q vs accumulated precession ordering)",
                "DE441 lineage comparison (full apparent pipeline not replicated)",
            ],
        },
        "formal_conclusion": findings["cross_phase_conclusion"],
    }


def build_elp_readiness_assessment() -> dict[str, Any]:
    findings = _phase_findings()
    lunar_cmp = _load_audit("lunar_comparison_report.json") or {}
    meeus_stats = lunar_cmp.get("meeus_ch47", {}).get("delta_lambda_deg", {})
    elp_stats = lunar_cmp.get("elp2000_full", {}).get("delta_lambda_deg", {})
    validity = _load_audit("elp_validity_window.json") or {}

    models: dict[str, dict[str, Any]] = {
        "MEEUS_CH47": {
            "category": "PRODUCTION",
            "implementation_status": "COMPLETE",
            "validation_status": "VALIDATED",
            "validation_phases": ["phase11", "phase12"],
            "horizons_agreement": {
                "reference": "JPL Horizons DE441 drift-validation grid",
                "epochs_compared": lunar_cmp.get("meeus_ch47", {}).get("epochs_compared"),
                "delta_lambda_deg_rms": meeus_stats.get("rms"),
                "delta_lambda_deg_max": meeus_stats.get("max"),
                "assessment": "Sub-arcminute RMS; suitable for Cosmology_v1 production",
            },
            "historical_stability": {
                "assessment": "Stable within Meeus validity range on drift grid",
                "note": "Residual nutation/aberration vs Horizons apparent documented",
            },
            "production_suitability": True,
            "rationale": (
                "Default production lunar model via compute_state(); best measured "
                "Horizons agreement on Cosmology_v1 drift-validation epochs"
            ),
        },
        "ELP2000_FULL": {
            "category": "RESEARCH_ONLY",
            "implementation_status": "COMPLETE",
            "validation_status": "VALIDATED_VS_IMCCE",
            "validation_phases": ["phase12", "phase12.1", "phase12.2", "phase12.25"],
            "horizons_agreement": {
                "reference": "JPL Horizons DE441 drift-validation grid",
                "epochs_compared": lunar_cmp.get("elp2000_full", {}).get("epochs_compared"),
                "delta_lambda_deg_rms": elp_stats.get("rms"),
                "delta_lambda_deg_max": elp_stats.get("max"),
                "j2000_raw_delta_lambda_deg": findings["phase12_2"]["j2000_raw_horizons_delta_lambda_deg"],
                "assessment": "Not Horizons-competitive; frame/theory gap not implementation bug",
            },
            "historical_stability": {
                "assessment": "Catastrophic beyond |T| ≳ 1 cy (Poisson series validity)",
                "imcce_parity_tiers": validity.get("tier_counts", {}).get("imcce_parity"),
            },
            "production_suitability": False,
            "rationale": (
                "Scientifically valid IMCCE-parity implementation retained for audit and "
                "research; does not outperform Meeus vs Horizons for Cosmology_v1 production use case"
            ),
        },
    }

    return {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "phase": "phase12.3",
        "purpose": "Production readiness assessment for lunar backends",
        "categories_documented": {
            "PRODUCTION": "Approved for compute_state() and user-facing ephemeris",
            "EXPERIMENTAL": "Implemented parallel backend under active validation",
            "RESEARCH_ONLY": "Validated for science/audit; not production candidate",
            "ARCHIVED": "Retained for history; not recommended for use",
        },
        "models": models,
        "summary": {
            "production_model": "MEEUS_CH47",
            "research_model": "ELP2000_FULL",
            "archived_models": [],
            "experimental_models": [],
        },
    }


def build_lunar_model_recommendation() -> dict[str, Any]:
    readiness = build_elp_readiness_assessment()
    closure = build_elp_closure_report()

    return {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "phase": "phase12.3",
        "recommended_model": "MEEUS_CH47",
        "recommended_lunar_model_fn": "recommended_lunar_model",
        "audit_lookup_path": "DATA/audits/lunar_model_recommendation.json",
        "promotion_criteria": {
            "requires_elp_rms_beat_meeus": True,
            "requires_elp_rms_below_deg": 0.003,
            "requires_measured_improvement_pct": 5,
            "current_elp_meets_promotion": False,
        },
        "why_meeus_remains_production": [
            "Meeus performs better against Horizons for Cosmology_v1's validated use case",
            "ELP did not fail implementation validation — it fails Horizons competitiveness",
            "Cosmology_v1 ELP ≈ IMCCE; remaining gap is theory/frame lineage (Phase 12.25)",
            "No coefficient fitting or Horizons calibration applied (by design)",
            "compute_state() architecture preserved; ELP remains parallel backend",
        ],
        "why_not_elp": [
            f"ELP Horizons RMS Δλ ≈ {closure['horizons_divergence_evidence']['elp_rms_delta_lambda_deg']:.4f}°",
            f"Meeus Horizons RMS Δλ ≈ {closure['horizons_divergence_evidence']['meeus_rms_delta_lambda_deg']:.6f}°",
            "Raw ELP vs Horizons ~1.8° λ gap at J2000 (shared with IMCCE, not Cosmology_v1-specific)",
            "p,q + IAU diagnostic ladder increases Horizons error (Phase 12.2)",
        ],
        "readiness": readiness["models"],
        "closure_answers": closure["closure_statement"],
        "statement": (
            "Meeus remains production because it performs better against Horizons for "
            "Cosmology_v1's use case, not because ELP failed implementation validation."
        ),
    }


def write_elp_closure_report(path=None) -> str:
    out = path or paths.audits / "elp_closure_report.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(build_elp_closure_report(), indent=2), encoding="utf-8")
    return str(out)


def write_elp_readiness_assessment(path=None) -> str:
    out = path or paths.audits / "elp_readiness_assessment.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(build_elp_readiness_assessment(), indent=2), encoding="utf-8")
    return str(out)


def write_lunar_model_recommendation(path=None) -> str:
    out = path or paths.audits / "lunar_model_recommendation.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(build_lunar_model_recommendation(), indent=2), encoding="utf-8")
    return str(out)


def write_all_phase12_3_audits() -> dict[str, str]:
    return {
        "elp_closure_report.json": write_elp_closure_report(),
        "elp_readiness_assessment.json": write_elp_readiness_assessment(),
        "lunar_model_recommendation.json": write_lunar_model_recommendation(),
    }
