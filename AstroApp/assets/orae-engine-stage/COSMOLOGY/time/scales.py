"""Time-scale conversion framework (atomic / TT / TDB)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from COSMOLOGY.time.atomic_time import mayan_epoch_to_datetime
from COSMOLOGY.time.julian_date import julian_date
from COSMOLOGY.time.leap_seconds import tai_minus_utc_seconds
from COSMOLOGY.utils.constants import (
    J2000_JD,
    MAYAN_EPOCH,
    SECONDS_PER_DAY,
    TT_MINUS_TAI_SECONDS,
)


@dataclass(frozen=True)
class TimeScales:
    t_atomic: float
    t_utc: float
    t_tai: float
    t_tt: float
    t_tdb: float
    jd: float
    jd_utc: float
    jd_epoch: float
    jd_tt: float
    jd_tdb: float
    utc_iso: str
    tai_iso: str
    tt_iso: str
    tdb_iso: str
    tai_minus_utc_seconds: float
    tt_minus_tai_seconds: float
    tdb_minus_tt_seconds: float


def atomic_to_tt_seconds(t_atomic: float) -> float:
    """
    Terrestrial Time offset from atomic clock.

    Treats atomic layer as TAI-equivalent: TT = TAI + 32.184 s.
    """
    return t_atomic + TT_MINUS_TAI_SECONDS


def tt_to_jd(jd_ut: float, t_atomic: float) -> float:
    """JD in TT (~ JD_UT + (TT-UTC)/day for sub-day precision)."""
    delta_days = TT_MINUS_TAI_SECONDS / SECONDS_PER_DAY
    return jd_ut + delta_days


def tdb_minus_tt_seconds(jd_tt: float) -> float:
    """
    Approximate TDB − TT (Morrison & Stephenson 2004, <2 ms).

    Relativistic hook: replace with full SPICE/DE correction later.
    """
    import math

    t = (jd_tt - J2000_JD) / 36525.0
    g = math.radians(357.53 + 35999.050 * t)
    # Expression is already in seconds (dominant annual terms).
    return 0.001658 * math.sin(g) + 0.000014 * math.sin(2.0 * g)


def compute_time_scales(t_atomic: float) -> TimeScales:
    utc_dt = mayan_epoch_to_datetime(t_atomic)
    tai_utc_now = tai_minus_utc_seconds(utc_dt)
    tai_utc_epoch = tai_minus_utc_seconds(MAYAN_EPOCH)

    t_utc = t_atomic
    t_tai = t_utc + float(tai_utc_now - tai_utc_epoch)
    t_tt = t_tai + TT_MINUS_TAI_SECONDS

    jd = julian_date(t_atomic)
    jd_tt = jd + (tai_utc_now + TT_MINUS_TAI_SECONDS) / SECONDS_PER_DAY
    dt_tdb = tdb_minus_tt_seconds(jd_tt)
    t_tdb = t_tt + dt_tdb
    jd_tdb = jd_tt + dt_tdb / SECONDS_PER_DAY

    tai_dt = utc_dt + timedelta(seconds=tai_utc_now)
    tt_dt = tai_dt + timedelta(seconds=TT_MINUS_TAI_SECONDS)
    tdb_dt = tt_dt + timedelta(seconds=dt_tdb)

    return TimeScales(
        t_atomic=t_atomic,
        t_utc=t_utc,
        t_tai=t_tai,
        t_tt=t_tt,
        t_tdb=t_tdb,
        jd=jd,
        jd_utc=jd,
        jd_epoch=julian_date(0.0),
        jd_tt=jd_tt,
        jd_tdb=jd_tdb,
        utc_iso=utc_dt.isoformat(),
        tai_iso=tai_dt.isoformat(),
        tt_iso=tt_dt.isoformat(),
        tdb_iso=tdb_dt.isoformat(),
        tai_minus_utc_seconds=float(tai_utc_now),
        tt_minus_tai_seconds=TT_MINUS_TAI_SECONDS,
        tdb_minus_tt_seconds=dt_tdb,
    )
