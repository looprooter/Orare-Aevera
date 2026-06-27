"""UI grid adapter — fixed 9-column presentation frame over synthesizer output."""

from CALENDAR_UI_GRID_ADAPTER.fixed_grid import (
    COLUMN_LABELS,
    UI_GRID_COLUMNS,
    MonthPanelProjection,
    build_fixed_month_grid,
)
from CALENDAR_UI_GRID_ADAPTER.models import FixedGridMonthView, FixedGridRow

__all__ = [
    "COLUMN_LABELS",
    "UI_GRID_COLUMNS",
    "MonthPanelProjection",
    "FixedGridMonthView",
    "FixedGridRow",
    "build_fixed_month_grid",
]
