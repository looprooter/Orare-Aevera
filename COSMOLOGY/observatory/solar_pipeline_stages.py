"""Phase 12.5 — solar apparent pipeline stages (audit-only, no production changes)."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

from COSMOLOGY.astronomy.frame_transform import (
    harmonize_longitude_for_comparison,
    precession_lon_j2000_to_mean_ecliptic_of_date,
)
from COSMOLOGY.astronomy.geometry import (
    aberration_longitude_deg,
    apply_light_time_correction,
)
from COSMOLOGY.ephemeris.planet_pipeline import compute_vsop87b_planet_state
from COSMOLOGY.orientation.nutation import nutation_longitude
from COSMOLOGY.utils.frames import CoordinateFrame
from COSMOLOGY.utils.math import normalize_degrees, rad_to_deg
from COSMOLOGY.utils.vectors import Vector3, cartesian_to_spherical, spherical_to_cartesian

STAGE_IDS: tuple[str, ...] = (
    "stage_0_geometric_j2000",
    "stage_1_light_time",
    "stage_2_aberration",
    "stage_3_mean_ecliptic_of_date",
    "stage_4_true_apparent_ecliptic",
    "stage_5_production_harmonized",
)

STAGE_LABELS: dict[str, str] = {
    "stage_0_geometric_j2000": "Geometric geocentric Sun (−Earth VSOP87, J2000 ecliptic)",
    "stage_1_light_time": "Geometric Sun + light-time distance correction",
    "stage_2_aberration": "J2000 ecliptic + Meeus annual aberration (longitude)",
    "stage_3_mean_ecliptic_of_date": "Mean ecliptic of date (IAU 2006 longitude precession)",
    "stage_4_true_apparent_ecliptic": "True apparent ecliptic of date (+ nutation in longitude)",
    "stage_5_production_harmonized": "Production compare path (J2000+aberration + Observatory harmonization)",
}


@dataclass(frozen=True)
class SolarStageCoordinates:
    longitude_deg: float
    latitude_deg: float
    distance_au: float
    frame: CoordinateFrame

    def as_dict(self) -> dict[str, float | str]:
        return {
            "longitude_deg": self.longitude_deg,
            "latitude_deg": self.latitude_deg,
            "distance_au": self.distance_au,
            "frame": self.frame.value,
        }


def signed_delta_deg(computed: float, reference: float) -> float:
    err = computed - reference
    if err > 180.0:
        err -= 360.0
    elif err < -180.0:
        err += 360.0
    return err


def horizons_longitude_delta(
    stage: SolarStageCoordinates,
    hz_lon: float,
    t: float,
) -> dict[str, float]:
    """Compare stage longitude to Horizons apparent ecliptic λ using Observatory rules."""
    if stage.frame == CoordinateFrame.ECLIPTIC_J2000:
        lon_h, converted, _ = harmonize_longitude_for_comparison(
            stage.longitude_deg,
            stage.latitude_deg,
            stage.distance_au,
            CoordinateFrame.ECLIPTIC_J2000,
            CoordinateFrame.ECLIPTIC_OF_DATE,
            t,
        )
    else:
        lon_h = stage.longitude_deg
        converted = False
    err = signed_delta_deg(lon_h, hz_lon)
    return {
        "delta_lambda_deg": err,
        "delta_lambda_arcsec": err * 3600.0,
        "harmonization_applied": converted,
        "longitude_compared_deg": lon_h,
    }


def _coords_from_geocentric_vector(
    pos: Vector3, *, frame: CoordinateFrame
) -> SolarStageCoordinates:
    lon, lat, dist = cartesian_to_spherical(pos)
    return SolarStageCoordinates(
        longitude_deg=normalize_degrees(rad_to_deg(lon)),
        latitude_deg=rad_to_deg(lat),
        distance_au=dist,
        frame=frame,
    )


def compute_solar_pipeline(t: float) -> dict[str, SolarStageCoordinates]:
    """Cumulative production Sun pipeline from VSOP87 Earth (audit replica)."""
    earth = compute_vsop87b_planet_state("earth", t)
    geo = earth.position_au.scale(-1.0)
    stage0 = _coords_from_geocentric_vector(geo, frame=CoordinateFrame.ECLIPTIC_J2000)

    dist_lt = apply_light_time_correction(stage0.distance_au, t)
    stage1 = SolarStageCoordinates(
        stage0.longitude_deg,
        stage0.latitude_deg,
        dist_lt,
        CoordinateFrame.ECLIPTIC_J2000,
    )

    ab = aberration_longitude_deg(t, earth.position_au)
    lon_ab = normalize_degrees(stage0.longitude_deg + ab)
    stage2 = SolarStageCoordinates(
        lon_ab,
        stage0.latitude_deg,
        dist_lt,
        CoordinateFrame.ECLIPTIC_J2000,
    )

    mean_lon = precession_lon_j2000_to_mean_ecliptic_of_date(lon_ab, t)
    stage3 = SolarStageCoordinates(
        mean_lon,
        stage0.latitude_deg,
        dist_lt,
        CoordinateFrame.MEAN_ECLIPTIC_OF_DATE,
    )

    app_lon = normalize_degrees(mean_lon + nutation_longitude(t))
    stage4 = SolarStageCoordinates(
        app_lon,
        stage0.latitude_deg,
        dist_lt,
        CoordinateFrame.ECLIPTIC_OF_DATE,
    )

    # Production path: J2000+aberration compared via harmonize (precession+nutation)
    stage5 = stage2
    return {
        STAGE_IDS[0]: stage0,
        STAGE_IDS[1]: stage1,
        STAGE_IDS[2]: stage2,
        STAGE_IDS[3]: stage3,
        STAGE_IDS[4]: stage4,
        STAGE_IDS[5]: stage5,
    }


def compute_solar_from_earth_vector(
    earth_pos_au: Vector3,
    t: float,
    *,
    apply_aberration: bool = True,
) -> SolarStageCoordinates:
    """Audit helper: geocentric Sun from arbitrary Earth heliocentric vector."""
    geo = earth_pos_au.scale(-1.0)
    stage = _coords_from_geocentric_vector(geo, frame=CoordinateFrame.ECLIPTIC_J2000)
    dist_lt = apply_light_time_correction(stage.distance_au, t)
    lon = stage.longitude_deg
    if apply_aberration:
        lon = normalize_degrees(lon + aberration_longitude_deg(t, earth_pos_au))
    return SolarStageCoordinates(
        lon,
        stage.latitude_deg,
        dist_lt,
        CoordinateFrame.ECLIPTIC_J2000,
    )


def correction_magnitude(
    prev: SolarStageCoordinates, curr: SolarStageCoordinates
) -> dict[str, float]:
    return {
        "delta_lambda_deg": signed_delta_deg(curr.longitude_deg, prev.longitude_deg),
        "delta_beta_deg": curr.latitude_deg - prev.latitude_deg,
        "delta_distance_au": curr.distance_au - prev.distance_au,
        "delta_lambda_arcsec": signed_delta_deg(curr.longitude_deg, prev.longitude_deg)
        * 3600.0,
    }


def pearson_correlation(xs: list[float], ys: list[float]) -> float | None:
    if len(xs) != len(ys) or len(xs) < 2:
        return None
    mx = sum(xs) / len(xs)
    my = sum(ys) / len(ys)
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    den_x = math.sqrt(sum((x - mx) ** 2 for x in xs))
    den_y = math.sqrt(sum((y - my) ** 2 for y in ys))
    if den_x < 1e-20 or den_y < 1e-20:
        return None
    return num / (den_x * den_y)


def rms(values: list[float]) -> float | None:
    if not values:
        return None
    return math.sqrt(sum(v * v for v in values) / len(values))


def stats(values: list[float]) -> dict[str, Any] | None:
    if not values:
        return None
    n = len(values)
    return {
        "mean": sum(values) / n,
        "rms": rms(values),
        "max": max(values, key=abs),
        "max_abs": max(abs(v) for v in values),
        "n": n,
    }
