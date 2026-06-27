"""Leap-second history and UTC↔TAI audit (synchronization boundary only)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass(frozen=True)
class LeapSecondRecord:
    effective_utc: datetime
    tai_minus_utc: int
    cumulative_note: str


# IERS bulletin history (UTC civil time boundary — not used in ephemeris math).
_LEAP_SECOND_SCHEDULE: tuple[tuple[datetime, int], ...] = (
    (datetime(1972, 1, 1, tzinfo=timezone.utc), 10),
    (datetime(1972, 7, 1, tzinfo=timezone.utc), 11),
    (datetime(1973, 1, 1, tzinfo=timezone.utc), 12),
    (datetime(1974, 1, 1, tzinfo=timezone.utc), 13),
    (datetime(1975, 1, 1, tzinfo=timezone.utc), 14),
    (datetime(1976, 1, 1, tzinfo=timezone.utc), 15),
    (datetime(1977, 1, 1, tzinfo=timezone.utc), 16),
    (datetime(1978, 1, 1, tzinfo=timezone.utc), 17),
    (datetime(1979, 1, 1, tzinfo=timezone.utc), 18),
    (datetime(1980, 1, 1, tzinfo=timezone.utc), 19),
    (datetime(1981, 7, 1, tzinfo=timezone.utc), 20),
    (datetime(1982, 7, 1, tzinfo=timezone.utc), 21),
    (datetime(1983, 7, 1, tzinfo=timezone.utc), 22),
    (datetime(1985, 7, 1, tzinfo=timezone.utc), 23),
    (datetime(1988, 1, 1, tzinfo=timezone.utc), 24),
    (datetime(1990, 1, 1, tzinfo=timezone.utc), 25),
    (datetime(1991, 1, 1, tzinfo=timezone.utc), 26),
    (datetime(1992, 7, 1, tzinfo=timezone.utc), 27),
    (datetime(1993, 7, 1, tzinfo=timezone.utc), 28),
    (datetime(1994, 7, 1, tzinfo=timezone.utc), 29),
    (datetime(1996, 1, 1, tzinfo=timezone.utc), 30),
    (datetime(1997, 7, 1, tzinfo=timezone.utc), 31),
    (datetime(1999, 1, 1, tzinfo=timezone.utc), 32),
    (datetime(2006, 1, 1, tzinfo=timezone.utc), 33),
    (datetime(2009, 1, 1, tzinfo=timezone.utc), 34),
    (datetime(2012, 7, 1, tzinfo=timezone.utc), 35),
    (datetime(2015, 7, 1, tzinfo=timezone.utc), 36),
    (datetime(2017, 1, 1, tzinfo=timezone.utc), 37),
)


def tai_minus_utc_seconds(utc_dt: datetime) -> int:
    """TAI−UTC step function at civil UTC instant."""
    offset = 10
    for effective_dt, value in _LEAP_SECOND_SCHEDULE:
        if utc_dt >= effective_dt:
            offset = value
        else:
            break
    return offset


def leap_second_table() -> tuple[LeapSecondRecord, ...]:
    records: list[LeapSecondRecord] = []
    for effective_dt, value in _LEAP_SECOND_SCHEDULE:
        records.append(
            LeapSecondRecord(
                effective_utc=effective_dt,
                tai_minus_utc=value,
                cumulative_note=f"TAI = UTC + {value} s from this date forward",
            )
        )
    return tuple(records)


def leap_second_table_to_dict() -> list[dict[str, str | int]]:
    return [
        {
            "effective_utc": r.effective_utc.isoformat(),
            "tai_minus_utc": r.tai_minus_utc,
            "note": r.cumulative_note,
        }
        for r in leap_second_table()
    ]
