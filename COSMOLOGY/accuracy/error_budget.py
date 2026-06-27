"""Approximate error budget (transparency over precision)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from DATA.paths import paths as data_paths

_ERROR_BUDGET_PATH = data_paths.audits / "error_budget.json"


def build_error_budget() -> dict:
    return {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "note": (
            "Contributions are engineering estimates from model architecture, "
            "not fitted to validation data."
        ),
        "bodies": {
            "sun": {
                "dominant_sources": [
                    {
                        "source": "frame_conversion",
                        "estimated_contribution_deg": 0.05,
                        "note": "J2000 VSOP87 + aberration vs JPL apparent ecliptic-of-date",
                    },
                    {
                        "source": "VSOP87_truncation",
                        "estimated_contribution_deg": 0.02,
                        "note": "Truncated L/B/R series for Earth heliocentric",
                    },
                    {
                        "source": "nutation_precession_model",
                        "estimated_contribution_deg": 0.01,
                        "note": "IAU 2000B 77-term nutation; harmonization residual",
                    },
                    {
                        "source": "time_scale_conversion",
                        "estimated_contribution_deg": 0.001,
                        "note": "TDB−TT approximation Morrison & Stephenson",
                    },
                ]
            },
            "moon": {
                "dominant_sources": [
                    {
                        "source": "lunar_theory_truncation",
                        "estimated_contribution_deg": 0.005,
                        "note": "Meeus Ch. 47 full tables; mean ecliptic vs JPL apparent",
                    },
                    {
                        "source": "frame_conversion",
                        "estimated_contribution_deg": 0.003,
                        "note": "Mean ecliptic of date vs apparent ecliptic-of-date",
                    },
                    {
                        "source": "numerical_precision",
                        "estimated_contribution_deg": 1e-6,
                        "note": "float64 pipeline",
                    },
                ]
            },
            "mercury": {
                "dominant_sources": [
                    {"source": "VSOP87_truncation", "estimated_contribution_deg": 0.5},
                    {"source": "distance_placeholder", "estimated_contribution_au": 0.3},
                ]
            },
            "venus": {
                "dominant_sources": [
                    {"source": "VSOP87_truncation", "estimated_contribution_deg": 0.3},
                    {"source": "distance_placeholder", "estimated_contribution_au": 0.2},
                ]
            },
            "mars": {
                "dominant_sources": [
                    {"source": "VSOP87_truncation", "estimated_contribution_deg": 0.4},
                    {"source": "distance_placeholder", "estimated_contribution_au": 0.25},
                ]
            },
            "jupiter": {
                "dominant_sources": [
                    {"source": "VSOP87_truncation", "estimated_contribution_deg": 0.2},
                    {"source": "distance_placeholder", "estimated_contribution_au": 0.5},
                ]
            },
            "saturn": {
                "dominant_sources": [
                    {"source": "VSOP87_truncation", "estimated_contribution_deg": 0.15},
                    {"source": "distance_placeholder", "estimated_contribution_au": 0.5},
                ]
            },
            "uranus": {
                "dominant_sources": [
                    {"source": "VSOP87_truncation", "estimated_contribution_deg": 0.3},
                    {"source": "distance_placeholder", "estimated_contribution_au": 0.6},
                ]
            },
            "neptune": {
                "dominant_sources": [
                    {"source": "VSOP87_truncation", "estimated_contribution_deg": 0.3},
                    {"source": "distance_placeholder", "estimated_contribution_au": 0.6},
                ]
            },
            "pluto": {
                "dominant_sources": [
                    {
                        "source": "not_implemented",
                        "estimated_contribution_deg": None,
                        "note": "No VSOP87/DE pluto series in Core Engine",
                    }
                ]
            },
        },
        "global": [
            {
                "source": "precession",
                "model": "IAU 2006 P03",
                "estimated_contribution_deg": 0.01,
            },
            {
                "source": "nutation",
                "model": "IAU 2000B truncated 77-term",
                "estimated_contribution_deg": 0.003,
            },
            {
                "source": "numerical_precision",
                "estimated_contribution": "sub-arcsecond for Moon; arcminute-class for outer planets",
            },
        ],
    }


def write_error_budget() -> Path:
    _ERROR_BUDGET_PATH.parent.mkdir(parents=True, exist_ok=True)
    payload = build_error_budget()
    _ERROR_BUDGET_PATH.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return _ERROR_BUDGET_PATH
