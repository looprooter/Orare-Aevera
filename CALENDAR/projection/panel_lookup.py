"""Panel visibility lookups — projection layer (Phase 12)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from CALENDAR.indexer.calendar.instances import CalendarDayInstance, CalendarRegistry
from CALENDAR.projection.panel_projection import (
    build_panel_projection,
    calendar_days_for_panel as _days_for_panel,
    panel_role_for_day as _role_for_day,
)

if TYPE_CHECKING:
    from collections.abc import Mapping

    from CALENDAR.events.resolver.event_definition import BoundaryEvent


def _zodiac_window_indices(calendar_registry: CalendarRegistry) -> tuple[int, ...]:
    return tuple(sorted({d.zodiac_window_index for d in calendar_registry.calendar_days}))


def calendar_days_for_panel(
    calendar_registry: CalendarRegistry,
    zodiac_window_index: int,
    event_graphs: Mapping[str, tuple[BoundaryEvent, ...]],
) -> tuple[CalendarDayInstance, ...]:
    """Panel visibility from SWAS week cohabitation (projection layer)."""
    projection = build_panel_projection(
        calendar_registry,
        _zodiac_window_indices(calendar_registry),
        event_graphs,
    )
    return _days_for_panel(calendar_registry, zodiac_window_index, projection)


def panel_role_for_day(
    day: CalendarDayInstance,
    zodiac_window_index: int,
    *,
    calendar_registry: CalendarRegistry | None = None,
    event_graphs: Mapping[str, tuple[BoundaryEvent, ...]] | None = None,
) -> str | None:
    """Panel role from SWAS projection (projection layer)."""
    if calendar_registry is None or event_graphs is None:
        return None
    projection = build_panel_projection(
        calendar_registry,
        _zodiac_window_indices(calendar_registry),
        event_graphs,
    )
    return _role_for_day(day, zodiac_window_index, projection)
