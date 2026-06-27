"""
Phase 11.3 — strict SI-day containment anchor layer.

Anchors are contained, not chosen. No day snapping, rounding, or optimization.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Literal

from CALENDAR.indexer.calendar.anchor_map import AnchorEventType, AnchorRecord, FrozenAnchorMap
from CALENDAR.specifier import SEASONAL_DAY_ONE_ANCHORS
from CALENDAR.events.cycles.solar_zodiac import SIGN_NAMES
from CALENDAR.specifier.ALIGNMENT_SPECIFIER.alignment_rules import (
    LUNAR_WEEK_ANCHOR_BOUNDARY_IDS,
)
from CALENDAR.indexer.dynamic.indexer import phase_label_at
from CALENDAR.events.resolver.event_definition import BoundaryEvent


@dataclass(frozen=True)
class SiDayInterval:
    """Half-open SI-day interval [start, end)."""

    interval_id: int
    start_mayan_atomic_s: float
    end_mayan_atomic_s: float

    def contains(self, timestamp: float) -> bool:
        return self.start_mayan_atomic_s <= timestamp < self.end_mayan_atomic_s


def si_interval_containing(timestamp: float, day_seconds: float) -> SiDayInterval:
    """
    Assign timestamp to the unique SI-day interval that contains it.

    Half-open rule: start <= t < end. If t equals an interval end boundary,
    it belongs to the next interval (deterministic SI-day definition).
    """
    if day_seconds <= 0:
        raise ValueError("day_seconds must be positive")
    interval_id = math.floor(timestamp / day_seconds)
    start = interval_id * day_seconds
    end = start + day_seconds
    if timestamp >= end:
        interval_id += 1
        start = interval_id * day_seconds
        end = start + day_seconds
    return SiDayInterval(
        interval_id=interval_id,
        start_mayan_atomic_s=start,
        end_mayan_atomic_s=end,
    )


def si_day_start(timestamp: float, day_seconds: float) -> float:
    """SI-day start for the interval containing timestamp."""
    return si_interval_containing(timestamp, day_seconds).start_mayan_atomic_s


def _interval_for_event(event: BoundaryEvent, day_seconds: float) -> SiDayInterval:
    return si_interval_containing(event.mayan_atomic_s, day_seconds)


def build_frozen_anchor_map(
    anchor_events: dict[str, tuple[BoundaryEvent, ...]],
    *,
    day_seconds: float,
) -> FrozenAnchorMap:
    """
    Step 2 — assign anchors via SI-day containment ONLY; freeze result.

    No proximity-based day selection, drift optimization, or structural fields.
    """
    records: list[AnchorRecord] = []
    phase_events = anchor_events.get("lunar", ())

    for event in anchor_events.get("seasonal", ()):
        if event.boundary_id not in SEASONAL_DAY_ONE_ANCHORS.values():
            continue
        interval = _interval_for_event(event, day_seconds)
        records.append(
            AnchorRecord(
                event_type="seasonal",
                boundary_id=event.boundary_id,
                timestamp_mayan_atomic_s=event.mayan_atomic_s,
                si_day_interval_id=interval.interval_id,
                si_day_interval_start_mayan_atomic_s=interval.start_mayan_atomic_s,
                si_day_interval_end_mayan_atomic_s=interval.end_mayan_atomic_s,
            )
        )

    for event in phase_events:
        if event.boundary_id not in LUNAR_WEEK_ANCHOR_BOUNDARY_IDS:
            continue
        interval = _interval_for_event(event, day_seconds)
        records.append(
            AnchorRecord(
                event_type="lunar",
                boundary_id=event.boundary_id,
                timestamp_mayan_atomic_s=event.mayan_atomic_s,
                si_day_interval_id=interval.interval_id,
                si_day_interval_start_mayan_atomic_s=interval.start_mayan_atomic_s,
                si_day_interval_end_mayan_atomic_s=interval.end_mayan_atomic_s,
                phase_label=phase_label_at(phase_events, event.mayan_atomic_s),
            )
        )

    for event in anchor_events.get("solar", ()):
        if not event.boundary_id.endswith("_ingress"):
            continue
        interval = _interval_for_event(event, day_seconds)
        records.append(
            AnchorRecord(
                event_type="solar",
                boundary_id=event.boundary_id,
                timestamp_mayan_atomic_s=event.mayan_atomic_s,
                si_day_interval_id=interval.interval_id,
                si_day_interval_start_mayan_atomic_s=interval.start_mayan_atomic_s,
                si_day_interval_end_mayan_atomic_s=interval.end_mayan_atomic_s,
            )
        )

    return FrozenAnchorMap(
        records=tuple(records),
        metadata={
            "pipeline": "anchor_containment_v1",
            "day_seconds": day_seconds,
            "frozen": True,
        },
    )


class AnchorContainmentError(ValueError):
    """Raised when an event is not contained in exactly one SI-day interval."""


def validate_anchor_containment(
    frozen_map: FrozenAnchorMap,
    *,
    day_seconds: float,
) -> None:
    """Assert every anchor timestamp lies in its recorded SI-day interval."""
    violations: list[str] = []
    for record in frozen_map.records:
        interval = SiDayInterval(
            interval_id=record.si_day_interval_id,
            start_mayan_atomic_s=record.si_day_interval_start_mayan_atomic_s,
            end_mayan_atomic_s=record.si_day_interval_end_mayan_atomic_s,
        )
        if not interval.contains(record.timestamp_mayan_atomic_s):
            violations.append(
                f"{record.event_type}/{record.boundary_id} t={record.timestamp_mayan_atomic_s} "
                f"not in [{interval.start_mayan_atomic_s}, {interval.end_mayan_atomic_s})"
            )
            continue
        expected = si_interval_containing(record.timestamp_mayan_atomic_s, day_seconds)
        if expected.interval_id != record.si_day_interval_id:
            violations.append(
                f"{record.event_type}/{record.boundary_id}: interval id mismatch "
                f"{record.si_day_interval_id} != {expected.interval_id}"
            )
    if violations:
        raise AnchorContainmentError(
            f"anchor containment failed ({len(violations)}): {violations[0]}"
        )


def next_zodiac_sign(sign: str) -> str:
    """Next sign in tropical order (for horizon trailing-month structural layout)."""
    index = SIGN_NAMES.index(sign.lower())
    return SIGN_NAMES[(index + 1) % len(SIGN_NAMES)]


def seasonal_si_start_in_span(
    frozen_map: FrozenAnchorMap,
    sign: str,
    span_start: float,
    span_end: float,
) -> float | None:
    """
    Read-only lookup — frozen seasonal anchor SI start intersecting [span_start, span_end).

    Uses SI-day interval containment in span only (no proximity-based selection).
    """
    boundary_id = SEASONAL_DAY_ONE_ANCHORS.get(sign.lower())
    if not boundary_id:
        return None
    for record in frozen_map.seasonal_records:
        if record.boundary_id != boundary_id:
            continue
        si_start = record.si_day_interval_start_mayan_atomic_s
        if span_start <= si_start < span_end:
            return si_start
    return None


def seasonal_anchor_start_in_window(
    frozen_map: FrozenAnchorMap,
    *,
    sign: str,
    window_start: float,
    window_end: float,
    ingress_timestamp: float,
    day_seconds: float,
) -> float:
    """
    Structural helper — read-only lookup from frozen seasonal anchors in window.

    Matches when event timestamp or anchor SI start lies in the window span.
    Falls back to ingress SI containment (not proximity matching).
    """
    boundary_id = SEASONAL_DAY_ONE_ANCHORS.get(sign.lower())
    if boundary_id:
        candidates: list[float] = []
        for record in frozen_map.seasonal_records:
            if record.boundary_id != boundary_id:
                continue
            si_start = record.si_day_interval_start_mayan_atomic_s
            if window_start <= record.timestamp_mayan_atomic_s < window_end:
                candidates.append(si_start)
            elif window_start <= si_start < window_end:
                candidates.append(si_start)
        if candidates:
            earliest = candidates[0]
            for candidate in candidates[1:]:
                if candidate < earliest:
                    earliest = candidate
            return earliest
    return si_interval_containing(ingress_timestamp, day_seconds).start_mayan_atomic_s
