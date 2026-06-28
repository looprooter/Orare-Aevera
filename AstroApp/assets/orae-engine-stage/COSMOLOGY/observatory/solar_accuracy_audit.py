"""Phase 12.5 — solar accuracy report, summary, and audit orchestrator."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from COSMOLOGY.accuracy.solar_accuracy_history import write_solar_accuracy_history
from COSMOLOGY.core.engine import CosmicEngine
from COSMOLOGY.ephemeris.vsop87 import VSOP87Backend
from COSMOLOGY.observatory.crosscheck import compare_body
from COSMOLOGY.observatory.solar_apparent_pipeline import write_solar_apparent_pipeline
from COSMOLOGY.observatory.solar_audit_common import (
    HISTORICAL_EPOCH_IDS,
    epoch_t_atomic,
    load_horizons_sun,
)
from COSMOLOGY.observatory.solar_earth_dependency import (
    build_solar_earth_dependency,
    write_solar_earth_dependency,
)
from COSMOLOGY.observatory.solar_error_decomposition import (
    build_solar_error_decomposition,
    write_solar_error_decomposition,
)
from COSMOLOGY.observatory.solar_frame_audit import (
    build_solar_frame_audit,
    write_solar_frame_audit,
)
from COSMOLOGY.observatory.solar_pipeline_stages import stats
from COSMOLOGY.reference.drift_epochs import DRIFT_VALIDATION_EPOCHS
from DATA.paths import paths


def build_solar_accuracy_report() -> dict[str, Any]:
    eng = CosmicEngine(VSOP87Backend())
    historical: list[dict[str, Any]] = []
    all_epochs: list[dict[str, Any]] = []
    lam_hist: list[float] = []
    lam_all: list[float] = []

    for epoch_id in DRIFT_VALIDATION_EPOCHS:
        t = epoch_t_atomic(epoch_id)
        meta = DRIFT_VALIDATION_EPOCHS[epoch_id]
        hz = load_horizons_sun(epoch_id)
        if not hz:
            continue
        sun = eng.backend.sun_position(t)
        xc = compare_body(
            "sun",
            {
                "ecliptic_longitude_deg": sun.ecliptic_longitude_deg,
                "ecliptic_latitude_deg": sun.ecliptic_latitude_deg,
                "distance_au": sun.distance_au,
                "frame": sun.frame.value,
            },
            hz,
            "NASA/JPL Horizons DE441",
            t,
        )
        rec = {
            "epoch_id": epoch_id,
            "utc_iso": meta["utc_iso"],
            "year": meta.get("year"),
            "delta_lambda_deg": float(xc["delta_lambda"]),
            "delta_beta_deg": float(xc["delta_beta"]),
            "delta_distance_au": float(xc["delta_distance"]),
            "conversion_applied": xc["conversion_applied"],
        }
        all_epochs.append(rec)
        lam_all.append(rec["delta_lambda_deg"])
        if epoch_id in HISTORICAL_EPOCH_IDS:
            historical.append(rec)
            lam_hist.append(rec["delta_lambda_deg"])

    hist_stats = stats(lam_hist)
    all_stats = stats(lam_all)

    return {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "phase": "phase12.5",
        "reference": "NASA/JPL Horizons DE441 drift-validation",
        "comparison_note": "Production VSOP87Backend.sun_position + Observatory harmonization",
        "historical_epochs": list(HISTORICAL_EPOCH_IDS),
        "historical_per_epoch": historical,
        "historical_delta_lambda_deg": hist_stats,
        "full_drift_grid_delta_lambda_deg": all_stats,
        "baseline_reference": {
            "near_term_rms_deg": hist_stats["rms"] if hist_stats else None,
            "full_grid_rms_deg": all_stats["rms"] if all_stats else None,
            "note": (
                "Baseline ~0.06° RMS applies to near-term epochs; full 1600–3000 grid "
                "RMS is larger due to distant-epoch VSOP87 drift"
            ),
        },
        "epoch_of_max_abs_error": (
            max(all_epochs, key=lambda r: abs(r["delta_lambda_deg"])) if all_epochs else None
        ),
    }


def build_solar_phase12_5_summary() -> dict[str, Any]:
    report = build_solar_accuracy_report()
    decomp = build_solar_error_decomposition()
    earth = build_solar_earth_dependency()
    frame = build_solar_frame_audit()

    pct = decomp.get("estimated_percentage_breakdown", {})
    corr = earth.get("correlation_earth_lon_vs_sun_lon")
    earth_pct = pct.get("earth_model_pct", 0.0)

    if earth_pct > 40 and corr is not None and abs(corr) > 0.7:
        primary = "A"
        primary_label = "Earth model limited"
        largest_gain = "Improve VSOP87 Earth heliocentric ephemeris"
    elif abs(decomp["category_contributions_mean_deg"].get("precession_contribution_deg", 0)) > 0.01:
        primary = "C"
        primary_label = "Frame mismatch (precession/nutation harmonization vs Horizons)"
        largest_gain = (
            "Full vector apparent pipeline (not longitude-only harmonization at compare time)"
        )
    elif abs(decomp["category_contributions_mean_deg"].get("aberration_contribution_deg", 0)) > 0.005:
        primary = "B"
        primary_label = "Apparent correction limited (aberration model)"
        largest_gain = "Upgrade to velocity-based annual aberration (JPL-style)"
    else:
        primary = "D"
        primary_label = "Already near practical limit for VSOP87+Meeus aberration pipeline"
        largest_gain = "Marginal gains; DE441 import needed for sub-0.03° campaign RMS"

    return {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "phase": "phase12.5",
        "mission": "Solar accuracy decomposition — measurement only, no production changes",
        "measured_baseline": {
            "sun_rms_delta_lambda_deg_historical": report["historical_delta_lambda_deg"],
            "sun_rms_delta_lambda_deg_full_grid": report["full_drift_grid_delta_lambda_deg"],
            "moon_rms_delta_lambda_deg_reference": 0.0055,
            "planets_status": "99%+ validated on drift grid (Phase 11)",
        },
        "question_1_percentage_breakdown": pct,
        "question_2_largest_single_improvement_for_rms_below_0_03_deg": largest_gain,
        "question_3_primary_limit": {
            "choice": primary,
            "label": primary_label,
            "evidence": {
                "earth_model_pct": earth_pct,
                "earth_sun_correlation": corr,
                "aberration_mean_contribution_deg": decomp["category_contributions_mean_deg"][
                    "aberration_contribution_deg"
                ],
                "precession_mean_contribution_deg": decomp["category_contributions_mean_deg"][
                    "precession_contribution_deg"
                ],
                "frame_determination": frame["scientific_determination"],
            },
        },
        "artifacts": [
            "solar_accuracy_report.json",
            "solar_error_decomposition.json",
            "solar_earth_dependency.json",
            "solar_frame_audit.json",
            "solar_apparent_pipeline.json",
            "solar_accuracy_history.json",
        ],
    }


def write_solar_accuracy_report(path=None) -> str:
    out = path or paths.audits / "solar_accuracy_report.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(build_solar_accuracy_report(), indent=2), encoding="utf-8")
    return str(out)


def write_solar_phase12_5_summary(path=None) -> str:
    out = path or paths.audits / "solar_phase12_5_summary.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(build_solar_phase12_5_summary(), indent=2), encoding="utf-8")
    return str(out)


def write_all_phase12_5_audits() -> dict[str, str]:
    return {
        "solar_accuracy_report.json": write_solar_accuracy_report(),
        "solar_error_decomposition.json": write_solar_error_decomposition(),
        "solar_earth_dependency.json": write_solar_earth_dependency(),
        "solar_frame_audit.json": write_solar_frame_audit(),
        "solar_apparent_pipeline.json": write_solar_apparent_pipeline(),
        "solar_accuracy_history.json": write_solar_accuracy_history(),
        "solar_phase12_5_summary.json": write_solar_phase12_5_summary(),
    }
