"""IMCCE ELP 2000-82B reference evaluator (Chapront algorithm, no Cosmology_v1 post-processing).

Derived from published VI/79 coefficient files and the algorithm structure of
IMCCE elp82b_2 / variar elp2000-82b (Fortran reference family).

This module is for parity auditing only — not production.
"""

from __future__ import annotations

import math
from functools import lru_cache
from typing import Literal

from COSMOLOGY.ephemeris.elp2000_series import (
    ElpSection,
    accumulated_precession_arcsec,
    compute_delaunay_arguments,
    compute_elp_arguments,
    compute_planetary_arguments,
    compute_precession_argument,
    load_elp_sections,
)

ARCSEC_PER_RAD = 648000.0 / math.pi


def _arg_rad(arcsec: float) -> float:
    return arcsec * math.pi / ARCSEC_PER_RAD


def _poly_c0_only(coeffs: tuple[float, ...]) -> float:
    """Vari ar / simplified tables: main-problem uses leading coefficient only."""
    return coeffs[0] if coeffs else 0.0


def _poly_full(coeffs: tuple[float, ...], t: float) -> float:
    acc = 0.0
    tn = 1.0
    for c in coeffs:
        acc += c * tn
        tn *= t
    return acc


@lru_cache(maxsize=1)
def _sections() -> tuple[ElpSection, ...]:
    return tuple(load_elp_sections())


def _eval_section(
    sec: ElpSection,
    t: float,
    *,
    delaunay_full: dict[str, float],
    delaunay_lin: dict[str, float],
    zeta: float,
    planetary: list[float],
    poisson_mode: Literal["full", "c0_only"],
) -> float:
    from COSMOLOGY.ephemeris import elp2000_series as s

    t_factor = t ** sec.t_power
    if sec.serie == "A":
        acc = 0.0
        trig = math.cos if sec.use_cos else math.sin
        for term in sec.terms_a:
            arg = (
                term.d * delaunay_full["D"]
                + term.lp * delaunay_full["LP"]
                + term.l * delaunay_full["L"]
                + term.f * delaunay_full["F"]
            )
            amp = (
                _poly_c0_only(term.coeffs)
                if poisson_mode == "c0_only"
                else _poly_full(term.coeffs, t)
            )
            acc += amp * trig(_arg_rad(arg))
        return acc * t_factor

    if sec.serie == "B":
        val = s.eval_serie_b(
            zeta,
            delaunay_lin,
            sec.terms_b,
            t,
            distance_term=sec.coord == "dist",
        )
        return val * t_factor

    if sec.serie == "C":
        val = s.eval_serie_c(
            planetary,
            delaunay_lin,
            sec.terms_c,
            distance_term=sec.coord == "dist",
        )
        return val * t_factor

    val = s.eval_serie_d(
        planetary,
        delaunay_lin,
        sec.terms_d,
        distance_term=sec.coord == "dist",
    )
    return val * t_factor


def compute_imcce_spherical_arcsec(
    t: float,
    *,
    poisson_mode: Literal["full", "c0_only"] = "full",
    per_section: bool = False,
) -> tuple[float, float, float] | tuple[float, float, float, dict[str, dict[str, float]]]:
    """
    Geocentric Moon in ELP2000-82B internal frame (arcsec, arcsec, km).

    t = Julian centuries since J2000 TT (not Mayan atomic seconds).
    """
    sections = _sections()
    delaunay_full = compute_delaunay_arguments(t, n_terms=5)
    delaunay_lin = compute_delaunay_arguments(t, n_terms=2)
    zeta = compute_precession_argument(t)
    planetary = compute_planetary_arguments(t)

    lon = lat = dist = 0.0
    per_file: dict[str, dict[str, float]] = {}
    for sec in sections:
        fname = _section_file_name(sec)
        val = _eval_section(
            sec,
            t,
            delaunay_full=delaunay_full,
            delaunay_lin=delaunay_lin,
            zeta=zeta,
            planetary=planetary,
            poisson_mode=poisson_mode,
        )
        if sec.coord == "lon":
            lon += val
        elif sec.coord == "lat":
            lat += val
        else:
            dist += val
        if per_section:
            bucket = per_file.setdefault(fname, {"lon": 0.0, "lat": 0.0, "dist": 0.0})
            bucket[sec.coord] += val

    elp = compute_elp_arguments(t, n_terms=5)
    lon += elp["W1"]
    if per_section:
        per_file.setdefault("W1_mean", {"lon": elp["W1"], "lat": 0.0, "dist": 0.0})
        return lon, lat, dist, per_file
    return lon, lat, dist


def _section_file_name(sec: ElpSection) -> str:
    from COSMOLOGY.ephemeris.elp2000_series import _SECTION_SPECS

    for fname, serie, coord, t_power, use_cos in _SECTION_SPECS:
        if sec.serie == serie and sec.coord == coord and sec.t_power == t_power:
            if serie != "A" or sec.use_cos == use_cos:
                return fname
    return "unknown"


def compute_imcce_of_date_deg(
    t: float,
    *,
    poisson_mode: Literal["full", "c0_only"] = "full",
    apply_latitude_sign: bool = False,
) -> tuple[float, float, float]:
    """ELP reference frame + accumulated precession to mean equinox of date (degrees, km→AU outside)."""
    lon, lat, dist_km = compute_imcce_spherical_arcsec(t, poisson_mode=poisson_mode)  # type: ignore[misc]
    lon += accumulated_precession_arcsec(t)
    lon_deg = (lon / 3600.0) % 360.0
    lat_deg = lat / 3600.0
    if apply_latitude_sign:
        lat_deg = -lat_deg
    return lon_deg, lat_deg, dist_km


def imcce_j2000_cartesian_km(t: float, *, poisson_mode: Literal["full", "c0_only"] = "full"):
    """ELP spherical → Cartesian with Laskar p,q rotation to J2000 mean dynamical ecliptic."""
    lon, lat, dist = compute_imcce_spherical_arcsec(t, poisson_mode=poisson_mode)  # type: ignore[misc]
    lon_r = lon * math.pi / ARCSEC_PER_RAD
    lat_r = lat * math.pi / ARCSEC_PER_RAD
    x = dist * math.cos(lon_r) * math.cos(lat_r)
    y = dist * math.sin(lon_r) * math.cos(lat_r)
    z = dist * math.sin(lat_r)

    p = (
        0.10180391e-4 * t
        + 0.47020439e-6 * t * t
        - 0.5417367e-9 * t * t * t
        - 0.2507948e-11 * t * t * t * t
        + 0.463486e-14 * t * t * t * t * t
    )
    q = (
        -0.113469002e-3 * t
        + 0.12372674e-6 * t * t
        + 0.12654170e-8 * t * t * t
        - 0.1371808e-11 * t * t * t * t
        - 0.320334e-14 * t * t * t * t * t
    )
    tw = 2.0 * math.sqrt(max(0.0, 1.0 - p * p - q * q))
    xj = (1 - 2 * p * p) * x + 2 * p * q * y + p * tw * z
    yj = 2 * p * q * x + (1 - 2 * q * q) * y - q * tw * z
    zj = -p * tw * x + q * tw * y + (1 - 2 * p * p - 2 * q * q) * z
    return xj, yj, zj, dist


def meeus_arguments_deg(t_century: float) -> dict[str, float]:
    """Meeus Ch.47 D, M, M', F in degrees for cross-check."""
    from COSMOLOGY.astronomy.meeus_ch47 import lunar_fundamentals

    f = lunar_fundamentals(t_century)
    return {
        "D": f.mean_elongation_deg,
        "M": f.sun_mean_anomaly_deg,
        "Mp": f.moon_mean_anomaly_deg,
        "F": f.argument_of_latitude_deg,
    }
