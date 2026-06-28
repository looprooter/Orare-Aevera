"""Human-readable diagnostic explanations for Core Engine output."""

from __future__ import annotations

from typing import Any

from COSMOLOGY.core.state import CosmicState
from COSMOLOGY.diagnostics.serialize import cosmic_state_to_dict
from COSMOLOGY.time.leap_seconds import leap_second_table_to_dict


def explain_cosmic_state(state: CosmicState) -> dict[str, Any]:
    """Full diagnostics report: values, units, frames, timing systems."""
    data = cosmic_state_to_dict(state)
    return {
        "summary": {
            "subsystem": "diagnostics",
            "engine": "cosmology_v1",
            "mathematical_origin": "J2000.0 TT",
            "calendrical_anchor": "Mayan Epoch (t=0)",
            "utc_role": "synchronization and display only",
        },
        "timing_systems": {
            "primary_ephemeris_scale": "TT",
            "high_precision_scale": "TDB",
            "leap_second_table": leap_second_table_to_dict(),
            "offsets_at_instant": data["time"]["offsets"],
            "tt_seconds_since_j2000": data["tt_seconds_since_j2000"],
        },
        "coordinate_frames": {
            "body_positions": "ECLIPTIC_J2000 (mean equinox of J2000)",
            "equatorial_derived": "TRUE_EQUATOR_OF_DATE (via obliquity + nutation)",
            "tropical_longitude": "ecliptic longitude in J2000 frame",
            "sidereal_longitude": "tropical − precession since J2000",
        },
        "state": data,
    }
