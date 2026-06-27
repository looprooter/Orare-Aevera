"""Phase 11.11 — fixed 9-column UI grid stabilization (presentation layer only)."""

from __future__ import annotations

from pathlib import Path

import pytest

from CALENDAR.api import CalendarQueryAPI
from CALENDAR.indexer.calendar.validation import assert_indexer_has_no_projection_fields
from CALENDAR.projection.month_projection import build_month_projection
from CALENDAR_UI_GRID_ADAPTER import UI_GRID_COLUMNS, build_fixed_month_grid
from CALENDAR.panel_renderer.layout_invariants import assert_fixed_nine_column_grid
from CALENDAR.panel_renderer import render_month_panel

_PROJECTION_ROOT = Path(__file__).resolve().parents[1] / "CALENDAR" / "projection"


@pytest.fixture(scope="module")
def api() -> CalendarQueryAPI:
    return CalendarQueryAPI()


@pytest.fixture(scope="module")
def calendar(api: CalendarQueryAPI):
    return api.calendar_registry


def test_synthesizer_does_not_emit_panel_width(calendar, api):
    proj = build_month_projection(calendar, 0, api.cache.event_graphs)
    assert not hasattr(proj, "panel_width")
    assert not hasattr(proj, "column_labels")
    assert proj.swas_model is not None
    for row in proj.rows:
        assert row.week_length >= 1


def test_fixed_grid_shape_n_weeks_by_nine_columns(calendar, api):
    proj = build_month_projection(calendar, 42, api.cache.event_graphs)
    grid = build_fixed_month_grid(proj)
    assert grid.grid_columns == UI_GRID_COLUMNS
    assert len(grid.column_labels) == UI_GRID_COLUMNS
    assert len(grid.rows) == len(proj.rows)
    for fixed, truth in zip(grid.rows, proj.rows):
        assert len(fixed.slots) == UI_GRID_COLUMNS
        assert fixed.truth_week_length == truth.week_length
        occupied = [s for s in fixed.slots if s is not None]
        assert len(occupied) == min(truth.week_length, UI_GRID_COLUMNS)
        swas_positions = list(truth.day_positions)
        assert len(occupied) == len([p for p in swas_positions if p <= UI_GRID_COLUMNS])


def test_si_day_ordering_preserved(calendar, api):
    for idx in (0, 10, 42):
        proj = build_month_projection(calendar, idx, api.cache.event_graphs)
        grid = build_fixed_month_grid(proj)
        for fixed, truth in zip(grid.rows, proj.rows):
            truth_ordinals = [d.day_ordinal for d in truth.days]
            grid_ordinals = [s.day_ordinal for s in fixed.slots if s is not None]
            assert grid_ordinals == truth_ordinals[: len(grid_ordinals)]


def test_ui_month_panel_always_nine_columns(api: CalendarQueryAPI):
    for idx in range(min(30, len(api.registry.zodiac_windows))):
        panel = api.month_panel(idx)
        assert_fixed_nine_column_grid(panel)
        assert panel["grid_columns"] == UI_GRID_COLUMNS
        assert panel["panel_width"] == UI_GRID_COLUMNS
        for week in panel["lunar_weeks"]:
            assert week["week_length"] == UI_GRID_COLUMNS
            assert len(week["days"]) == UI_GRID_COLUMNS


def test_shorter_weeks_have_padding_cells(api: CalendarQueryAPI):
    found_padded = False
    for idx in range(len(api.registry.zodiac_windows)):
        panel = api.month_panel(idx)
        for week in panel["lunar_weeks"]:
            padding = [d for d in week["days"] if d.get("is_padding")]
            occupied = [d for d in week["days"] if not d.get("is_padding")]
            if padding:
                found_padded = True
                assert len(occupied) + len(padding) == UI_GRID_COLUMNS
                assert len(occupied) < UI_GRID_COLUMNS
            if found_padded:
                break
        if found_padded:
            break
    assert found_padded, "expected at least one week shorter than 9 with padding cells"


def test_indexer_truth_unchanged(calendar):
    assert_indexer_has_no_projection_fields(calendar)


def test_synthesizer_has_no_compute_panel_width():
    text = (_PROJECTION_ROOT / "month_projection.py").read_text(encoding="utf-8")
    assert "compute_panel_width" not in text
    assert "panel_width" not in text


def test_render_month_panel_matches_adapter(api):
    panel = render_month_panel(api.calendar_registry, 10, api.cache.event_graphs)
    assert_fixed_nine_column_grid(panel)
