"""Phase 11.0.3 — layout invariance and cosmological boundary lock."""

from __future__ import annotations

from pathlib import Path

import pytest

from CALENDAR.panel_renderer import render_month_panel
from CALENDAR.panel_renderer.layout_contract import (
    ZODIAC_ACTIVE_OPACITY,
    ZODIAC_INACTIVE_OPACITY,
)
from CALENDAR.panel_renderer.layout_invariants import (
    FORBIDDEN_NORMALIZATION_NAMES,
    assert_fixed_nine_column_grid,
    assert_no_row_length_mutation,
    assert_zodiac_opacity_semantics,
)
from CALENDAR_UI_GRID_ADAPTER import UI_GRID_COLUMNS
from CALENDAR.api import CalendarQueryAPI
from CALENDAR.api.panel_enrichment import enrich_month_panel
from CALENDAR.validation.cosmological_boundaries import (
    BOUNDARY_TOLERANCE_S,
    validate_cosmological_boundaries,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
UI_API_SCAN = (
    REPO_ROOT / "CALENDAR" / "panel_renderer",
    REPO_ROOT / "AstroApp" / "src",
    REPO_ROOT / "CALENDAR" / "API",
)


@pytest.fixture(scope="module")
def api() -> CalendarQueryAPI:
    return CalendarQueryAPI()


def test_fixed_nine_column_panel_invariant(api):
    for index in (0, 42, 100):
        panel = render_month_panel(api.calendar_registry, index, api.cache.event_graphs)
        assert_fixed_nine_column_grid(panel)
        assert panel["panel_width"] == UI_GRID_COLUMNS


def test_zodiac_opacity_only(api):
    index = 42
    panel = render_month_panel(api.calendar_registry, index, api.cache.event_graphs)
    assert_zodiac_opacity_semantics(panel, active_zodiac_window_index=index)

    for week in panel["lunar_weeks"]:
        for cell in week["days"]:
            zw = cell["zodiac_window_index"]
            op = cell["style"]["opacity"]
            if zw == index:
                assert op == ZODIAC_ACTIVE_OPACITY
            elif zw is not None:
                assert op == ZODIAC_INACTIVE_OPACITY
            assert op is not None


def test_no_row_normalization_after_enrichment(api):
    index = 10
    canon = render_month_panel(api.calendar_registry, index, api.cache.event_graphs)
    enriched = enrich_month_panel(canon, api.registry, api.calendar_registry)
    api_panel = api.month_panel(index)
    assert_no_row_length_mutation(canon, enriched)
    assert_no_row_length_mutation(canon, api_panel)


def test_forbidden_normalization_symbols_absent():
    import re

    violations: list[str] = []
    for root in UI_API_SCAN:
        for path in root.rglob("*"):
            if path.suffix not in {".py", ".ts", ".tsx"}:
                continue
            if path.name == "layout_invariants.py":
                continue
            text = path.read_text(encoding="utf-8")
            for name in FORBIDDEN_NORMALIZATION_NAMES:
                if re.search(rf"\bdef {name}\b|\bfunction {name}\b|\b{name}\s*\(", text):
                    violations.append(f"{path.relative_to(REPO_ROOT)}: {name}")
    assert not violations, violations


def test_react_does_not_mutate_row_length():
    source = (
        REPO_ROOT / "AstroApp" / "src" / "components" / "CalendarMonthPanel.tsx"
    ).read_text(encoding="utf-8")
    forbidden = (".slice(", ".filter(", ".sort(", "splice(")
    for token in forbidden:
        assert token not in source, f"CalendarMonthPanel contains {token!r}"


def test_cosmological_boundary_alignment(api):
    validate_cosmological_boundaries(
        api.registry,
        api.calendar_registry,
        api.cache.event_graphs,
    )
    assert BOUNDARY_TOLERANCE_S == 86400.0


def test_opacity_not_derived_from_in_month_in_react():
    source = (
        REPO_ROOT / "AstroApp" / "src" / "components" / "CalendarCellView.tsx"
    ).read_text(encoding="utf-8")
    assert "in_month" not in source
    assert "is_overflow" not in source
    assert "day.style?.opacity" in source
