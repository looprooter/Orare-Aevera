"""Fixed 9-column lunar week row — UI frame only, truth week may be shorter."""

from __future__ import annotations

from CALENDAR.indexer.calendar.instances import CalendarDayInstance
from CALENDAR.panel_renderer.cell_view import cell_from_calendar_day, empty_cell
from CALENDAR.panel_renderer.types import WeekRowView
from CALENDAR.projection.panel_projection import PanelProjectionMap
from CALENDAR_UI_GRID_ADAPTER import UI_GRID_COLUMNS


def build_week_row(
    lunar_week_index: int,
    slots: tuple[CalendarDayInstance | None, ...],
    *,
    panel_index: int,
    display_week_index: int,
    projection: PanelProjectionMap,
) -> WeekRowView:
    if len(slots) != UI_GRID_COLUMNS:
        raise ValueError(f"fixed grid requires {UI_GRID_COLUMNS} slots, got {len(slots)}")

    cells = []
    for col, day in enumerate(slots, start=1):
        if day is not None:
            cell = cell_from_calendar_day(
                day,
                panel_index=panel_index,
                projection=projection,
                display_column=col,
            )
            cells.append(cell if cell is not None else empty_cell(col, active_zodiac_window_index=panel_index))
        else:
            cells.append(empty_cell(col, active_zodiac_window_index=panel_index))

    return WeekRowView(
        week_index=display_week_index,
        lunar_week_index=lunar_week_index,
        week_length=UI_GRID_COLUMNS,
        days=tuple(cells),
    )
