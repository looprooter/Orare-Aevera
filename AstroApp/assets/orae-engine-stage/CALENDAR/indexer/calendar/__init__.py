"""CALENDAR_INDEXER — calendar structure from astronomical registry + specifier."""

from CALENDAR.indexer.calendar.instances import (
    CalendarDayInstance,
    CalendarRegistry,
    EpochSegmentInstance,
    LunarWeekInstance,
)
from CALENDAR.specifier import CALENDAR_DAY_SECONDS

__all__ = [
    "CALENDAR_DAY_SECONDS",
    "CalendarDayInstance",
    "CalendarIndexer",
    "CalendarRegistry",
    "CalendarStructureError",
    "EpochSegmentInstance",
    "LunarWeekInstance",
    "assert_no_policy_leakage",
    "build_calendar_days",
    "calendar_day_containing",
    "calendar_days_for_panel",
    "calendar_days_for_window",
    "epoch_segment_at",
    "panel_role_for_day",
    "validate_calendar_structure",
]


def __getattr__(name: str):
    if name == "CalendarIndexer":
        from CALENDAR.indexer.calendar.indexer import CalendarIndexer

        return CalendarIndexer
    if name == "CalendarStructureError":
        from CALENDAR.indexer.calendar.validation import CalendarStructureError

        return CalendarStructureError
    if name == "assert_no_policy_leakage":
        from CALENDAR.indexer.calendar.validation import assert_no_policy_leakage

        return assert_no_policy_leakage
    if name == "validate_calendar_structure":
        from CALENDAR.indexer.calendar.validation import validate_calendar_structure

        return validate_calendar_structure
    if name == "build_calendar_days":
        from CALENDAR.indexer.calendar.structure import build_calendar_days

        return build_calendar_days
    if name == "calendar_day_containing":
        from CALENDAR.indexer.calendar.lookup import calendar_day_containing

        return calendar_day_containing
    if name == "calendar_days_for_panel":
        from CALENDAR.projection.panel_lookup import calendar_days_for_panel

        return calendar_days_for_panel
    if name == "calendar_days_for_window":
        from CALENDAR.indexer.calendar.lookup import calendar_days_for_window

        return calendar_days_for_window
    if name == "epoch_segment_at":
        from CALENDAR.indexer.calendar.lookup import epoch_segment_at

        return epoch_segment_at
    if name == "panel_role_for_day":
        from CALENDAR.projection.panel_lookup import panel_role_for_day

        return panel_role_for_day
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
