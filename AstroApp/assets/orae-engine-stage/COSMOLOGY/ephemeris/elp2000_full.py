"""ELP2000-82B full lunar backend — published IMCCE coefficients (Phase 12)."""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache
from typing import Optional

from COSMOLOGY.astronomy.geometry import ecliptic_to_ra_dec
from COSMOLOGY.astronomy.meeus_ch47_tables import KM_PER_AU
from COSMOLOGY.ephemeris.base import BodyPosition, EphemerisBackend
from COSMOLOGY.ephemeris.elp2000_series import (
    ElpSection,
    accumulated_precession_arcsec,
    compute_delaunay_arguments,
    compute_elp_arguments,
    compute_planetary_arguments,
    compute_precession_argument,
    eval_serie_a,
    eval_serie_b,
    eval_serie_c,
    eval_serie_d,
    load_elp_sections,
)
from COSMOLOGY.ephemeris.planet_pipeline import PlanetState, compute_vsop87b_planet_state
from COSMOLOGY.ephemeris.planet_velocity import VELOCITY_DT_SECONDS, attach_velocity
from COSMOLOGY.orientation.obliquity import mean_obliquity_deg
from COSMOLOGY.time.j2000 import julian_century_tt
from COSMOLOGY.utils.frames import CoordinateFrame, EphemerisSource, ReferenceCenter
from COSMOLOGY.utils.math import normalize_degrees, rad_to_deg
from COSMOLOGY.utils.vectors import Vector3, cartesian_to_spherical, spherical_to_cartesian

SOURCE_TAG = "ELP2000_FULL"
COEFFICIENT_PROVENANCE = (
    "Chapront-Touzé & Chapront ELP 2000-82B (VI/79); "
    "coefficients from IMCCE ftp.imcce.fr/pub/ephem/moon/elp82b"
)


@dataclass(frozen=True)
class LunarMoonState:
    """Geocentric lunar state from ELP2000-82B."""

    ecliptic_longitude_deg: float
    ecliptic_latitude_deg: float
    distance_au: float
    distance_km: float
    position_au: Vector3
    velocity_au_per_day: Optional[Vector3]
    frame: CoordinateFrame
    source: str
    epoch_label: str

    def to_body_position(self) -> BodyPosition:
        eps = math.radians(mean_obliquity_deg(0.0))
        ra, dec = ecliptic_to_ra_dec(self.position_au, eps)
        return BodyPosition(
            name="moon",
            ecliptic_longitude_deg=self.ecliptic_longitude_deg,
            ecliptic_latitude_deg=self.ecliptic_latitude_deg,
            distance_au=self.distance_au,
            position_au=self.position_au,
            velocity_au_per_day=self.velocity_au_per_day,
            ra_deg=ra,
            dec_deg=dec,
            frame=self.frame,
            center=ReferenceCenter.GEOCENTRIC,
            ephemeris_source=EphemerisSource.ELP2000_FULL,
        )


@lru_cache(maxsize=1)
def _cached_sections() -> tuple[ElpSection, ...]:
    return tuple(load_elp_sections())


def _section_file_name(sec: ElpSection) -> str:
    from COSMOLOGY.ephemeris.elp2000_series import _SECTION_SPECS

    for fname, serie, coord, t_power, use_cos in _SECTION_SPECS:
        if sec.serie == serie and sec.coord == coord and sec.t_power == t_power:
            if serie != "A" or sec.use_cos == use_cos:
                return fname
    return "unknown"


def elp2000_spherical_arcsec(
    t: float,
    *,
    per_section: bool = False,
) -> tuple[float, float, float] | tuple[float, float, float, dict[str, dict[str, float]]]:
    """
    Geocentric Moon in ELP2000-82B reference frame.

    Returns (longitude_arcsec, latitude_arcsec, distance_km) before precession to date.
    """
    sections = _cached_sections()
    delaunay_full = compute_delaunay_arguments(t, n_terms=5)
    delaunay_lin = compute_delaunay_arguments(t, n_terms=2)
    zeta = compute_precession_argument(t)
    planetary = compute_planetary_arguments(t)

    lon = lat = dist = 0.0
    per_file: dict[str, dict[str, float]] = {}
    for sec in sections:
        t_factor = t ** sec.t_power
        if sec.serie == "A":
            val = eval_serie_a(
                delaunay_full,
                sec.terms_a,
                t,
                use_cos=sec.use_cos,
            )
        elif sec.serie == "B":
            val = eval_serie_b(
                zeta,
                delaunay_lin,
                sec.terms_b,
                t,
                distance_term=sec.coord == "dist",
            )
        elif sec.serie == "C":
            val = eval_serie_c(
                planetary,
                delaunay_lin,
                sec.terms_c,
                distance_term=sec.coord == "dist",
            )
        else:
            val = eval_serie_d(
                planetary,
                delaunay_lin,
                sec.terms_d,
                distance_term=sec.coord == "dist",
            )
        val *= t_factor
        if sec.coord == "lon":
            lon += val
        elif sec.coord == "lat":
            lat += val
        else:
            dist += val
        if per_section:
            fname = _section_file_name(sec)
            bucket = per_file.setdefault(fname, {"lon": 0.0, "lat": 0.0, "dist": 0.0})
            bucket[sec.coord] += val

    elp = compute_elp_arguments(t, n_terms=5)
    lon += elp["W1"]
    if per_section:
        per_file.setdefault("W1_mean", {"lon": elp["W1"], "lat": 0.0, "dist": 0.0})
        return lon, lat, dist, per_file
    return lon, lat, dist


def elp2000_geocentric_moon(t: float) -> tuple[float, float, float]:
    """
    Geocentric ecliptic Moon (mean equinox of date), degrees and AU.

    t = atomic seconds since J2000; internally converted to Julian century TT.
    """
    T = julian_century_tt(t)
    lon_arcsec, lat_arcsec, dist_km = elp2000_spherical_arcsec(T)
    lon_arcsec += accumulated_precession_arcsec(T)
    lon_deg = normalize_degrees(lon_arcsec / 3600.0)
    # ELP latitude sign → ecliptic north-positive (Chapront spherical convention)
    lat_deg = -lat_arcsec / 3600.0
    dist_au = dist_km / KM_PER_AU
    return lon_deg, lat_deg, dist_au


def _moon_position_at(t: float) -> BodyPosition:
    lon_deg, lat_deg, dist_au = elp2000_geocentric_moon(t)
    pos = spherical_to_cartesian(
        math.radians(lon_deg),
        math.radians(lat_deg),
        dist_au,
    )
    eps = math.radians(mean_obliquity_deg(t))
    ra, dec = ecliptic_to_ra_dec(pos, eps)
    return BodyPosition(
        name="moon",
        ecliptic_longitude_deg=lon_deg,
        ecliptic_latitude_deg=lat_deg,
        distance_au=dist_au,
        position_au=pos,
        ra_deg=ra,
        dec_deg=dec,
        frame=CoordinateFrame.MEAN_ECLIPTIC_OF_DATE,
        center=ReferenceCenter.GEOCENTRIC,
        ephemeris_source=EphemerisSource.ELP2000_FULL,
    )


def compute_moon_state(t: float, *, attach_vel: bool = True) -> LunarMoonState:
    """Full ELP2000 lunar state with optional finite-difference velocity."""
    body = _moon_position_at(t)
    vel: Optional[Vector3] = None
    if attach_vel:
        dt = VELOCITY_DT_SECONDS
        p_plus = _moon_position_at(t + dt)
        p_minus = _moon_position_at(t - dt)
        scale = 86400.0 / (2.0 * dt)
        vel = Vector3(
            (p_plus.position_au.x - p_minus.position_au.x) * scale,
            (p_plus.position_au.y - p_minus.position_au.y) * scale,
            (p_plus.position_au.z - p_minus.position_au.z) * scale,
        )
    lon, lat, dist = cartesian_to_spherical(body.position_au)
    return LunarMoonState(
        ecliptic_longitude_deg=normalize_degrees(rad_to_deg(lon)),
        ecliptic_latitude_deg=rad_to_deg(lat),
        distance_au=body.distance_au,
        distance_km=body.distance_au * KM_PER_AU,
        position_au=body.position_au,
        velocity_au_per_day=vel,
        frame=CoordinateFrame.MEAN_ECLIPTIC_OF_DATE,
        source=SOURCE_TAG,
        epoch_label=f"t={t}",
    )


class ELP2000Backend(EphemerisBackend):
    """
    Parallel lunar backend — planets remain on VSOP87B; Moon via full ELP2000-82B.

    Production CosmicEngine continues to use VSOP87Backend (Meeus lunar path).
    """

    def compute_planet_state(self, body: str, t: float) -> PlanetState:
        return compute_vsop87b_planet_state(body, t)

    def earth_heliocentric(self, t: float) -> BodyPosition:
        return self.compute_planet_state("earth", t).to_body_position()

    def planet_position(self, planet: str, t: float) -> BodyPosition:
        return self.compute_planet_state(planet, t).to_body_position()

    def _sun_geocentric_body(self, t: float) -> BodyPosition:
        earth = compute_vsop87b_planet_state("earth", t)
        pos = earth.position_au.scale(-1.0)
        lon, lat, dist = cartesian_to_spherical(pos)
        lon_deg = normalize_degrees(rad_to_deg(lon))
        lat_deg = rad_to_deg(lat)
        eps = math.radians(mean_obliquity_deg(t))
        ra, dec = ecliptic_to_ra_dec(pos, eps)
        return BodyPosition(
            name="sun",
            ecliptic_longitude_deg=lon_deg,
            ecliptic_latitude_deg=lat_deg,
            distance_au=dist,
            position_au=pos,
            ra_deg=ra,
            dec_deg=dec,
            frame=CoordinateFrame.ECLIPTIC_J2000,
            center=ReferenceCenter.GEOCENTRIC,
            ephemeris_source=EphemerisSource.VSOP87,
        )

    def sun_position(self, t: float) -> BodyPosition:
        return attach_velocity(
            self._sun_geocentric_body(t),
            self,
            t,
            lambda tt: self._sun_geocentric_body(tt),
        )

    def moon_position(self, t: float) -> BodyPosition:
        return compute_moon_state(t).to_body_position()

    def compute_moon_state(self, t: float) -> LunarMoonState:
        return compute_moon_state(t)
