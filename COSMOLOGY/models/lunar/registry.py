"""Lunar backend registry and production recommendation (Phase 12)."""

from __future__ import annotations

import json
from typing import Any

from DATA.paths import paths

LUNAR_RECOMMENDATION_AUDIT = "lunar_model_recommendation.json"
PHASE12_SCIENTIFIC_AUDIT = "phase12_scientific_audit.json"

LUNAR_MODELS: dict[str, dict[str, Any]] = {
    "MEEUS_CH47": {
        "source_tag": "MEEUS_CH47",
        "ephemeris_source": "MEEUS_LUNAR",
        "purpose": "Production geocentric Moon (Cosmology_v1 default)",
        "theory": "Meeus Astronomical Algorithms Ch. 47 (ELP2000-82B 60-term subset)",
        "coefficients": "COSMOLOGY.astronomy.meeus_ch47_tables (published Meeus tables)",
        "frame": "MEAN_ECLIPTIC_OF_DATE",
        "assumptions": [
            "Truncated periodic series (Tables 47.A/47.B)",
            "Earth eccentricity E factors on solar-argument terms",
            "Mean equinox of date longitude",
            "No full planetary/tidal/relativistic ELP perturbation blocks",
        ],
        "production": True,
    },
    "ELP2000_FULL": {
        "source_tag": "ELP2000_FULL",
        "ephemeris_source": "ELP2000_FULL",
        "purpose": "Parallel scientific lunar backend for comparison",
        "theory": "Chapront-Touzé & Chapront ELP 2000-82B (VI/79)",
        "coefficients": "DATA/reference/elp82b/ELP1–ELP36 (IMCCE published series)",
        "frame": "MEAN_ECLIPTIC_OF_DATE",
        "assumptions": [
            "Full main problem + Earth/Moon figure + planetary + tidal + relativistic series",
            "Published IMCCE coefficients only — no fitting",
            "ELP arguments W1–W3, T, ϖ′; Delaunay D, l′, l, F",
            "Mean-distance sentinel (99999.999) on distance perturbations",
            "Precession to mean equinox of date via accumulated precession polynomial",
            "Evaluator parity with elp82b_2.f under active validation (Phase 12)",
        ],
        "production": False,
    },
}


def load_lunar_recommendation_audit() -> dict[str, Any] | None:
    """Phase 12.3 closure audit lookup — documented recommendation source."""
    path = paths.audits / LUNAR_RECOMMENDATION_AUDIT
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def load_phase12_scientific_audit() -> dict[str, Any] | None:
    """Phase 12 initial scientific audit fallback."""
    path = paths.audits / PHASE12_SCIENTIFIC_AUDIT
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def recommended_lunar_model(audit: dict[str, Any] | None = None) -> str:
    """
    Production lunar model recommendation.

    Audit lookup order (Phase 12.3):
    1. Explicit ``audit`` argument if provided
    2. ``lunar_model_recommendation.json`` (closure audit)
    3. ``phase12_scientific_audit.json`` (Phase 12 initial audit)

    Does not auto-promote ELP2000 — requires measured improvement vs Meeus.
    """
    if audit is None:
        audit = load_lunar_recommendation_audit()
    if audit is None:
        audit = load_phase12_scientific_audit()

    if not audit:
        return "MEEUS_CH47"

    if audit.get("recommended_model"):
        recommended = str(audit["recommended_model"])
        if recommended in LUNAR_MODELS:
            return recommended

    decision = audit.get("production_decision", {})
    if decision.get("recommended_model"):
        return str(decision["recommended_model"])

    elp = audit.get("lunar_comparison", {}).get("elp2000_full", {})
    meeus = audit.get("lunar_comparison", {}).get("meeus_ch47", {})
    elp_rms = (elp.get("delta_lambda_deg") or {}).get("rms") or elp.get("rms")
    meeus_rms = (meeus.get("delta_lambda_deg") or {}).get("rms") or meeus.get("rms")
    if elp_rms is None or meeus_rms is None:
        return "MEEUS_CH47"
    if elp_rms < meeus_rms * 0.95 and elp_rms < 0.003:
        return "ELP2000_FULL"
    return "MEEUS_CH47"
