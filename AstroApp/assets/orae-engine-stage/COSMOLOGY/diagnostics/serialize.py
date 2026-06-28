"""Enhanced JSON serialization with frame metadata (Diagnostics Layer)."""

from __future__ import annotations

from typing import Any

from COSMOLOGY.core.state import CosmicState
from COSMOLOGY.utils.frames import CoordinateFrame, EphemerisSource, ReferenceCenter
from COSMOLOGY.diagnostics.metadata import body_quantity_metadata
from COSMOLOGY.ephemeris.base import BodyPosition
from COSMOLOGY.orientation.precession import precession_angle
from COSMOLOGY.time.j2000 import tt_seconds_since_j2000
from COSMOLOGY.utils.math import normalize_degrees, rad_to_deg


def _body_dict(body: BodyPosition) -> dict[str, Any]:
    sv = body.state_vector_dict()
    return {
        "name": body.name,
        "ecliptic_longitude_deg": body.ecliptic_longitude_deg,
        "ecliptic_latitude_deg": body.ecliptic_latitude_deg,
        "distance_au": body.distance_au,
        "ra_deg": body.ra_deg,
        "dec_deg": body.dec_deg,
        "tropical_longitude_deg": body.ecliptic_longitude_deg,
        "state_vector": sv,
        "frame": body.frame.value,
        "center": body.center.value,
        "ephemeris_source": body.ephemeris_source.value,
        "metadata": [
            q.to_dict()
            for q in body_quantity_metadata(
                body.name,
                {
                    "ecliptic_longitude_deg": body.ecliptic_longitude_deg,
                    "ecliptic_latitude_deg": body.ecliptic_latitude_deg,
                    "distance_au": body.distance_au,
                    "ra_deg": body.ra_deg,
                    "dec_deg": body.dec_deg,
                },
                center=body.center,
                source=body.ephemeris_source,
                frame=body.frame,
            )
        ],
    }


def cosmic_state_to_dict(state: CosmicState) -> dict[str, Any]:
    ayanamsha_deg = normalize_degrees(rad_to_deg(state.orientation.precession_rad))
    sun_tropical = normalize_degrees(state.sun.ecliptic_longitude_deg)
    moon_tropical = normalize_degrees(state.moon.ecliptic_longitude_deg)
    phase_angle = normalize_degrees(moon_tropical - sun_tropical)
    elapsed_days = state.time.jd - state.time.jd_epoch
    elapsed_seconds_from_days = elapsed_days * 86400.0

    return {
        "subsystem": "engine",
        "t": state.t,
        "tt_seconds_since_j2000": tt_seconds_since_j2000(state.t),
        "julian_date": state.julian_date,
        "time": {
            "t_atomic": state.time.t_atomic,
            "t_utc": state.time.t_utc,
            "t_tai": state.time.t_tai,
            "t_tt": state.time.t_tt,
            "t_tdb": state.time.t_tdb,
            "jd": state.time.jd,
            "jd_utc": state.time.jd_utc,
            "jd_epoch": state.time.jd_epoch,
            "jd_tt": state.time.jd_tt,
            "jd_tdb": state.time.jd_tdb,
            "utc_iso": state.time.utc_iso,
            "tai_iso": state.time.tai_iso,
            "tt_iso": state.time.tt_iso,
            "tdb_iso": state.time.tdb_iso,
            "note": "UTC is synchronization/display only; ephemeris uses TT/TDB",
            "offsets": {
                "tai_minus_utc_seconds": state.time.tai_minus_utc_seconds,
                "tt_minus_tai_seconds": state.time.tt_minus_tai_seconds,
                "tdb_minus_tt_seconds": state.time.tdb_minus_tt_seconds,
            },
        },
        "sun": _body_dict(state.sun),
        "moon": _body_dict(state.moon),
        "earth": _body_dict(state.earth),
        "lunar_phase_deg": phase_angle,
        "phase_audit": {
            "sun_longitude_deg": sun_tropical,
            "moon_longitude_deg": moon_tropical,
            "phase_angle_deg": phase_angle,
            "frame": CoordinateFrame.ECLIPTIC_J2000.value,
            "source": EphemerisSource.VSOP87.value,
        },
        "lunar_nodes": {
            "ascending_deg": state.lunar_nodes[0],
            "descending_deg": state.lunar_nodes[1],
            "frame": CoordinateFrame.ECLIPTIC_J2000.value,
        },
        "longitude_frames": {
            "ayanamsha_deg": ayanamsha_deg,
            "reference": "tropical = ecliptic J2000; sidereal = tropical − precession since J2000",
            "sun": {
                "tropical_deg": sun_tropical,
                "sidereal_deg": normalize_degrees(sun_tropical - ayanamsha_deg),
            },
            "moon": {
                "tropical_deg": moon_tropical,
                "sidereal_deg": normalize_degrees(moon_tropical - ayanamsha_deg),
            },
        },
        "orientation": {
            "precession_rad": state.orientation.precession_rad,
            "precession_since_j2000_deg": ayanamsha_deg,
            "precession_since_mayan_epoch_rad": (
                state.orientation.precession_rad - precession_angle(0.0)
            ),
            "nutation_longitude_deg": state.orientation.nutation_longitude_deg,
            "nutation_obliquity_deg": state.orientation.nutation_obliquity_deg,
            "obliquity_mean_deg": state.orientation.obliquity_mean_deg,
            "obliquity_true_deg": state.orientation.obliquity_true_deg,
            "models": {
                "precession": EphemerisSource.IAU2006_PRECESSION.value,
                "nutation": EphemerisSource.IAU2000B_NUTATION.value,
            },
        },
        "jd_audit": {
            "epoch_jd": state.time.jd_epoch,
            "current_jd": state.time.jd,
            "elapsed_days": elapsed_days,
            "elapsed_seconds": state.t,
            "elapsed_seconds_from_days": elapsed_seconds_from_days,
            "delta_seconds": elapsed_seconds_from_days - state.t,
        },
        "planets": {name: _body_dict(body) for name, body in state.planets.items()},
    }
