"""Phase 11 — UI canon layer (read-only reality renderer)."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from CALENDAR.panel_renderer import render_month_panel
from CALENDAR.panel_renderer.layout_invariants import (
    assert_fixed_nine_column_grid,
    assert_zodiac_opacity_semantics,
)
from CALENDAR_UI_GRID_ADAPTER import UI_GRID_COLUMNS
from CALENDAR.api import CalendarQueryAPI
from CALENDAR.api.panel_enrichment import enrich_month_panel

_UI_PKG = Path(__file__).resolve().parents[1] / "CALENDAR" / "panel_renderer"

_FORBIDDEN_IMPORT_PREFIXES = (
    "CALENDAR.specifier",
    "CALENDAR.indexer.dynamic",
    "CALENDAR.events.graphs",
    "CALENDAR.events.resolver",
)

_FORBIDDEN_TOKENS = (
    "86400",
    "phase_label_at",
    "illumination_label",
    "calendar_solar_year_index_at",
    "zodiac_window_index_at",
    "midpoint",
    "SIGN_NAMES",
)


@pytest.fixture(scope="module")
def api() -> CalendarQueryAPI:
    return CalendarQueryAPI()


@pytest.fixture(scope="module")
def calendar_registry(api):
    return api.calendar_registry


def test_ui_canon_modules_have_no_forbidden_imports():
    for path in _UI_PKG.rglob("*.py"):
        if path.name == "__init__.py":
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module:
                for prefix in _FORBIDDEN_IMPORT_PREFIXES:
                    assert not node.module.startswith(prefix), (
                        f"{path.name} imports forbidden {node.module}"
                    )


def test_ui_canon_source_has_no_forbidden_tokens():
    for path in _UI_PKG.rglob("*.py"):
        text = path.read_text(encoding="utf-8")
        for token in _FORBIDDEN_TOKENS:
            assert token not in text, f"{path.name} contains forbidden {token!r}"


def test_fixed_nine_column_rows(api):
    panel = render_month_panel(api.calendar_registry, 0, api.cache.event_graphs)
    assert_fixed_nine_column_grid(panel)
    assert panel["panel_width"] == UI_GRID_COLUMNS
    for week in panel["lunar_weeks"]:
        assert week["week_length"] == UI_GRID_COLUMNS
        assert len(week["days"]) == UI_GRID_COLUMNS


def test_row_grouping_by_swas_week_id(api):
    panel = render_month_panel(api.calendar_registry, 42, api.cache.event_graphs)
    for week in panel["lunar_weeks"]:
        assert week["lunar_week_index"] is not None
        occupied = [d for d in week["days"] if not d.get("is_padding")]
        assert len(occupied) >= 1


def test_zodiac_opacity_semantics(api):
    panel = render_month_panel(api.calendar_registry, 10, api.cache.event_graphs)
    assert_zodiac_opacity_semantics(panel, active_zodiac_window_index=10)


def test_anchor_column_emphasized(api):
    panel = render_month_panel(api.calendar_registry, 10, api.cache.event_graphs)
    for week in panel["lunar_weeks"]:
        for cell in week["days"]:
            if cell["lunar_week_day_index"] == 1:
                assert cell["style"]["emphasize_anchor"] is True


def test_canon_matches_enriched_api_grid(api):
    """Enrichment must not alter row/column structure."""
    raw = render_month_panel(api.calendar_registry, 42, api.cache.event_graphs)
    enriched = enrich_month_panel(
        raw,
        api.registry,
        api.calendar_registry,
    )
    assert len(raw["lunar_weeks"]) == len(enriched["lunar_weeks"])
    for raw_week, enriched_week in zip(raw["lunar_weeks"], enriched["lunar_weeks"]):
        assert raw_week["lunar_week_index"] == enriched_week["lunar_week_index"]
        for raw_cell, enriched_cell in zip(raw_week["days"], enriched_week["days"]):
            assert raw_cell["lunar_week_day_index"] == enriched_cell["lunar_week_day_index"]
            assert raw_cell["day_ordinal"] == enriched_cell["day_ordinal"]


def test_api_month_panel_uses_ui_canon(api):
    panel = api.month_panel(42)
    raw = render_month_panel(api.calendar_registry, 42, api.cache.event_graphs)
    assert len(panel["lunar_weeks"]) == len(raw["lunar_weeks"])
