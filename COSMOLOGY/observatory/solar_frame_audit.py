"""Phase 12.5 — solar output frame characterization."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from COSMOLOGY.astronomy.frame_transform import frame_metadata_for_body
from COSMOLOGY.ephemeris.vsop87 import VSOP87Backend
from COSMOLOGY.observatory.crosscheck import compare_body
from COSMOLOGY.observatory.solar_audit_common import epoch_t_atomic, load_horizons_sun
from COSMOLOGY.observatory.solar_pipeline_stages import (
    compute_solar_pipeline,
    horizons_longitude_delta,
)
from COSMOLOGY.reference.drift_epochs import DRIFT_VALIDATION_EPOCHS
from COSMOLOGY.utils.frames import CoordinateFrame
from DATA.paths import paths


def build_solar_frame_audit() -> dict[str, Any]:
    backend = VSOP87Backend()
    meta = frame_metadata_for_body("sun")
    j2000 = compute_solar_pipeline(epoch_t_atomic("j2000"))
    hz = load_horizons_sun("j2000")

    frame_candidates = [
        {
            "category": "ECLIPTIC_J2000",
            "description": (
                "Geocentric ecliptic J2000 of date position with aberration applied "
                "to longitude; tagged on BodyPosition.frame"
            ),
            "oracle_production_tag": backend.sun_position(epoch_t_atomic("j2000")).frame.value,
            "matches_stage": "stage_2_aberration",
        },
        {
            "category": "MEAN_ECLIPTIC_OF_DATE",
            "description": "Longitude after IAU 2006 precession from J2000+aberration",
            "matches_stage": "stage_3_mean_ecliptic_of_date",
        },
        {
            "category": "TRUE_ECLIPTIC_OF_DATE",
            "description": "Mean ecliptic + nutation in longitude (IAU 2000B)",
            "matches_stage": "stage_4_true_apparent_ecliptic",
        },
        {
            "category": "APPARENT_ECLIPTIC_OF_DATE",
            "description": (
                "Horizons OBSERVER export: AIRLESS apparent ecliptic of date "
                "(ECLIPTIC_OF_DATE)"
            ),
            "horizons_reference": True,
        },
    ]

    measured_j2000: dict[str, Any] = {}
    if hz:
        for sid, stage in j2000.items():
            hd = horizons_longitude_delta(stage, hz.ecliptic_longitude_deg, epoch_t_atomic("j2000"))
            measured_j2000[sid] = {
                "frame": stage.frame.value,
                "delta_lambda_deg": hd["delta_lambda_deg"],
                "harmonization_applied": hd["harmonization_applied"],
            }

    production_compare = None
    if hz:
        sun = backend.sun_position(epoch_t_atomic("j2000"))
        production_compare = compare_body(
            "sun",
            {
                "ecliptic_longitude_deg": sun.ecliptic_longitude_deg,
                "ecliptic_latitude_deg": sun.ecliptic_latitude_deg,
                "distance_au": sun.distance_au,
                "frame": sun.frame.value,
            },
            hz,
            "NASA/JPL Horizons DE441",
            epoch_t_atomic("j2000"),
        )

    return {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "phase": "phase12.5",
        "purpose": "Determine what frame Cosmology_v1 Sun output represents vs Horizons",
        "oracle_production_output": {
            "internal_frame_tag": CoordinateFrame.ECLIPTIC_J2000.value,
            "aberration_applied_in": "VSOP87Backend._sun_geocentric_body (longitude only)",
            "nutation_applied_in": "Observatory harmonize_longitude_for_comparison at compare time",
            "precession_applied_in": "Observatory harmonize at compare time (IAU 2006)",
            "frame_metadata_documented": {
                "input_frame": meta.input_frame.value,
                "internal_frame": meta.internal_frame.value,
                "output_frame": meta.output_frame.value,
                "conversion_note": meta.conversion_note,
            },
        },
        "horizons_reference_frame": "ECLIPTIC_OF_DATE (apparent, AIRLESS)",
        "frame_candidates": frame_candidates,
        "measured_j2000_horizons_delta_by_stage": measured_j2000,
        "production_compare_j2000": production_compare,
        "scientific_determination": (
            "Cosmology_v1 stores Sun in ECLIPTIC_J2000 with Meeus aberration on longitude. "
            "Observatory comparison converts to apparent ecliptic of date via IAU 2006 "
            "precession + IAU 2000B nutation in longitude. Horizons reference is "
            "apparent ecliptic of date — not raw J2000."
        ),
    }


def write_solar_frame_audit(path=None) -> str:
    out = path or paths.audits / "solar_frame_audit.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(build_solar_frame_audit(), indent=2), encoding="utf-8")
    return str(out)
