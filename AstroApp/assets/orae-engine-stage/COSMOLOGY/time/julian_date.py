"""Julian Date derived from atomic time only."""

from COSMOLOGY.utils.constants import JD_EPOCH, J2000_JD, SECONDS_PER_DAY, VSOP_TJY


def julian_date(t_atomic: float) -> float:
    return JD_EPOCH + t_atomic / SECONDS_PER_DAY


def julian_century(jd: float) -> float:
    return (jd - J2000_JD) / 36525.0


def vsop87_tau(jd: float) -> float:
    return (jd - J2000_JD) / VSOP_TJY
