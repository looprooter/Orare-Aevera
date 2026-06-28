"""Numerically stable angle and Kepler utilities (float64)."""

from __future__ import annotations

import math

DEG_TO_RAD: float = math.pi / 180.0
RAD_TO_DEG: float = 180.0 / math.pi
ARCSEC_TO_DEG: float = 1.0 / 3600.0


def normalize_degrees(angle: float) -> float:
    a = math.fmod(angle, 360.0)
    return a + 360.0 if a < 0.0 else a


def normalize_signed_degrees(angle: float) -> float:
    a = normalize_degrees(angle)
    return a - 360.0 if a > 180.0 else a


def normalize_radians(angle: float) -> float:
    tau = 2.0 * math.pi
    a = math.fmod(angle, tau)
    return a + tau if a < 0.0 else a


def deg_to_rad(degrees: float) -> float:
    return degrees * DEG_TO_RAD


def rad_to_deg(radians: float) -> float:
    return radians * RAD_TO_DEG


def solve_kepler(
    mean_anomaly_rad: float,
    eccentricity: float,
    tol: float = 1e-14,
    max_iter: int = 60,
) -> float:
    """Newton-Raphson Kepler solver with convergence guard."""
    e = eccentricity
    m = normalize_radians(mean_anomaly_rad)

    if e < 1e-14:
        return m

    e_anom = m if e < 0.8 else math.pi
    for _ in range(max_iter):
        f = e_anom - e * math.sin(e_anom) - m
        fp = 1.0 - e * math.cos(e_anom)
        if abs(fp) < 1e-16:
            break
        delta = f / fp
        e_anom -= delta
        if abs(delta) < tol:
            return normalize_radians(e_anom)

    return normalize_radians(e_anom)


def true_anomaly_from_eccentric(e_anom_rad: float, eccentricity: float) -> float:
    e = eccentricity
    beta = e / (1.0 + math.sqrt(max(1.0 - e * e, 0.0)))
    return (
        e_anom_rad
        + 2.0 * beta * math.sin(e_anom_rad)
        + 1.25 * beta * beta * math.sin(2.0 * e_anom_rad)
    )
