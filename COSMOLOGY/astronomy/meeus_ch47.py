"""
Meeus Astronomical Algorithms Chapter 47 — geocentric Moon (ELP2000-82B based).

Fixes prior bug where periodic longitude terms were added to mean anomaly (M')
instead of mean longitude (L'). Implements full Tables 47.A and 47.B.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from COSMOLOGY.astronomy.meeus_ch47_tables import (
    KM_PER_AU,
    MEEUS_MEAN_DISTANCE_KM,
    PERIODIC_TERMS_B,
    PERIODIC_TERMS_LR,
)
from COSMOLOGY.utils.math import normalize_degrees


@dataclass(frozen=True)
class MeeusLunarFundamentals:
    """Meeus Ch. 47 fundamental arguments at Julian century T from J2000."""

    T: float
    mean_longitude_deg: float
    mean_elongation_deg: float
    sun_mean_anomaly_deg: float
    moon_mean_anomaly_deg: float
    argument_of_latitude_deg: float
    ascending_node_deg: float
    argument_of_perigee_deg: float
    earth_eccentricity: float


def lunar_fundamentals(T: float) -> MeeusLunarFundamentals:
    """Compute Meeus 47.1–47.4 fundamental arguments."""
    Lp = (
        218.3164477
        + 481267.88123421 * T
        - 0.0015786 * T * T
        + T * T * T / 538841.0
        - T * T * T * T / 65194000.0
    )
    D = (
        297.8501921
        + 445267.1114034 * T
        - 0.0018819 * T * T
        + T * T * T / 538841.0
        - T * T * T * T / 60616000.0
    )
    M = 357.5291092 + 35999.0502909 * T - 0.0001536 * T * T + T * T * T / 24490000.0
    Mp = (
        134.9633964
        + 477198.8675055 * T
        + 0.0087414 * T * T
        + T * T * T / 69699.0
        - T * T * T * T / 14712000.0
    )
    F = (
        93.2720950
        + 483202.0175233 * T
        - 0.0036539 * T * T
        - T * T * T / 3526000.0
        + T * T * T * T / 863310000.0
    )
    omega = (
        125.0445479
        - 1934.1362891 * T
        + 0.0020754 * T * T
        + T * T * T / 467410.0
        - T * T * T * T / 60616000.0
    )
    perigee = (
        83.3532465
        + 4069.0137287 * T
        - 0.0103200 * T * T
        - T * T * T / 80053.0
        + T * T * T * T / 18999000.0
    )
    E = 1.0 - (0.002516 + 0.0000074 * T) * T

    return MeeusLunarFundamentals(
        T=T,
        mean_longitude_deg=normalize_degrees(Lp),
        mean_elongation_deg=normalize_degrees(D),
        sun_mean_anomaly_deg=normalize_degrees(M),
        moon_mean_anomaly_deg=normalize_degrees(Mp),
        argument_of_latitude_deg=normalize_degrees(F),
        ascending_node_deg=normalize_degrees(omega),
        argument_of_perigee_deg=normalize_degrees(perigee),
        earth_eccentricity=E,
    )


def _fundamental_radians(f: MeeusLunarFundamentals) -> tuple[float, float, float, float]:
    return (
        math.radians(f.mean_elongation_deg),
        math.radians(f.sun_mean_anomaly_deg),
        math.radians(f.moon_mean_anomaly_deg),
        math.radians(f.argument_of_latitude_deg),
    )


def _sum_lr(f: MeeusLunarFundamentals) -> tuple[float, float]:
    Dr, Mr, Mpr, Fr = _fundamental_radians(f)
    E, E2 = f.earth_eccentricity, f.earth_eccentricity ** 2
    sigmal = 0.0
    sigmar = 0.0
    for d, m, mp, ff, coeff_l, coeff_r in PERIODIC_TERMS_LR:
        arg = d * Dr + m * Mr + mp * Mpr + ff * Fr
        cl, cr = coeff_l, coeff_r
        if abs(m) == 1:
            cl, cr = cl * E, cr * E
        elif abs(m) == 2:
            cl, cr = cl * E2, cr * E2
        sigmal += cl * math.sin(arg)
        sigmar += cr * math.cos(arg)

    Lpr = math.radians(f.mean_longitude_deg)
    A1 = math.radians(119.75 + 131.849 * f.T)
    A2 = math.radians(53.09 + 479264.290 * f.T)
    sigmal += (
        3958.0 * math.sin(A1)
        + 1962.0 * math.sin(Lpr - Fr)
        + 318.0 * math.sin(A2)
    )
    return sigmal, sigmar


def _sum_latitude(f: MeeusLunarFundamentals) -> float:
    Dr, Mr, Mpr, Fr = _fundamental_radians(f)
    E, E2 = f.earth_eccentricity, f.earth_eccentricity ** 2
    sigmab = 0.0
    for d, m, mp, ff, coeff_b in PERIODIC_TERMS_B:
        arg = d * Dr + m * Mr + mp * Mpr + ff * Fr
        cb = coeff_b
        if abs(m) == 1:
            cb *= E
        elif abs(m) == 2:
            cb *= E2
        sigmab += cb * math.sin(arg)

    Lpr = math.radians(f.mean_longitude_deg)
    A1 = math.radians(119.75 + 131.849 * f.T)
    A3 = math.radians(313.45 + 481266.484 * f.T)
    sigmab += (
        -2235.0 * math.sin(Lpr)
        + 382.0 * math.sin(A3)
        + 175.0 * math.sin(A1 - Fr)
        + 175.0 * math.sin(A1 + Fr)
        + 127.0 * math.sin(Lpr - Mpr)
        - 115.0 * math.sin(Lpr + Mpr)
    )
    return sigmab


def meeus_geocentric_moon(T: float) -> tuple[float, float, float]:
    """
    Geocentric ecliptic Moon at Julian century T (J2000-based Meeus series).

    Returns (longitude_deg, latitude_deg, distance_au).
    Longitude referred to mean equinox of date per Meeus Ch. 47.
    """
    f = lunar_fundamentals(T)
    sigmal, sigmar = _sum_lr(f)
    sigmab = _sum_latitude(f)
    lon = normalize_degrees(f.mean_longitude_deg + sigmal / 1_000_000.0)
    lat = sigmab / 1_000_000.0
    dist_km = MEEUS_MEAN_DISTANCE_KM + sigmar / 1000.0
    return lon, lat, dist_km / KM_PER_AU
