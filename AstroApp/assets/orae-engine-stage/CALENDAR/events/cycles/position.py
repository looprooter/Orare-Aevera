"""Angular helpers for static cycle boundaries (geometry only, no time)."""

from __future__ import annotations

import math
from typing import Callable

from COSMOLOGY.utils.math import normalize_degrees, normalize_signed_degrees


def signed_angle_delta(current_deg: float, target_deg: float) -> float:
    """Signed shortest arc from current to target in degrees (−180, 180]."""
    return normalize_signed_degrees(target_deg - normalize_degrees(current_deg))


def circular_residual_deg(theta_deg: float, target_deg: float) -> float:
    """
    Universal S¹ residual for root-finding (signed shortest-arc in degrees).

    Zero iff θ ≡ θ_target (mod 360°). Used with bracket+bisection; converged
    roots are validated via ``is_boundary_match`` in EVENT_RESOLVER.
    """
    return signed_angle_delta(theta_deg, target_deg)


def is_boundary_match(
    current_deg: float,
    target_deg: float,
    *,
    tol_deg: float = 1.0,
) -> bool:
    """True when current is at the intended boundary (not a false bracket)."""
    return abs(signed_angle_delta(current_deg, target_deg)) <= tol_deg


def heliocentric_longitude_rate_deg_per_day(
    x_au: float,
    y_au: float,
    vx_au_per_day: float,
    vy_au_per_day: float,
) -> float:
    """Ecliptic-plane longitude rate from heliocentric Cartesian state."""
    r2 = x_au * x_au + y_au * y_au
    if r2 <= 0.0:
        return 0.0
    rate_rad_per_day = (x_au * vy_au_per_day - y_au * vx_au_per_day) / r2
    return math.degrees(rate_rad_per_day)


def aspect_elongation_deg(lon_a_deg: float, lon_b_deg: float) -> float:
    """Signed ecliptic elongation b−a in (−180, 180] — S¹ aspect coordinate."""
    return normalize_signed_degrees(lon_b_deg - lon_a_deg)


def ecliptic_separation_deg(lon_a_deg: float, lon_b_deg: float) -> float:
    """Minor-arc separation in degrees [0, 180]."""
    delta = abs(aspect_elongation_deg(lon_a_deg, lon_b_deg))
    return min(delta, 360.0 - delta)


def scalar_derivative(
    f: Callable[[float], float],
    t: float,
    *,
    eps_s: float = 60.0,
) -> float:
    """Central finite-difference derivative for scalar extremum residuals."""
    return (f(t + eps_s) - f(t - eps_s)) / (2.0 * eps_s)


def is_rate_boundary_match(
    boundary_id: str,
    rate_before: float,
    rate_after: float,
    *,
    tol: float = 1e-8,
) -> bool:
    """Validate rate-root by boundary semantics (Type B)."""
    if boundary_id in ("station", "station_direct"):
        return abs(rate_before) > tol or abs(rate_after) > tol
    if boundary_id == "retrograde_start":
        return rate_before > tol and rate_after < -tol
    if boundary_id == "retrograde_end":
        return rate_before < -tol and rate_after > tol
    return True


def is_extremum_boundary_match(
    boundary_id: str,
    value_before: float,
    value_at: float,
    value_after: float,
    *,
    atol: float = 1e-6,
) -> bool:
    """Validate scalar extremum root (Type C)."""
    if boundary_id in ("perihelion", "perigee", "solar_minimum"):
        return value_at <= value_before + atol and value_at <= value_after + atol
    if boundary_id in ("aphelion", "apogee", "solar_maximum"):
        return value_at + atol >= value_before and value_at + atol >= value_after
    return True
