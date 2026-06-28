"""Cross-check Core Engine vs external ephemeris (Observatory only)."""

from __future__ import annotations

from typing import Any

from COSMOLOGY.astronomy.frame_transform import (
    compare_frames_report,
    harmonize_longitude_for_comparison,
)
from COSMOLOGY.observatory.external_reference import ExternalBodyReference, ExternalSnapshotReference
from COSMOLOGY.utils.frames import CoordinateFrame
from COSMOLOGY.utils.math import normalize_degrees


def _signed_lon_error(computed: float, reference: float) -> float:
    err = computed - reference
    if err > 180:
        err -= 360
    elif err < -180:
        err += 360
    return err


def compare_body(
    name: str,
    computed: dict[str, float],
    reference: ExternalBodyReference,
    source_label: str,
    t_atomic: float | None = None,
) -> dict[str, Any]:
    engine_frame = CoordinateFrame(
        computed.get("frame", CoordinateFrame.ECLIPTIC_J2000.value)
    )
    ext_frame = (
        CoordinateFrame(reference.frame)
        if reference.frame in CoordinateFrame._value2member_map_
        else CoordinateFrame.ECLIPTIC_OF_DATE
    )

    lon_harmonized = computed["ecliptic_longitude_deg"]
    conversion_applied = False
    frame_report = None

    if t_atomic is not None:
        frame_report = compare_frames_report(
            computed["ecliptic_longitude_deg"],
            reference.ecliptic_longitude_deg,
            engine_frame,
            ext_frame,
            t_atomic,
            lat_deg=computed.get("ecliptic_latitude_deg", 0.0),
            dist_au=computed["distance_au"],
        )
        lon_harmonized = float(
            frame_report["engine_longitude_harmonized_deg"]
        )
        conversion_applied = bool(frame_report["conversion_applied"])
        err_lon = float(frame_report["error_longitude_deg"])
    else:
        err_lon = _signed_lon_error(
            computed["ecliptic_longitude_deg"], reference.ecliptic_longitude_deg
        )

    return {
        "body": name,
        "source": source_label,
        "reference_frame": reference.frame,
        "engine_frame": engine_frame.value,
        "external_frame": ext_frame.value,
        "conversion_applied": conversion_applied,
        "reference_longitude_deg": reference.ecliptic_longitude_deg,
        "reference_latitude_deg": reference.ecliptic_latitude_deg,
        "reference_distance_au": reference.distance_au,
        "reference_ra_deg": reference.ra_deg,
        "reference_dec_deg": reference.dec_deg,
        "computed_longitude_deg": computed["ecliptic_longitude_deg"],
        "computed_longitude_harmonized_deg": lon_harmonized,
        "computed_latitude_deg": computed.get("ecliptic_latitude_deg", 0.0),
        "computed_distance_au": computed["distance_au"],
        "computed_ra_deg": computed.get("ra_deg", 0.0),
        "computed_dec_deg": computed.get("dec_deg", 0.0),
        "delta_lambda": err_lon,
        "delta_beta": computed.get("ecliptic_latitude_deg", 0.0)
        - reference.ecliptic_latitude_deg,
        "delta_distance": computed["distance_au"] - reference.distance_au,
        "delta_ra": computed.get("ra_deg", 0.0) - reference.ra_deg,
        "delta_dec": computed.get("dec_deg", 0.0) - reference.dec_deg,
        "error_longitude_deg": err_lon,
        "frame_comparison": frame_report,
        "error_latitude_deg": computed.get("ecliptic_latitude_deg", 0.0)
        - reference.ecliptic_latitude_deg,
        "error_distance_au": computed["distance_au"] - reference.distance_au,
        "error_ra_deg": computed.get("ra_deg", 0.0) - reference.ra_deg,
        "error_dec_deg": computed.get("dec_deg", 0.0) - reference.dec_deg,
    }


def compare_phase_to_external(
    internal_separation_deg: float,
    external: ExternalSnapshotReference,
) -> dict[str, Any]:
    external_target = external.phase_constraint_deg
    internal_err = normalize_degrees(internal_separation_deg - external_target)
    internal_err = min(internal_err, 360.0 - internal_err)

    external_err = normalize_degrees(
        external.moon_sun_separation_deg - external_target
    )
    external_err = min(external_err, 360.0 - external_err)

    return {
        "external_reference_separation_deg": external.moon_sun_separation_deg,
        "external_constraint_deg": external_target,
        "external_error_from_180_deg": external_err,
        "internal_computed_separation_deg": internal_separation_deg,
        "internal_error_from_180_deg": internal_err,
        "internal_within_tolerance": internal_err <= external.phase_tolerance_deg,
        "external_within_tolerance": external_err <= external.phase_tolerance_deg,
        "phase_name_external": external.phase_name,
    }
