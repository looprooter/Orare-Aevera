"""Fixed 9-column UI grid view models."""

from __future__ import annotations

from dataclasses import dataclass

from CALENDAR.indexer.calendar.instances import CalendarDayInstance
from CALENDAR.projection.panel_projection import PanelProjectionMap


@dataclass(frozen=True)
class FixedGridRow:
    lunar_week_index: int
    display_index: int
    truth_week_length: int
    slots: tuple[CalendarDayInstance | None, ...]


@dataclass(frozen=True)
class FixedGridMonthView:
    zodiac_window_index: int
    grid_columns: int
    column_labels: tuple[str, ...]
    rows: tuple[FixedGridRow, ...]
    panel_projection: PanelProjectionMap
    window_days: tuple[CalendarDayInstance, ...]
