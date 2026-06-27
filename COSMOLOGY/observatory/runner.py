"""Run Observatory snapshots: external reference vs Core Engine (audit only)."""

from __future__ import annotations

from typing import Any

from COSMOLOGY.core.engine import CosmicEngine
from COSMOLOGY.diagnostics.lunar import lunar_pipeline_diagnostics, lunar_pipeline_to_dict
from COSMOLOGY.diagnostics.serialize import cosmic_state_to_dict
from COSMOLOGY.ephemeris.vsop87 import VSOP87Backend
from COSMOLOGY.observatory.crosscheck import compare_body, compare_phase_to_external
from COSMOLOGY.astronomy.barycenter import barycenter_diagnostics
from COSMOLOGY.observatory.external_reference import (
    external_snapshot_to_dict,
    load_external_snapshot,
    load_horizons_epoch_snapshot,
)
from COSMOLOGY.observatory.snapshots import OBSERVATORY_SNAPSHOTS, ObservatorySnapshot
from COSMOLOGY.time.atomic_time import mayan_seconds_since_epoch
from COSMOLOGY.utils.constants import TT_MINUS_TAI_SECONDS
from COSMOLOGY.utils.math import normalize_degrees
from COSMOLOGY.utils.vectors import Vector3


def _moon_phase_name(phase_angle_deg: float) -> str:
    p = normalize_degrees(phase_angle_deg)
    if p < 22.5 or p >= 337.5:
        return "New Moon"
    if p < 67.5:
        return "Waxing Crescent"
    if p < 112.5:
        return "First Quarter"
    if p < 157.5:
        return "Waxing Gibbous"
    if p < 202.5:
        return "Full Moon"
    if p < 247.5:
        return "Waning Gibbous"
    if p < 292.5:
        return "Last Quarter"
    return "Waning Crescent"


def _time_consistency_checks(state_dict: dict[str, Any]) -> dict[str, Any]:
    offsets = state_dict["time"]["offsets"]
    jd_audit = state_dict["jd_audit"]
    return {
        "tt_minus_tai_expected_s": TT_MINUS_TAI_SECONDS,
        "tt_minus_tai_actual_s": offsets["tt_minus_tai_seconds"],
        "tt_minus_tai_ok": abs(offsets["tt_minus_tai_seconds"] - TT_MINUS_TAI_SECONDS) < 1e-9,
        "tdb_minus_tt_ms": abs(offsets["tdb_minus_tt_seconds"]) * 1000.0,
        "tdb_minus_tt_ok": abs(offsets["tdb_minus_tt_seconds"]) <= 0.005,
        "jd_delta_seconds": jd_audit["delta_seconds"],
        "jd_consistency_ok": abs(jd_audit["delta_seconds"]) < 1e-5,
    }


def run_observatory_snapshot(
    snapshot_id: str,
    engine: CosmicEngine | None = None,
) -> dict[str, Any]:
    """
    Compare Core Engine at snapshot UTC against external ephemeris.

    Does NOT modify orbital parameters, epoch, or any Core Engine state.
    """
    if snapshot_id not in OBSERVATORY_SNAPSHOTS:
        raise KeyError(f"Unknown observatory snapshot: {snapshot_id}")

    snap: ObservatorySnapshot = OBSERVATORY_SNAPSHOTS[snapshot_id]
    external = load_external_snapshot(snapshot_id)
    eng = engine if engine is not None else CosmicEngine(VSOP87Backend())

    t = mayan_seconds_since_epoch(snap.utc)
    state = eng.compute_state(t)
    state_dict = cosmic_state_to_dict(state)
    internal_sun = state_dict["sun"]
    internal_moon = state_dict["moon"]
    internal_phase = state_dict["phase_audit"]["phase_angle_deg"]
    lunar_diag = lunar_pipeline_diagnostics(t, phase_angle_deg=internal_phase)

    source_label = external.sources[0]["name"] if external.sources else "external"
    phase_audit = (
        compare_phase_to_external(internal_phase, external)
        if external.moon is not None
        else None
    )

    crosscheck = [
        compare_body("sun", internal_sun, external.sun, source_label, t),
    ]
    if external.moon is not None:
        crosscheck.append(
            compare_body("moon", internal_moon, external.moon, source_label, t)
        )

    planet_names = (
        "mercury", "venus", "earth", "mars", "jupiter", "saturn",
        "uranus", "neptune", "pluto",
    )
    planets_table: list[dict[str, Any]] = []
    ayanamsha = state_dict["longitude_frames"]["ayanamsha_deg"]

    horizons_epoch = load_horizons_epoch_snapshot(snap.id)

    for name in planet_names:
        if name == "earth":
            body = state_dict["earth"]
        elif name in state_dict["planets"]:
            body = state_dict["planets"][name]
        else:
            continue
        tropical = body["ecliptic_longitude_deg"]
        ext_body = external.bodies.get(name) or (
            horizons_epoch.bodies.get(name) if horizons_epoch else None
        )
        row: dict[str, Any] = {
            "name": name,
            "tropical_longitude_deg": tropical,
            "sidereal_longitude_deg": normalize_degrees(tropical - ayanamsha),
            "ra_deg": body["ra_deg"],
            "dec_deg": body["dec_deg"],
            "distance_au": body["distance_au"],
            "frame": body.get("frame", "ECLIPTIC_J2000"),
            "external_reference": "available" if ext_body else "pending (Horizons export)",
        }
        if ext_body is not None:
            row["crosscheck"] = compare_body(
                name, body, ext_body, source_label, t
            )
        planets_table.append(row)

    bary_positions: dict[str, Vector3] = {}
    bary_velocities: dict[str, Vector3] = {}
    earth_sv = state_dict.get("earth", {}).get("state_vector")
    if earth_sv:
        bary_positions["earth"] = Vector3(earth_sv["x_au"], earth_sv["y_au"], earth_sv["z_au"])
        if "vx_au_per_day" in earth_sv:
            bary_velocities["earth"] = Vector3(
                earth_sv["vx_au_per_day"],
                earth_sv["vy_au_per_day"],
                earth_sv["vz_au_per_day"],
            )
    for n, pdata in state_dict.get("planets", {}).items():
        sv = pdata.get("state_vector")
        if sv:
            bary_positions[n] = Vector3(sv["x_au"], sv["y_au"], sv["z_au"])
            if "vx_au_per_day" in sv:
                bary_velocities[n] = Vector3(
                    sv["vx_au_per_day"],
                    sv["vy_au_per_day"],
                    sv["vz_au_per_day"],
                )
    bary_diag = barycenter_diagnostics(
        bary_positions,
        planet_velocities=bary_velocities or None,
    )

    return {
        "subsystem": "observatory",
        "snapshot": {
            "id": snap.id,
            "label": snap.label,
            "utc_iso": snap.utc.isoformat(),
            "description": snap.description,
            "mayan_epoch_unchanged": True,
            "core_engine_authoritative": True,
        },
        "external_reference": external_snapshot_to_dict(external),
        "t_atomic": t,
        "internal": state_dict,
        "time_consistency": _time_consistency_checks(state_dict),
        "sun": {
            "external": external_snapshot_to_dict(external)["sun"],
            "internal": internal_sun,
            "crosscheck": crosscheck[0],
        },
        "moon": {
            "external": external_snapshot_to_dict(external).get("moon"),
            "internal": {
                **internal_moon,
                "pipeline": lunar_pipeline_to_dict(lunar_diag),
            },
            "crosscheck": crosscheck[1] if len(crosscheck) > 1 else None,
        },
        "phase": (
            {
                "external": {
                    "sun_longitude_deg": external.sun.ecliptic_longitude_deg,
                    "moon_longitude_deg": external.moon.ecliptic_longitude_deg if external.moon else None,
                    "separation_deg": external.moon_sun_separation_deg,
                    "phase_name": external.phase_name,
                    "constraint_deg": external.phase_constraint_deg,
                },
                "internal": {
                    "sun_longitude_deg": internal_sun["ecliptic_longitude_deg"],
                    "moon_longitude_deg": internal_moon["ecliptic_longitude_deg"],
                    "separation_deg": internal_phase,
                    "phase_name": _moon_phase_name(internal_phase),
                },
                "audit": phase_audit,
            }
            if external.moon is not None
            else {
                "solstice_external_sun_lambda_deg": external.solstice_constraint_deg,
                "internal_sun_lambda_deg": internal_sun["ecliptic_longitude_deg"],
                "sun_error_deg": crosscheck[0]["error_longitude_deg"],
            }
        ),
        "planets": planets_table,
        "barycenter_diagnostics": bary_diag,
        "diagnosis_hints": _diagnosis_hints(phase_audit, crosscheck, snap.id),
    }


def _diagnosis_hints(
    phase_audit: dict[str, Any] | None,
    crosscheck: list[dict[str, Any]],
    snapshot_id: str,
) -> list[str]:
    hints: list[str] = [
        "Observatory Layer: external data never modifies Core Engine calculations.",
    ]

    if snapshot_id == "blue_moon_2026" and phase_audit:
        if phase_audit["internal_within_tolerance"]:
            hints.append("Internal Moon−Sun separation matches external Full Moon (180°).")
        else:
            hints.append(
                f"Internal phase error from 180°: {phase_audit['internal_error_from_180_deg']:.4f}° "
                f"(JPL reference: {phase_audit['external_reference_separation_deg']:.4f}°). "
                "Trace lunar pipeline — do NOT recalibrate Mayan Epoch."
            )

    if snapshot_id == "winter_solstice_2012":
        sun_err = crosscheck[0]["error_longitude_deg"]
        hints.append(
            f"December 2012 solstice: Sun should be at λ = 270° (external). "
            f"Internal Sun Δλ = {sun_err:+.4f}°."
        )

    sun_err = crosscheck[0].get("delta_lambda", crosscheck[0]["error_longitude_deg"])
    moon_err = (
        crosscheck[1].get("delta_lambda", crosscheck[1]["error_longitude_deg"])
        if len(crosscheck) > 1
        else None
    )
    conv = crosscheck[0].get("conversion_applied", False)
    if moon_err is not None:
        hints.append(
            f"Sun Δλ vs external (harmonized={conv}): {sun_err:+.4f}°. "
            f"Moon Δλ vs external: {moon_err:+.4f}°."
        )
        if abs(sun_err) < 1.0 and abs(moon_err) > 5.0:
            hints.append(
                "Sun closer to external reference than Moon — investigate lunar model."
            )

    return hints


# Backward-compatible alias
run_validation_snapshot = run_observatory_snapshot
