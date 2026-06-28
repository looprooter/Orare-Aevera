"""
Calendar panel renderer — deterministic projection of CALENDAR_INDEXER output.

Phase 18D.2 ownership (panel renderer, not React UI):

  Truth (CalendarRegistry) + Projection (SWAS / panel_projection / month_projection)
    → render_month_panel → panel JSON dict

Used by:
  - CALENDAR/api/month_panel.py (live path via LivePanelProvider)
  - CALENDAR/models/artifacts/compile.py (artifact build)
"""

from __future__ import annotations

from typing import Any

from CALENDAR.indexer.calendar.instances import CalendarRegistry
from CALENDAR.panel_renderer.month_view import build_month_view


def render_month_panel(
    calendar_registry: CalendarRegistry,
    zodiac_window_index: int,
    event_graphs: dict[str, tuple[Any, ...]],
    *,
    swas_model=None,
    panel_projection=None,
    ecl_model=None,
    zodiac_window_indices: tuple[int, ...] | None = None,
) -> dict[str, Any]:
    """
    Render a month panel via SWAS month projection (cached when compiled layer supplied).
    """
    if zodiac_window_index < 0:
        raise IndexError(f"zodiac_window_index out of range: {zodiac_window_index}")

    view = build_month_view(
        calendar_registry,
        zodiac_window_index,
        event_graphs,
        swas_model=swas_model,
        panel_projection=panel_projection,
        ecl_model=ecl_model,
        zodiac_window_indices=zodiac_window_indices,
    )
    return view.to_dict()
