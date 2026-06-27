"""Fixed 9-column layout invariants — assert only, no mutation."""

from __future__ import annotations

from typing import Any

from CALENDAR.panel_renderer.layout_contract import (
    ZODIAC_ACTIVE_OPACITY,
    ZODIAC_INACTIVE_OPACITY,
    zodiac_emphasis_opacity,
)
from CALENDAR_UI_GRID_ADAPTER import UI_GRID_COLUMNS


class LayoutInvariantError(AssertionError):
    """Raised when UI canon output violates the fixed 9-column layout contract."""


FORBIDDEN_NORMALIZATION_NAMES = frozenset(
    {
        "padRow",
        "normalizeWeek",
        "fillMissingDays",
        "compressRows",
        "fitToGrid",
        "reflowWeek",
        "equalizeColumns",
        "display_row_chunks",
        "compute_panel_width",
    }
)


def assert_fixed_nine_column_grid(panel: dict[str, Any]) -> None:
    """Every row is exactly 9 columns; SI-day ordering preserved in occupied slots."""
    weeks = panel.get("lunar_weeks", [])
    if not weeks:
        raise LayoutInvariantError("panel has no lunar_weeks rows")

    grid_columns = panel.get("grid_columns") or panel.get("panel_width")
    if grid_columns != UI_GRID_COLUMNS:
        raise LayoutInvariantError(
            f"grid_columns must be {UI_GRID_COLUMNS}, got {grid_columns}"
        )

    column_labels = panel.get("column_labels", [])
    if len(column_labels) != UI_GRID_COLUMNS:
        raise LayoutInvariantError(
            f"expected {UI_GRID_COLUMNS} column labels, got {len(column_labels)}"
        )

    for row_idx, week in enumerate(weeks):
        days = week.get("days", [])
        if len(days) != UI_GRID_COLUMNS:
            raise LayoutInvariantError(
                f"row {row_idx}: expected {UI_GRID_COLUMNS} cells, got {len(days)}"
            )
        if week.get("week_length") != UI_GRID_COLUMNS:
            raise LayoutInvariantError(
                f"row {row_idx}: week_length must be {UI_GRID_COLUMNS}"
            )
        slot_labels = [d.get("lunar_week_day_index") for d in days]
        if slot_labels != list(range(1, UI_GRID_COLUMNS + 1)):
            raise LayoutInvariantError(
                f"row {row_idx}: slot labels not 1..{UI_GRID_COLUMNS}: {slot_labels}"
            )
        occupied = [d for d in days if not d.get("is_padding")]
        positions = [d.get("lunar_week_day_index") for d in occupied]
        if positions != sorted(positions):
            raise LayoutInvariantError(f"row {row_idx}: SI-days not in position order")


def assert_zodiac_opacity_semantics(
    panel: dict[str, Any],
    *,
    active_zodiac_window_index: int | None = None,
) -> None:
    """Opacity depends ONLY on zodiac_window_index vs active panel."""
    active = (
        active_zodiac_window_index
        if active_zodiac_window_index is not None
        else panel.get("zodiac_window_index")
    )
    if active is None:
        raise LayoutInvariantError("active zodiac_window_index required")

    for row_idx, week in enumerate(panel.get("lunar_weeks", [])):
        for col_idx, cell in enumerate(week.get("days", []), start=1):
            if cell.get("is_padding"):
                continue
            expected = zodiac_emphasis_opacity(cell.get("zodiac_window_index"), active)
            actual = cell.get("style", {}).get("opacity")
            if actual is None:
                raise LayoutInvariantError(
                    f"row {row_idx} col {col_idx}: missing style.opacity"
                )
            if abs(actual - expected) > 1e-9:
                raise LayoutInvariantError(
                    f"row {row_idx} col {col_idx}: opacity {actual} != "
                    f"expected {expected} (zodiac={cell.get('zodiac_window_index')}, "
                    f"active={active})"
                )
            zw = cell.get("zodiac_window_index")
            if zw == active and actual != ZODIAC_ACTIVE_OPACITY:
                raise LayoutInvariantError(
                    f"row {row_idx} col {col_idx}: in-panel zodiac must be opacity 1.0"
                )
            if zw is not None and zw != active and actual != ZODIAC_INACTIVE_OPACITY:
                raise LayoutInvariantError(
                    f"row {row_idx} col {col_idx}: out-of-panel zodiac must be opacity 0.35"
                )


def assert_no_row_length_mutation(
    canon_panel: dict[str, Any],
    downstream_panel: dict[str, Any],
) -> None:
    """Downstream layer must not change row/column counts."""
    assert_fixed_nine_column_grid(canon_panel)
    assert_fixed_nine_column_grid(downstream_panel)

    c_weeks = canon_panel.get("lunar_weeks", [])
    d_weeks = downstream_panel.get("lunar_weeks", [])
    if len(c_weeks) != len(d_weeks):
        raise LayoutInvariantError(
            f"row count changed: canon={len(c_weeks)} downstream={len(d_weeks)}"
        )
    for i, (c_row, d_row) in enumerate(zip(c_weeks, d_weeks)):
        if len(c_row.get("days", [])) != len(d_row.get("days", [])):
            raise LayoutInvariantError(f"row {i}: cell count mutated after canon")


assert_variable_width_panel = assert_fixed_nine_column_grid
assert_fixed_eight_column_grid = assert_fixed_nine_column_grid
