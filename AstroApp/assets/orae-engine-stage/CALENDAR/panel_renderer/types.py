"""View-model types for panel_renderer — presentation only, no computation."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from CALENDAR.panel_renderer.layout_contract import (
    ZODIAC_ACTIVE_OPACITY,
    ZODIAC_INACTIVE_OPACITY,
)

@dataclass(frozen=True)
class CellStyle:
    opacity: float = ZODIAC_ACTIVE_OPACITY
    emphasize_anchor: bool = False
    is_padding: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "opacity": self.opacity,
            "emphasize_anchor": self.emphasize_anchor,
            "is_padding": self.is_padding,
        }


@dataclass(frozen=True)
class CellView:
    day_ordinal: int | None
    day_index: int | None
    lunar_week_day_index: int
    lunar_week_index: int | None
    start_mayan_atomic_s: float | None
    end_mayan_atomic_s: float | None
    lunar_phase_label: str | None
    zodiac_window_index: int | None
    zodiac_sign: str | None
    calendar_solar_year_index: int | None
    in_month: bool
    is_overflow: bool
    is_overflow_prev: bool
    is_overflow_next: bool
    is_padding: bool
    style: CellStyle = field(default_factory=CellStyle)

    def to_dict(self) -> dict[str, Any]:
        return {
            "day_ordinal": self.day_ordinal,
            "day_index": self.day_index,
            "lunar_week_day_index": self.lunar_week_day_index,
            "lunar_week_index": self.lunar_week_index,
            "start_mayan_atomic_s": self.start_mayan_atomic_s,
            "end_mayan_atomic_s": self.end_mayan_atomic_s,
            "lunar_phase_label": self.lunar_phase_label,
            "zodiac_window_index": self.zodiac_window_index,
            "zodiac_sign": self.zodiac_sign,
            "calendar_solar_year_index": self.calendar_solar_year_index,
            "in_month": self.in_month,
            "is_overflow": self.is_overflow,
            "is_overflow_prev": self.is_overflow_prev,
            "is_overflow_next": self.is_overflow_next,
            "is_padding": self.is_padding,
            "style": self.style.to_dict(),
        }


@dataclass(frozen=True)
class WeekRowView:
    week_index: int
    lunar_week_index: int
    week_length: int
    days: tuple[CellView, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "week_index": self.week_index,
            "lunar_week_index": self.lunar_week_index,
            "week_length": self.week_length,
            "days": [cell.to_dict() for cell in self.days],
        }


@dataclass(frozen=True)
class MonthPanelView:
    zodiac_window_index: int
    grid_columns: int
    header: dict[str, Any]
    column_labels: tuple[str, ...]
    lunar_weeks: tuple[WeekRowView, ...]
    window: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "zodiac_window_index": self.zodiac_window_index,
            "grid_columns": self.grid_columns,
            "panel_width": self.grid_columns,
            "header": self.header,
            "column_labels": list(self.column_labels),
            "lunar_weeks": [row.to_dict() for row in self.lunar_weeks],
            "window": self.window,
        }
