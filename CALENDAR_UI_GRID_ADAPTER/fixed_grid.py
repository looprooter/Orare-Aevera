"""
Phase 11.11 — fixed 9-column UI grid adapter (presentation only).

Maps variable-length synthesizer month projections onto a stable 9-column frame.
Does not modify indexer truth, lunar week identity, or SI-day ordering.
"""

from __future__ import annotations

from CALENDAR.indexer.calendar.instances import CalendarDayInstance
from CALENDAR.projection.month_projection import MonthProjection
from CALENDAR_UI_GRID_ADAPTER.models import FixedGridMonthView, FixedGridRow

UI_GRID_COLUMNS = 9
COLUMN_LABELS: tuple[str, ...] = tuple(str(i) for i in range(1, UI_GRID_COLUMNS + 1))

MonthPanelProjection = MonthProjection


def build_fixed_month_grid(
    panel_projection: MonthPanelProjection,
) -> FixedGridMonthView:
    """
    Normalize synthesizer rows to exactly 9 columns per week.

    Missing positions become None placeholders — weeks are not split or merged.
    """
    fixed_rows: list[FixedGridRow] = []
    for row in panel_projection.rows:
        slots: list[CalendarDayInstance | None] = [None] * UI_GRID_COLUMNS
        positions = (
            row.day_positions
            if row.day_positions
            else tuple(d.lunar_week_day_index for d in row.days)
        )
        for day, pos in zip(row.days, positions):
            if 1 <= pos <= UI_GRID_COLUMNS:
                slots[pos - 1] = day
        fixed_rows.append(
            FixedGridRow(
                lunar_week_index=row.lunar_week_index,
                display_index=row.display_index,
                truth_week_length=row.week_length,
                slots=tuple(slots),
            )
        )
    return FixedGridMonthView(
        zodiac_window_index=panel_projection.zodiac_window_index,
        grid_columns=UI_GRID_COLUMNS,
        column_labels=COLUMN_LABELS,
        rows=tuple(fixed_rows),
        panel_projection=panel_projection.panel_projection,
        window_days=panel_projection.window_days,
    )
