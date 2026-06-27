"""
Month panel projection — derived from SWAS week cohabitation (Phase 11.13).

Panel membership and overflow visibility are presentation concerns.
They must not be assigned during CALENDAR_INDEXER construction.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import TYPE_CHECKING

from CALENDAR.indexer.calendar.instances import CalendarDayInstance, CalendarRegistry
from CALENDAR.swas_reconciler.v3_ecl import EclProjectionModel
from CALENDAR.swas_reconciler.week_builder import SwasWeekModel, build_swas_week_model

if TYPE_CHECKING:
    from collections.abc import Mapping

    from CALENDAR.events.resolver.event_definition import BoundaryEvent


def _day_key(day: CalendarDayInstance) -> tuple[int, int]:
    return (day.zodiac_window_index, day.day_ordinal)


@dataclass(frozen=True)
class DayPanelProjection:
    panel_membership: tuple[tuple[int, str], ...]
    is_overflow_prev: bool
    is_overflow_next: bool


@dataclass(frozen=True)
class PanelProjectionMap:
    """Read-only panel roles keyed by (zodiac_window_index, day_ordinal)."""

    by_day_key: dict[tuple[int, int], DayPanelProjection]

    def role_for_day(
        self,
        day: CalendarDayInstance,
        panel_index: int,
    ) -> str | None:
        projection = self.by_day_key.get(_day_key(day))
        if projection is None:
            return None
        for panel, role in projection.panel_membership:
            if panel == panel_index:
                return role
        return None

    def overflow_flags_for_day(
        self,
        day: CalendarDayInstance,
    ) -> tuple[bool, bool]:
        projection = self.by_day_key.get(_day_key(day))
        if projection is None:
            return False, False
        return projection.is_overflow_prev, projection.is_overflow_next


def _overflow_flags(
    day: CalendarDayInstance,
    panel_membership: tuple[tuple[int, str], ...],
) -> tuple[bool, bool]:
    overflow_panels = {
        panel_index for panel_index, role in panel_membership if role == "overflow"
    }
    is_overflow_next = (day.zodiac_window_index + 1) in overflow_panels
    is_overflow_prev = (day.zodiac_window_index - 1) in overflow_panels
    return is_overflow_prev, is_overflow_next


def build_panel_projection(
    calendar_registry: CalendarRegistry,
    zodiac_window_indices: tuple[int, ...],
    event_graphs: Mapping[str, tuple[BoundaryEvent, ...]],
    swas_model: SwasWeekModel | None = None,
    ecl_model: EclProjectionModel | None = None,
) -> PanelProjectionMap:
    """
    Derive panel membership from zodiac month + SWAS lunar week cohabitation.

    ECL does not alter week cohabitation — truth grouping always comes from SWAS.
    """
    del ecl_model
    model = swas_model or build_swas_week_model(
        calendar_registry.calendar_days,
        event_graphs,
    )
    by_week: dict[int, list[CalendarDayInstance]] = defaultdict(list)
    for day in calendar_registry.calendar_days:
        week_id = model.day_to_week_id.get(_day_key(day))
        if week_id is not None:
            by_week[week_id].append(day)

    projections: dict[tuple[int, int], DayPanelProjection] = {}
    for day in calendar_registry.calendar_days:
        key = _day_key(day)
        merged: dict[int, str] = {day.zodiac_window_index: "in_month"}

        week_id = model.day_to_week_id.get(key)
        if week_id is not None:
            week_days = by_week.get(week_id, [])
            for panel_index in zodiac_window_indices:
                if panel_index == day.zodiac_window_index:
                    continue
                if any(d.zodiac_window_index == panel_index for d in week_days):
                    merged[panel_index] = "overflow"

        membership = tuple(sorted(merged.items()))
        overflow_prev, overflow_next = _overflow_flags(day, membership)
        projections[key] = DayPanelProjection(
            panel_membership=membership,
            is_overflow_prev=overflow_prev,
            is_overflow_next=overflow_next,
        )

    return PanelProjectionMap(by_day_key=projections)


def calendar_days_for_panel(
    calendar_registry: CalendarRegistry,
    panel_index: int,
    projection: PanelProjectionMap,
) -> tuple[CalendarDayInstance, ...]:
    visible: list[CalendarDayInstance] = []
    for day in calendar_registry.calendar_days:
        if projection.role_for_day(day, panel_index) is not None:
            visible.append(day)
    return tuple(visible)


def panel_role_for_day(
    day: CalendarDayInstance,
    panel_index: int,
    projection: PanelProjectionMap,
) -> str | None:
    return projection.role_for_day(day, panel_index)
