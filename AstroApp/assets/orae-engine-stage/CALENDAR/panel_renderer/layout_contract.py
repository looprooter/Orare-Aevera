"""Layout and opacity constants — fixed 9-column UI frame (presentation only)."""

from __future__ import annotations

from CALENDAR_UI_GRID_ADAPTER import COLUMN_LABELS, UI_GRID_COLUMNS

__all__ = [
    "UI_GRID_COLUMNS",
    "COLUMN_LABELS",
    "ZODIAC_ACTIVE_OPACITY",
    "ZODIAC_INACTIVE_OPACITY",
    "zodiac_emphasis_opacity",
]

ZODIAC_ACTIVE_OPACITY = 1.0
ZODIAC_INACTIVE_OPACITY = 0.35


def zodiac_emphasis_opacity(
    zodiac_window_index: int | None,
    active_zodiac_window_index: int,
) -> float:
    """Opacity from zodiac_window_index vs active panel only."""
    if zodiac_window_index is None:
        return ZODIAC_INACTIVE_OPACITY
    if zodiac_window_index == active_zodiac_window_index:
        return ZODIAC_ACTIVE_OPACITY
    return ZODIAC_INACTIVE_OPACITY
