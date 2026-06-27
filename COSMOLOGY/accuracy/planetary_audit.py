"""Generate planetary implementation audit (Phase 7)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from DATA.paths import paths as data_paths

_AUDIT_PATH = data_paths.audits / "planetary_audit.json"

# Documented pre-Phase-7 state (from code review)
_PRE_PHASE7 = {
    "mercury": {
        "longitude_source": "VSOP87D L0 truncated",
        "latitude_source": "placeholder 0.0",
        "radius_source": "placeholder 1.0 AU",
        "position_source": "spherical L,B,R with placeholder B/R",
        "velocity_source": "none",
        "known_placeholders": ["latitude", "radius", "velocity"],
    },
    "venus": {
        "longitude_source": "VSOP87D L0 truncated",
        "latitude_source": "placeholder 0.0",
        "radius_source": "placeholder 1.0 AU",
        "position_source": "spherical L,B,R with placeholder B/R",
        "velocity_source": "none",
        "known_placeholders": ["latitude", "radius", "velocity"],
    },
    "earth": {
        "longitude_source": "VSOP87D L0-L2 full",
        "latitude_source": "VSOP87D B0",
        "radius_source": "VSOP87D R0-R1",
        "position_source": "spherical L,B,R heliocentric",
        "velocity_source": "none",
        "known_placeholders": ["velocity"],
    },
    "mars": {
        "longitude_source": "VSOP87D L0 truncated",
        "latitude_source": "placeholder 0.0",
        "radius_source": "placeholder 1.0 AU",
        "position_source": "spherical L,B,R with placeholder B/R",
        "velocity_source": "none",
        "known_placeholders": ["latitude", "radius", "velocity"],
    },
    "jupiter": {
        "longitude_source": "VSOP87D L0 truncated",
        "latitude_source": "placeholder 0.0",
        "radius_source": "placeholder 1.0 AU",
        "position_source": "spherical L,B,R with placeholder B/R",
        "velocity_source": "none",
        "known_placeholders": ["latitude", "radius", "velocity"],
    },
    "saturn": {
        "longitude_source": "VSOP87D L0 truncated",
        "latitude_source": "placeholder 0.0",
        "radius_source": "placeholder 1.0 AU",
        "position_source": "spherical L,B,R with placeholder B/R",
        "velocity_source": "none",
        "known_placeholders": ["latitude", "radius", "velocity"],
    },
    "uranus": {
        "longitude_source": "VSOP87D L0 truncated",
        "latitude_source": "placeholder 0.0",
        "radius_source": "placeholder 1.0 AU",
        "position_source": "spherical L,B,R with placeholder B/R",
        "velocity_source": "none",
        "known_placeholders": ["latitude", "radius", "velocity"],
    },
    "neptune": {
        "longitude_source": "VSOP87D L0 truncated",
        "latitude_source": "placeholder 0.0",
        "radius_source": "placeholder 1.0 AU",
        "position_source": "spherical L,B,R with placeholder B/R",
        "velocity_source": "none",
        "known_placeholders": ["latitude", "radius", "velocity"],
    },
}

_POST_PHASE7 = {
    body: {
        "longitude_source": "VSOP87B L0 truncated (IMCCE)",
        "latitude_source": "VSOP87B B0/B1 truncated (IMCCE)",
        "radius_source": "VSOP87B R0/R1 truncated (IMCCE)",
        "position_source": "planet_pipeline: L,B,R → Cartesian AU (ECLIPTIC_J2000)",
        "velocity_source": "planet_pipeline: central FD Δt=60s, AU/day",
        "pipeline_entry": "CosmicEngine.compute_planet_state → compute_vsop87b_planet_state",
        "source_tag": "VSOP87B_FULL",
        "known_placeholders": [],
    }
    for body in _PRE_PHASE7
}


def write_planetary_audit() -> Path:
    payload = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "note": "pre_phase7 documents state before Phase 7; bodies reflects current engine",
        "pre_phase7": _PRE_PHASE7,
        "bodies": _POST_PHASE7,
    }
    data_paths.audits.mkdir(parents=True, exist_ok=True)
    _AUDIT_PATH.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return _AUDIT_PATH
