"""Mean obliquity — IAU 2006 epsilon_A + Laskar long-period hook."""

from __future__ import annotations

import math

from COSMOLOGY.time.julian_date import julian_century, julian_date
from COSMOLOGY.utils.math import ARCSEC_TO_DEG


def mean_obliquity_deg(t: float) -> float:
    """IAU 2006 mean obliquity of the ecliptic (degrees)."""
    T = julian_century(julian_date(t))
    eps_arcsec = (
        84381.406
        - 46.836769 * T
        - 0.0001831 * T * T
        + 0.00200340 * T * T * T
        - 0.000000576 * T * T * T * T
        - 0.0000000434 * T * T * T * T * T
    )
    eps_deg = eps_arcsec * ARCSEC_TO_DEG
    # Laskar long-period (~41 kyr) placeholder
    eps_deg += 0.013012 * math.sin(2.0 * math.pi * T / 410.0)
    return eps_deg


def true_obliquity_deg(t: float) -> float:
    """Mean obliquity + nutation in obliquity."""
    from COSMOLOGY.orientation.iau2000b import iau2000b_nutation

    eps = mean_obliquity_deg(t)
    _dpsi, deps = iau2000b_nutation(t)
    return eps + deps
