"""Projection layer — panel/month views and dynamic structure projector."""

from CALENDAR.projection.dynamic_projector import CalendarProjector, CalendarStructure
from CALENDAR.projection.month_projection import (
    LunarPanelRow,
    MonthProjection,
    build_lunar_panel_rows,
    build_month_projection,
)
from CALENDAR.projection.panel_lookup import calendar_days_for_panel, panel_role_for_day
from CALENDAR.projection.panel_projection import (
    DayPanelProjection,
    PanelProjectionMap,
    build_panel_projection,
)

__all__ = [
    "CalendarProjector",
    "CalendarStructure",
    "DayPanelProjection",
    "LunarPanelRow",
    "MonthProjection",
    "PanelProjectionMap",
    "build_lunar_panel_rows",
    "build_month_projection",
    "build_panel_projection",
    "calendar_days_for_panel",
    "panel_role_for_day",
]
