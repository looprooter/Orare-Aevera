"""Calendar instance records — calendar-specific indexed structure."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from CALENDAR.events.resolver.event_definition import BoundaryEvent


@dataclass(frozen=True)
class EpochSegmentInstance:
    """Mayan Epoch (t=0) → first vernal equinox. Calendar Year 0."""

    start_mayan_atomic_s: float
    end_mayan_atomic_s: float
    end: BoundaryEvent

    @property
    def duration_mayan_atomic_s(self) -> float:
        return self.end_mayan_atomic_s - self.start_mayan_atomic_s


@dataclass(frozen=True)
class CalendarDayInstance:
    """Authoritative calendar day within one zodiac window."""

    zodiac_window_index: int
    day_ordinal: int
    start_mayan_atomic_s: float
    end_mayan_atomic_s: float
    zodiac_sign: str
    lunar_week_index: int = -1
    lunar_week_day_index: int = 0
    lunar_phase_label: str | None = None
    is_overflow_prev: bool = False
    is_overflow_next: bool = False
    panel_membership: tuple[tuple[int, str], ...] = ()


@dataclass(frozen=True)
class LunarWeekInstance:
    """Explicit lunar week record derived from shared lunar_week_index on days."""

    lunar_week_index: int
    anchor_phase_label: str | None
    segment_start_mayan_atomic_s: float
    segment_end_mayan_atomic_s: float
    day_keys: tuple[tuple[int, int], ...] = ()


@dataclass(frozen=True)
class CalendarRegistry:
    """Calendar-specific indexed output from DynamicCycleRegistry + CALENDAR_SPECIFIER."""

    calendar_spec_id: str
    cosmology_version: str
    legacy_calendar_model_id: str
    calendar_days: tuple[CalendarDayInstance, ...] = ()
    lunar_weeks: tuple[LunarWeekInstance, ...] = ()
    epoch_segment: EpochSegmentInstance | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
