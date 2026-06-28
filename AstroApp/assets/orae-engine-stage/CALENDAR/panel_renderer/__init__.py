"""
panel_renderer — canonical server-side month panel renderer (Phase 11 / 18D.2).

NOT React UI. This package converts CALENDAR projection outputs into panel JSON:

  - consumes projection outputs (SWAS, panel_projection, month_projection)
  - produces month panel JSON consumed by the HTTP API and Expo Calendar tab
  - used by live panel generation (LivePanelProvider → build_month_panel)
  - used by artifact generation (compile_calendar_artifact → build_month_panel)

Relocated from AstroApp/calendar_ui_v1 in Phase 18D.2 — ownership belongs to CALENDAR.
"""

from CALENDAR.panel_renderer.layout_contract import COLUMN_LABELS, UI_GRID_COLUMNS
from CALENDAR.panel_renderer.renderer import render_month_panel
from CALENDAR.panel_renderer.types import (
    CellStyle,
    CellView,
    MonthPanelView,
    WeekRowView,
)

__all__ = [
    "COLUMN_LABELS",
    "UI_GRID_COLUMNS",
    "CellStyle",
    "CellView",
    "MonthPanelView",
    "WeekRowView",
    "render_month_panel",
]
