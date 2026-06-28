"""Phase 11 scientific validity statement — measured results only."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from COSMOLOGY.accuracy.barycentric_stability import build_barycentric_stability_report
from COSMOLOGY.accuracy.drift_audit import build_accuracy_envelope, build_drift_audit
from COSMOLOGY.accuracy.emb_error_audit import build_emb_error_audit
from COSMOLOGY.accuracy.lunar_error_budget import build_lunar_error_budget
from COSMOLOGY.core.engine import CosmicEngine
from COSMOLOGY.ephemeris.vsop87 import VSOP87Backend
from COSMOLOGY.observatory.barycentric_validation import build_barycentric_validation_report
from COSMOLOGY.reference.drift_epochs import DRIFT_VALIDATION_EPOCHS

from DATA.paths import paths


def build_scientific_validity_statement(
    engine: CosmicEngine | None = None,
) -> dict[str, Any]:
    eng = engine or CosmicEngine(VSOP87Backend())
    drift = build_drift_audit(eng)
    envelope = build_accuracy_envelope(drift)
    lunar = build_lunar_error_budget(eng, drift)
    emb = build_emb_error_audit(eng)
    bary_stab = build_barycentric_stability_report(eng)
    bary_val = build_barycentric_validation_report(eng)

    planetary_pos: list[float] = []
    for body, summary in drift["summary_by_body"].items():
        if body in ("sun", "moon"):
            continue
        pe = summary.get("position_error_km")
        if pe and isinstance(pe.get("max_abs"), (int, float)):
            planetary_pos.append(pe["max_abs"])

    sun_lam = drift["summary_by_body"].get("sun", {}).get("delta_lambda_deg", {})
    moon_meas = lunar.get("measured_errors", {}).get("delta_lambda_deg", {})

    bary_sun_errs: list[float] = []
    for ep in bary_val.get("bodies", {}).get("sun", {}).get("epochs", {}).values():
        p = ep.get("position_error_km")
        if isinstance(p, (int, float)):
            bary_sun_errs.append(p)

    return {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "phase": "phase11",
        "disclaimer": (
            "Measured validation results against frozen Horizons DE441 exports. "
            "No calibration was applied."
        ),
        "tested_time_span": {
            "drift_epochs_utc": [m["utc_iso"] for m in DRIFT_VALIDATION_EPOCHS.values()],
            "year_range": "1600–3000",
            "stability_years": bary_stab.get("years_tested"),
        },
        "planetary_accuracy": {
            "source": "drift_audit.json heliocentric position_error_km",
            "max_position_error_km": max(planetary_pos) if planetary_pos else None,
            "min_max_position_error_km": (
                {"min": min(planetary_pos), "max": max(planetary_pos)} if planetary_pos else None
            ),
            "accuracy_envelope": envelope.get("bodies"),
        },
        "lunar_accuracy": {
            "source": "drift_audit.json geocentric angles",
            "measured_delta_lambda_deg": moon_meas,
            "max_measured_delta_lambda_deg": moon_meas.get("max") if moon_meas else None,
        },
        "solar_accuracy": {
            "source": "drift_audit.json",
            "delta_lambda_deg": sun_lam,
        },
        "barycentric_accuracy": {
            "source": "barycentric_validation_report.json",
            "sun_position_error_km": {
                "min": min(bary_sun_errs) if bary_sun_errs else None,
                "max": max(bary_sun_errs) if bary_sun_errs else None,
            },
            "stability_finite": bary_stab.get("overall_finite"),
        },
        "emb_gap": {
            "source": "emb_error_audit.json",
            "summary": emb.get("summary"),
        },
        "known_limitations": [
            "VSOP87B truncated to published IMCCE series — drift grows at extreme epochs",
            "Lunar model: Meeus Ch.47 (not full ELP2000)",
            "Earth heliocentric used as EMB proxy in SSB and Sun geometry",
            "No DE441/SPICE dynamical backend",
            "Horizons validation only — never used to modify coefficients",
        ],
        "subsystem_dominance": {
            "planets": "VSOP87 truncation vs DE441 at outer epochs",
            "moon": "Meeus lunar — likely dominant remaining geocentric error",
            "barycentric": "Mass-weighted SSB from VSOP87 states — ~100–200 km Sun@SSB",
            "emb": "Earth vs EMB offset measurable — Phase 12 target",
        },
    }


def write_scientific_validity_statement(engine: CosmicEngine | None = None) -> Path:
    paths.audits.mkdir(parents=True, exist_ok=True)
    out = paths.audits / "scientific_validity_statement.json"
    out.write_text(
        json.dumps(build_scientific_validity_statement(engine), indent=2) + "\n",
        encoding="utf-8",
    )
    return out


def write_validity_markdown(engine: CosmicEngine | None = None) -> Path:
    stmt = build_scientific_validity_statement(engine)
    lines = [
        "# Cosmology_v1 — Scientific Validity Statement (Phase 11)",
        "",
        stmt["disclaimer"],
        "",
        "## Tested span",
        "",
        f"- Drift validation epochs: {stmt['tested_time_span']['year_range']}",
        f"- Barycentric stability years: {stmt['tested_time_span']['stability_years']}",
        "",
        "## Planetary accuracy (heliocentric position, km)",
        "",
    ]
    pa = stmt["planetary_accuracy"]
    if pa.get("min_max_position_error_km"):
        mm = pa["min_max_position_error_km"]
        lines.append(f"- Max position error range: {mm['min']:.1f} – {mm['max']:.1f} km")
    lines.extend(
        [
            "",
            "## Lunar accuracy (Δλ, degrees)",
            "",
        ]
    )
    la = stmt["lunar_accuracy"].get("measured_delta_lambda_deg")
    if la:
        lines.append(f"- RMS: {la['rms']:.6f}°")
        lines.append(f"- Max: {la['max']:.6f}°")
    lines.extend(
        [
            "",
            "## Barycentric (Sun @ SSB, km)",
            "",
        ]
    )
    ba = stmt["barycentric_accuracy"]["sun_position_error_km"]
    if ba.get("min") is not None:
        lines.append(f"- Range: {ba['min']:.1f} – {ba['max']:.1f} km")
    lines.extend(
        [
            "",
            "## Known limitations",
            "",
        ]
        + [f"- {x}" for x in stmt["known_limitations"]]
    )
    out = paths.root.parent / "docs" / "PHASE11_VALIDITY.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out
