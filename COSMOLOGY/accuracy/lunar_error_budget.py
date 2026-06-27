"""Phase 11 lunar error decomposition (measurement + documented estimates)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from COSMOLOGY.accuracy.drift_audit import build_drift_audit
from COSMOLOGY.core.engine import CosmicEngine
from COSMOLOGY.ephemeris.vsop87 import VSOP87Backend

from DATA.paths import paths


def build_lunar_error_budget(
    engine: CosmicEngine | None = None,
    drift_audit: dict[str, Any] | None = None,
) -> dict[str, Any]:
    audit = drift_audit or build_drift_audit(engine)
    moon_records = [
        r
        for r in audit["per_epoch_records"]
        if r.get("body") == "moon" and r.get("status") == "compared"
    ]

    lam_vals = [abs(r["delta_lambda_deg"]) for r in moon_records if "delta_lambda_deg" in r]
    beta_vals = [abs(r["delta_beta_deg"]) for r in moon_records if "delta_beta_deg" in r]
    dist_vals = [abs(r["delta_distance_au"]) for r in moon_records if "delta_distance_au" in r]

    def _stats(vals: list[float]) -> dict[str, float] | None:
        if not vals:
            return None
        n = len(vals)
        return {
            "mean": sum(vals) / n,
            "rms": (sum(v * v for v in vals) / n) ** 0.5,
            "max": max(vals),
            "n": n,
        }

    measured = {
        "delta_lambda_deg": _stats(lam_vals),
        "delta_beta_deg": _stats(beta_vals),
        "delta_distance_au": _stats(dist_vals),
    }

    # Decomposition: measured total anchored; categories are documented estimates
    # Literature order-of-magnitude: full ELP2000 ~0.001° vs Meeus ~0.004° RMS
    max_lam = measured["delta_lambda_deg"]["max"] if measured["delta_lambda_deg"] else 0.0
    rms_lam = measured["delta_lambda_deg"]["rms"] if measured["delta_lambda_deg"] else 0.0

    return {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "phase": "phase11",
        "reference": "Measured Moon errors from drift_audit vs Horizons DE441",
        "measured_errors": measured,
        "per_epoch": moon_records,
        "decomposition": {
            "meeus_truncation": {
                "type": "estimated",
                "basis": "Meeus Ch.47 full tables vs higher-order ELP2000 literature",
                "estimated_longitude_contribution_deg": min(0.004, rms_lam * 0.6),
                "note": "Primary implemented lunar model",
            },
            "missing_elp2000": {
                "type": "estimated",
                "basis": "ELP2000 not implemented; scaffold delegates to Meeus",
                "estimated_gain_if_implemented_deg": 0.002,
                "note": "Expected improvement order-of-magnitude from literature",
            },
            "frame_transform": {
                "type": "estimated",
                "basis": "Precession/nutation/aberration harmonization in Observatory",
                "estimated_longitude_contribution_deg": min(0.001, rms_lam * 0.15),
            },
            "emb_earth_proxy": {
                "type": "estimated",
                "basis": "VSOP87 Earth heliocentric used as EMB proxy in Sun/Moon geometry",
                "estimated_longitude_contribution_deg": min(0.0005, rms_lam * 0.05),
                "see_also": "DATA/audits/emb_error_audit.json",
            },
        },
        "phase12_assessment": {
            "measured_max_delta_lambda_deg": max_lam,
            "measured_rms_delta_lambda_deg": rms_lam,
            "meaningful_improvement_likely": max_lam > 0.003,
            "recommendation": (
                "Phase 12 ELP2000 + EMB recommended if measured Moon RMS exceeds "
                "~0.003° across drift epochs (current campaign establishes baseline)."
            ),
        },
    }


def write_lunar_error_budget(engine: CosmicEngine | None = None) -> Path:
    paths.audits.mkdir(parents=True, exist_ok=True)
    out = paths.audits / "lunar_error_budget.json"
    out.write_text(json.dumps(build_lunar_error_budget(engine), indent=2) + "\n", encoding="utf-8")
    return out
