"""
Coordinate frame conversions and metadata.

Core Engine outputs Meeus lunar in mean ecliptic of date; VSOP87 bodies in
ecliptic J2000 with aberration. Observatory JPL Horizons uses apparent
ecliptic of date. All conversions are explicit — no hidden frame assumptions.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable

from COSMOLOGY.orientation.iau2000b import iau2000b_nutation
from COSMOLOGY.orientation.nutation import nutation_longitude
from COSMOLOGY.orientation.obliquity import mean_obliquity_deg, true_obliquity_deg
from COSMOLOGY.orientation.precession import iau2006_precession_angles
from COSMOLOGY.time.j2000 import julian_century_tt
from COSMOLOGY.utils.frames import CoordinateFrame
from COSMOLOGY.utils.math import DEG_TO_RAD, normalize_degrees, rad_to_deg
from COSMOLOGY.utils.vectors import Vector3, cartesian_to_spherical, ecliptic_to_equatorial

# IAU 2006 obliquity at J2000.0 (degrees)
J2000_MEAN_OBLIQUITY_DEG = 23.4392794444


@dataclass(frozen=True)
class FrameMetadata:
    input_frame: CoordinateFrame
    internal_frame: CoordinateFrame
    output_frame: CoordinateFrame
    conversion_applied: bool
    conversion_note: str


def frame_metadata_for_body(body_name: str) -> FrameMetadata:
    if body_name == "moon":
        return FrameMetadata(
            input_frame=CoordinateFrame.J2000,
            internal_frame=CoordinateFrame.MEAN_ECLIPTIC_OF_DATE,
            output_frame=CoordinateFrame.MEAN_ECLIPTIC_OF_DATE,
            conversion_applied=False,
            conversion_note="Meeus Ch. 47 geocentric mean ecliptic of date",
        )
    return FrameMetadata(
        input_frame=CoordinateFrame.J2000,
        internal_frame=CoordinateFrame.ECLIPTIC_J2000,
        output_frame=CoordinateFrame.ECLIPTIC_J2000,
        conversion_note="VSOP87 geocentric ecliptic J2000 + aberration + light-time",
        conversion_applied=False,
    )


def _mat3_mul(a: tuple[tuple[float, float, float], ...], v: Vector3) -> Vector3:
    return Vector3(
        a[0][0] * v.x + a[0][1] * v.y + a[0][2] * v.z,
        a[1][0] * v.x + a[1][1] * v.y + a[1][2] * v.z,
        a[2][0] * v.x + a[2][1] * v.y + a[2][2] * v.z,
    )


def _rotate_x(angle_rad: float) -> tuple[tuple[float, float, float], ...]:
    c, s = math.cos(angle_rad), math.sin(angle_rad)
    return ((1.0, 0.0, 0.0), (0.0, c, -s), (0.0, s, c))


def _rotate_y(angle_rad: float) -> tuple[tuple[float, float, float], ...]:
    c, s = math.cos(angle_rad), math.sin(angle_rad)
    return ((c, 0.0, s), (0.0, 1.0, 0.0), (-s, 0.0, c))


def _rotate_z(angle_rad: float) -> tuple[tuple[float, float, float], ...]:
    c, s = math.cos(angle_rad), math.sin(angle_rad)
    return ((c, -s, 0.0), (s, c, 0.0), (0.0, 0.0, 1.0))


def _mat3_mul_m(
    a: tuple[tuple[float, float, float], ...],
    b: tuple[tuple[float, float, float], ...],
) -> tuple[tuple[float, float, float], ...]:
    out: list[tuple[float, float, float]] = []
    for i in range(3):
        row = (
            a[i][0] * b[0][0] + a[i][1] * b[1][0] + a[i][2] * b[2][0],
            a[i][0] * b[0][1] + a[i][1] * b[1][1] + a[i][2] * b[2][1],
            a[i][0] * b[0][2] + a[i][1] * b[1][2] + a[i][2] * b[2][2],
        )
        out.append(row)
    return (out[0], out[1], out[2])


def equatorial_to_ecliptic(v: Vector3, obliquity_rad: float) -> Vector3:
    """Inverse of ecliptic_to_equatorial (rotation about x)."""
    c, s = math.cos(obliquity_rad), math.sin(obliquity_rad)
    return Vector3(v.x, v.y * c + v.z * s, -v.y * s + v.z * c)


def precession_matrix_mean_equator(t: float) -> tuple[tuple[float, float, float], ...]:
    """IAU 2006 P03: J2000 mean equator → mean equator of date."""
    angles = iau2006_precession_angles(t)
    zeta = angles.zeta_arcsec / 3600.0 * DEG_TO_RAD
    z = angles.z_arcsec / 3600.0 * DEG_TO_RAD
    theta = angles.theta_arcsec / 3600.0 * DEG_TO_RAD
    return _mat3_mul_m(
        _rotate_z(-z),
        _mat3_mul_m(_rotate_y(theta), _rotate_z(-zeta)),
    )


def nutation_matrix_true_equator(t: float) -> tuple[tuple[float, float, float], ...]:
    """Mean equator of date → true equator of date (IAU 2000B)."""
    eps_mean = mean_obliquity_deg(t) * DEG_TO_RAD
    dpsi, deps = iau2000b_nutation(t)
    dpsi_rad = dpsi * DEG_TO_RAD
    deps_rad = deps * DEG_TO_RAD
    return _mat3_mul_m(
        _rotate_x(-(eps_mean + deps_rad)),
        _mat3_mul_m(_rotate_z(-dpsi_rad), _rotate_x(eps_mean)),
    )


def ecliptic_j2000_vector_to_true_ecliptic_of_date(
    position_au: Vector3, t: float
) -> Vector3:
    """Rotate a J2000 ecliptic position to true ecliptic of date (IAU 2006 + 2000B)."""
    eps0 = J2000_MEAN_OBLIQUITY_DEG * DEG_TO_RAD
    v_eq = ecliptic_to_equatorial(position_au, eps0)
    p = precession_matrix_mean_equator(t)
    n = nutation_matrix_true_equator(t)
    v_true_eq = _mat3_mul(n, _mat3_mul(p, v_eq))
    eps_true = true_obliquity_deg(t) * DEG_TO_RAD
    return equatorial_to_ecliptic(v_true_eq, eps_true)


def ecliptic_j2000_to_mean_ecliptic_of_date_lon(
    lon_j2000_deg: float, lat_j2000_deg: float, dist_au: float, t: float
) -> float:
    """Full vector pipeline; return ecliptic longitude only."""
    from COSMOLOGY.utils.vectors import spherical_to_cartesian

    v = spherical_to_cartesian(
        lon_j2000_deg * DEG_TO_RAD, lat_j2000_deg * DEG_TO_RAD, dist_au
    )
    v_out = ecliptic_j2000_vector_to_true_ecliptic_of_date(v, t)
    lon, _, _ = cartesian_to_spherical(v_out)
    return normalize_degrees(rad_to_deg(lon))


def precession_lon_j2000_to_mean_ecliptic_of_date(lon_j2000_deg: float, t: float) -> float:
    """IAU 2006 ecliptic longitude precession (zeta + z cos theta)."""
    angles = iau2006_precession_angles(t)
    zeta = angles.zeta_arcsec / 3600.0
    z = angles.z_arcsec / 3600.0
    theta = math.radians(angles.theta_arcsec / 3600.0)
    delta = zeta + z * math.cos(theta)
    return normalize_degrees(lon_j2000_deg + delta)


def lon_mean_ecliptic_of_date_to_j2000(lon_deg: float, t: float) -> float:
    """Inverse approximate: mean ecliptic of date → J2000 ecliptic longitude."""
    angles = iau2006_precession_angles(t)
    zeta = angles.zeta_arcsec / 3600.0
    z = angles.z_arcsec / 3600.0
    theta = math.radians(angles.theta_arcsec / 3600.0)
    delta = zeta + z * math.cos(theta)
    return normalize_degrees(lon_deg - delta)


def harmonize_longitude_for_comparison(
    lon_deg: float,
    lat_deg: float,
    dist_au: float,
    engine_frame: CoordinateFrame,
    external_frame: CoordinateFrame,
    t: float,
) -> tuple[float, bool, str]:
    """
    Return longitude in external_frame for fair Observatory comparison.
    Does not modify Core Engine state.
    """
    if engine_frame == external_frame:
        return lon_deg, False, "Frames match — no conversion"

    if engine_frame == CoordinateFrame.ECLIPTIC_J2000 and external_frame in (
        CoordinateFrame.ECLIPTIC_OF_DATE,
        CoordinateFrame.TRUE_ECLIPTIC_OF_DATE,
        CoordinateFrame.MEAN_ECLIPTIC_OF_DATE,
    ):
        mean_lon = precession_lon_j2000_to_mean_ecliptic_of_date(lon_deg, t)
        if external_frame in (
            CoordinateFrame.ECLIPTIC_OF_DATE,
            CoordinateFrame.TRUE_ECLIPTIC_OF_DATE,
        ):
            converted = normalize_degrees(mean_lon + nutation_longitude(t))
            note = (
                "J2000 → mean ecliptic of date (IAU 2006) + nutation in longitude "
                "(apparent vs JPL Horizons)"
            )
        else:
            converted = mean_lon
            note = "J2000 → mean ecliptic of date (IAU 2006 longitude precession)"
        return converted, True, note

    if engine_frame == CoordinateFrame.MEAN_ECLIPTIC_OF_DATE and external_frame in (
        CoordinateFrame.ECLIPTIC_OF_DATE,
        CoordinateFrame.TRUE_ECLIPTIC_OF_DATE,
    ):
        return (
            lon_deg,
            False,
            "Engine mean ecliptic of date vs JPL apparent; nutation/aberration residual expected",
        )

    return lon_deg, False, f"No conversion rule for {engine_frame.value} → {external_frame.value}"


def compare_frames_report(
    engine_lon_deg: float,
    external_lon_deg: float,
    engine_frame: CoordinateFrame,
    external_frame: CoordinateFrame,
    t: float,
    *,
    lat_deg: float = 0.0,
    dist_au: float = 1.0,
) -> dict[str, object]:
    """Observatory helper: document frames and harmonized comparison."""
    converted_engine, conversion, note = harmonize_longitude_for_comparison(
        engine_lon_deg,
        lat_deg,
        dist_au,
        engine_frame,
        external_frame,
        t,
    )
    err = converted_engine - external_lon_deg
    if err > 180:
        err -= 360
    elif err < -180:
        err += 360
    return {
        "engine_frame": engine_frame.value,
        "external_frame": external_frame.value,
        "conversion_applied": conversion,
        "engine_longitude_deg": engine_lon_deg,
        "engine_longitude_harmonized_deg": converted_engine,
        "external_longitude_deg": external_lon_deg,
        "conversion_note": note,
        "error_longitude_deg": err,
    }


def frame_audit_report() -> dict[str, object]:
    """Static frame map for Phase 5 documentation."""
    return {
        "core_engine": {
            "vsop87_sun_planets": "ECLIPTIC_J2000 (geocentric Sun = -Earth heliocentric)",
            "vsop87_aberration": "Applied in J2000 ecliptic",
            "meeus_moon": "MEAN_ECLIPTIC_OF_DATE (Meeus Ch. 47)",
            "precession_model": "IAU 2006 P03",
            "nutation_model": "IAU 2000B (truncated 77-term)",
        },
        "observatory": {
            "horizons_observer": "ECLIPTIC_OF_DATE apparent (AIRLESS)",
            "horizons_vectors": "J2000 ecliptic, AU and AU/day",
        },
        "supported_conversions": [
            "ICRF (treated equivalent to J2000 for this engine)",
            "J2000 ↔ mean/true ecliptic of date via IAU 2006 + IAU 2000B",
            "ECLIPTIC_J2000 → TRUE_ECLIPTIC_OF_DATE (Observatory harmonization)",
        ],
        "pipeline_module": "COSMOLOGY.astronomy.frame_transform",
    }
