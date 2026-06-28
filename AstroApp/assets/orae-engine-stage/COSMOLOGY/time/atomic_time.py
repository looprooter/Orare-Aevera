"""Master atomic clock: seconds since Mayan epoch."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from COSMOLOGY.utils.constants import JD_EPOCH, MAYAN_EPOCH, SECONDS_PER_DAY


def mayan_seconds_since_epoch(datetime_utc: datetime) -> float:
    if datetime_utc.tzinfo is None:
        dt = datetime_utc.replace(tzinfo=timezone.utc)
    else:
        dt = datetime_utc.astimezone(timezone.utc)
    return (dt - MAYAN_EPOCH).total_seconds()


def mayan_epoch_to_datetime(seconds: float) -> datetime:
    try:
        return MAYAN_EPOCH + timedelta(seconds=seconds)
    except OverflowError:
        # Proleptic Gregorian from JD (no leap-second table at extreme dates)
        jd = JD_EPOCH + seconds / SECONDS_PER_DAY + 0.5
        z = int(jd)
        f = jd - z
        if z < 2299161:
            a = z
        else:
            alpha = int((z - 1867216.25) / 36524.25)
            a = z + 1 + alpha - alpha // 4
        b = a + 1524
        c = int((b - 122.1) / 365.25)
        d = int(365.25 * c)
        e = int((b - d) / 30.6001)
        day = b - d - int(30.6001 * e)
        month = e - 1 if e < 14 else e - 13
        year = c - 4716 if month > 2 else c - 4715
        hour = int(f * 24)
        minute = int((f * 24 - hour) * 60)
        sec = int((((f * 24 - hour) * 60) - minute) * 60)
        return datetime(year, month, day, hour, minute, sec, tzinfo=timezone.utc)
