"""Month panel view — fixed 9-column grid via UI grid adapter."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from CALENDAR.indexer.calendar.instances import CalendarRegistry
from CALENDAR.panel_renderer.types import MonthPanelView
from CALENDAR.panel_renderer.week_row_view import build_week_row
from CALENDAR.projection.month_projection import build_month_projection
from CALENDAR_UI_GRID_ADAPTER import build_fixed_month_grid


def _panel_header(
    zodiac_window_index: int,
    sign: str,
) -> dict:
    sign_title = sign.capitalize() if sign else "—"
    return {
        "calendar_solar_year_index": None,
        "solar_year_label": "Solar Year —",
        "month_number": None,
        "month_label": "Month —",
        "zodiac_sign": sign,
        "zodiac_label": f"Zodiac {sign_title}" if sign else "Zodiac —",
    }


def _window_metadata(
    zodiac_window_index: int,
    window_days: tuple,
) -> dict:
    if not window_days:
        return {
            "cycle_index": zodiac_window_index,
            "sign": "",
            "start_mayan_atomic_s": None,
            "end_mayan_atomic_s": None,
            "duration_days": 0,
        }
    by_ordinal = sorted(window_days, key=lambda d: d.day_ordinal)
    first = by_ordinal[0]
    last = by_ordinal[-1]
    return {
        "cycle_index": zodiac_window_index,
        "sign": first.zodiac_sign,
        "start_mayan_atomic_s": first.start_mayan_atomic_s,
        "end_mayan_atomic_s": last.end_mayan_atomic_s,
        "duration_days": len(window_days),
    }


def build_month_view(
    calendar_registry: CalendarRegistry,
    zodiac_window_index: int,
    event_graphs: Mapping[str, tuple[Any, ...]],
    *,
    swas_model=None,
    panel_projection=None,
    ecl_model=None,
    zodiac_window_indices: tuple[int, ...] | None = None,
) -> MonthPanelView:
    projection = build_month_projection(
        calendar_registry,
        zodiac_window_index,
        event_graphs,
        swas_model=swas_model,
        panel_projection=panel_projection,
        ecl_model=ecl_model,
        zodiac_window_indices=zodiac_window_indices,
    )
    grid = build_fixed_month_grid(projection)
    sign = grid.window_days[0].zodiac_sign if grid.window_days else ""

    rows = tuple(
        build_week_row(
            row.lunar_week_index,
            row.slots,
            panel_index=zodiac_window_index,
            display_week_index=row.display_index,
            projection=grid.panel_projection,
        )
        for row in grid.rows
    )

    return MonthPanelView(
        zodiac_window_index=zodiac_window_index,
        grid_columns=grid.grid_columns,
        header=_panel_header(zodiac_window_index, sign),
        column_labels=grid.column_labels,
        lunar_weeks=rows,
        window=_window_metadata(zodiac_window_index, grid.window_days),
    )
