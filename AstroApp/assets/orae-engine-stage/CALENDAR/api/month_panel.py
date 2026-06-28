"""
Single UI month panel gate — panel_renderer → metadata enrichment only.

There is no alternate rendering path. Layout is produced exclusively by
`CALENDAR.panel_renderer.renderer.render_month_panel`.
"""

from __future__ import annotations

from typing import Any

from CALENDAR.panel_renderer.renderer import render_month_panel
from CALENDAR.api.panel_enrichment import enrich_month_panel
from CALENDAR.events.resolver.event_definition import BoundaryEvent
from CALENDAR.indexer.calendar.instances import CalendarRegistry
from CALENDAR.indexer.dynamic.instances import DynamicCycleRegistry


def build_month_panel(
    dynamic_registry: DynamicCycleRegistry,
    calendar_registry: CalendarRegistry,
    event_graphs: dict[str, tuple[BoundaryEvent, ...]],
    zodiac_window_index: int,
    *,
    swas_model=None,
    panel_projection=None,
    ecl_model=None,
    zodiac_window_indices: tuple[int, ...] | None = None,
) -> dict[str, Any]:
    """Canon renderer → enrichment. Single path only."""
    if zodiac_window_index < 0 or zodiac_window_index >= len(dynamic_registry.zodiac_windows):
        raise IndexError(f"zodiac_window_index out of range: {zodiac_window_index}")

    base = render_month_panel(
        calendar_registry,
        zodiac_window_index,
        event_graphs,
        swas_model=swas_model,
        panel_projection=panel_projection,
        ecl_model=ecl_model,
        zodiac_window_indices=zodiac_window_indices,
    )
    return enrich_month_panel(base, dynamic_registry, calendar_registry)
