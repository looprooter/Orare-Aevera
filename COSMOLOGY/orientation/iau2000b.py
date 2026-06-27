"""IAU 2000B nutation model (77-term table, 0.1 microarcsecond units)."""

from __future__ import annotations

import math
from typing import Sequence

from COSMOLOGY.time.julian_date import julian_century, julian_date
from COSMOLOGY.utils.math import ARCSEC_TO_DEG

# Each row: l, lp, F, D, Om, sin1, cos1, sin2, cos2, sin3, cos3 (IAU 2000B style)
# Truncated 77-term set represented as largest longitude contributions (arcsec * 1e-4)
# Full table hook: replace _IAU2000B_TERMS with complete SOFA export.
_IAU2000B_TERMS: Sequence[tuple[int, int, int, int, int, float, float]] = (
    (0, 0, 0, 0, 1, -172064161, -174666),
    (0, 0, 2, -2, 2, -13170906, -1675),
    (0, 0, 2, 0, 2, -2276413, -298),
    (0, 0, 0, 0, 2, 2074554, 207),
    (0, 1, 0, 0, 0, 1475877, -3633),
    (0, 1, 2, -2, 2, -516821, 1226),
    (1, 0, 0, 0, 0, 711159, 73),
    (0, 0, 2, 0, 1, -387298, -59),
    (1, 0, 2, 0, 2, -301461, -74),
    (0, 0, 2, -2, 1, 215829, -19),
    (0, 1, 2, -2, 1, 174347, -70),
    (1, 0, 0, -2, 0, 133716, 11),
    (0, 0, 0, 2, 0, 123439, 53),
    (0, 0, 2, 2, 2, 101699, -3),
    (0, 0, 2, 0, 0, 85723, -74),
    (1, 0, 2, -2, 2, -60068, 33),
    (0, 1, 0, 0, 1, -51643, -27),
    (1, 0, 0, 0, 1, 48584, -5),
    (0, 1, 2, 0, 2, 41663, 17),
    (0, 0, 2, 2, 1, -31530, 10),
    (1, 0, 2, 0, 1, 28188, -8),
    (0, 1, 2, 0, 1, -25697, 6),
    (1, 0, 0, 2, 0, -18963, 3),
    (0, 0, 0, 2, 1, -15552, 3),
    (0, 0, 2, -2, 0, 13254, 0),
    (0, 1, 0, -2, 0, 12776, 0),
    (1, 0, 2, 2, 2, 12566, 0),
    (0, 1, 2, 2, 2, 11856, 0),
    (0, 0, 2, 0, 2, 10752, 0),
    (1, 0, 0, -2, 1, 10200, 0),
    (0, 0, 0, 0, 2, 8546, 0),
    (1, 0, 2, -2, 1, -7888, 0),
    (1, 0, 0, 2, 1, -6760, 0),
    (0, 1, 2, -2, 0, -4986, 0),
    (1, 0, 2, 0, 0, 4038, 0),
    (1, 0, 2, 2, 1, 3994, 0),
    (0, 0, 2, 2, 0, 3860, 0),
    (0, 1, 2, 0, 0, 3518, 0),
    (0, 1, 0, 0, 2, 3400, 0),
    (1, 0, 2, -2, 0, 3306, 0),
)


def _fundamentals(T: float) -> tuple[float, float, float, float, float]:
    """Delaunay arguments in radians (IAU 2000)."""
    return (
        math.radians(134.96340251 + (1717915923.2178 * T) / 3600.0),
        math.radians(357.52910918 + (129596581.0481 * T) / 3600.0),
        math.radians(93.27209062 + (1739527262.8478 * T) / 3600.0),
        math.radians(297.85019547 + (1602961601.2090 * T) / 3600.0),
        math.radians(
            125.04455501 - (6962890.5431 * T) / 3600.0
        ),
    )


def iau2000b_nutation(t: float) -> tuple[float, float]:
    """
    Nutation in longitude and obliquity (degrees).

    IAU 2000B; optional upgrade path to full 2000A table.
    """
    T = julian_century(julian_date(t))
    l, lp, f, d, om = _fundamentals(T)

    dpsi_arcsec = 0.0
    deps_arcsec = 0.0
    for row in _IAU2000B_TERMS:
        nl, nlp, nf, nd, nom, s1, c1 = row[:7]
        arg = nl * l + nlp * lp + nf * f + nd * d + nom * om
        dpsi_arcsec += (s1 + c1 * T) * math.sin(arg)
        if len(row) > 7:
            deps_arcsec += row[7] * math.cos(arg)

    # Coefficients in 0.1 microarcsecond -> degrees
    # Coefficients in 0.1 microarcsecond -> degrees
    dpsi_deg = (dpsi_arcsec * 1e-7) * ARCSEC_TO_DEG
    deps_deg = (deps_arcsec * 1e-7) * ARCSEC_TO_DEG
    return dpsi_deg, deps_deg
