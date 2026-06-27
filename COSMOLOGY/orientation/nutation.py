"""Nutation layer — IAU 2000B default, 2000A hook."""

from COSMOLOGY.orientation.iau2000b import iau2000b_nutation
from COSMOLOGY.utils.math import normalize_signed_degrees


def nutation_longitude(t: float) -> float:
    dpsi, _deps = iau2000b_nutation(t)
    return normalize_signed_degrees(dpsi)


def nutation_obliquity(t: float) -> float:
    _dpsi, deps = iau2000b_nutation(t)
    return deps


def nutation_iau2000a(t: float) -> tuple[float, float]:
    """Hook for full IAU 2000A table (not loaded — use 2000B)."""
    raise NotImplementedError("IAU 2000A nutation series not bundled; use iau2000b_nutation")
