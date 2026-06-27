"""Single calendar cell — positional projection of CalendarDayInstance."""

from __future__ import annotations

from CALENDAR.indexer.calendar.instances import CalendarDayInstance
from CALENDAR.panel_renderer.layout_contract import zodiac_emphasis_opacity
from CALENDAR.panel_renderer.types import CellStyle, CellView
from CALENDAR.projection.panel_projection import PanelProjectionMap


def empty_cell(column: int, *, active_zodiac_window_index: int) -> CellView:
    """Fixed-grid placeholder — not an SI-day, presentation only."""
    return CellView(
        day_ordinal=None,
        day_index=None,
        lunar_week_day_index=column,
        lunar_week_index=None,
        start_mayan_atomic_s=None,
        end_mayan_atomic_s=None,
        lunar_phase_label=None,
        zodiac_window_index=None,
        zodiac_sign=None,
        calendar_solar_year_index=None,
        in_month=False,
        is_overflow=False,
        is_overflow_prev=False,
        is_overflow_next=False,
        is_padding=True,
        style=CellStyle(
            opacity=zodiac_emphasis_opacity(None, active_zodiac_window_index),
            emphasize_anchor=False,
            is_padding=True,
        ),
    )


def _cell_style(
    day: CalendarDayInstance,
    *,
    active_zodiac_window_index: int,
    display_column: int,
) -> CellStyle:
    return CellStyle(
        opacity=zodiac_emphasis_opacity(day.zodiac_window_index, active_zodiac_window_index),
        emphasize_anchor=display_column == 1,
        is_padding=False,
    )


def cell_from_calendar_day(
    day: CalendarDayInstance,
    *,
    panel_index: int,
    projection: PanelProjectionMap,
    display_column: int | None = None,
) -> CellView | None:
    role = projection.role_for_day(day, panel_index)
    if role is None:
        return None
    in_month = role == "in_month"
    is_overflow = role == "overflow"
    overflow_prev, overflow_next = projection.overflow_flags_for_day(day)
    column = display_column if display_column is not None else day.lunar_week_day_index
    return CellView(
        day_ordinal=day.day_ordinal,
        day_index=day.day_ordinal,
        lunar_week_day_index=column,
        lunar_week_index=day.lunar_week_index,
        start_mayan_atomic_s=day.start_mayan_atomic_s,
        end_mayan_atomic_s=day.end_mayan_atomic_s,
        lunar_phase_label=day.lunar_phase_label,
        zodiac_window_index=day.zodiac_window_index,
        zodiac_sign=day.zodiac_sign,
        calendar_solar_year_index=None,
        in_month=in_month,
        is_overflow=is_overflow,
        is_overflow_prev=overflow_prev,
        is_overflow_next=overflow_next,
        is_padding=False,
        style=_cell_style(
            day,
            active_zodiac_window_index=panel_index,
            display_column=column,
        ),
    )
