"""J2000 mathematical origin — all ephemeris series use TT relative to J2000."""

from __future__ import annotations

from COSMOLOGY.time.scales import compute_time_scales
from COSMOLOGY.utils.constants import (
    JD_EPOCH,
    J2000_JD,
    SECONDS_PER_DAY,
    TT_MINUS_TAI_SECONDS,
    VSOP_TJY,
)


def jd_tt(t_atomic: float) -> float:
    """Julian Date in TT scale (astronomical calculations)."""
    try:
        return compute_time_scales(t_atomic).jd_tt
    except (OverflowError, ValueError):
        # Far from Mayan Epoch: UTC datetime materialization fails; use linear TT bridge
        return JD_EPOCH + t_atomic / SECONDS_PER_DAY + TT_MINUS_TAI_SECONDS / SECONDS_PER_DAY


def tt_seconds_since_j2000(t_atomic: float) -> float:
    """Terrestrial Time elapsed since J2000.0 TT (mathematical origin)."""
    return (jd_tt(t_atomic) - J2000_JD) * SECONDS_PER_DAY


def julian_century_tt(t_atomic: float) -> float:
    """Julian centuries since J2000.0 TT."""
    return (jd_tt(t_atomic) - J2000_JD) / 36525.0


def vsop87_tau_tt(t_atomic: float) -> float:
    """VSOP87 time argument τ from TT."""
    return (jd_tt(t_atomic) - J2000_JD) / VSOP_TJY
