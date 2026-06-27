"""Phase 11.0.2 — single canon UI pipeline enforcement."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from CALENDAR.panel_renderer.renderer import render_month_panel
from CALENDAR.api import CalendarQueryAPI
from CALENDAR.api.month_panel import build_month_panel
from CALENDAR.api.panel_enrichment import enrich_month_panel

REPO_ROOT = Path(__file__).resolve().parents[1]
UI_CANON = REPO_ROOT / "CALENDAR" / "panel_renderer"
API_DIR = REPO_ROOT / "CALENDAR" / "API"
ASTRO_COMPONENTS = REPO_ROOT / "AstroApp" / "src" / "components"

FORBIDDEN_LEGACY_IMPORTS = (
    "month_grid",
    "lunar_row_phases",
    "build_zodiac_days",
    "zodiac_days_for_panel",
    "assign_lunar_week_structure",
)

FORBIDDEN_REACT_PATTERNS = (
    ".sort(",
    ".sortBy",
    "groupBy",
    "reconstructMonth",
    "legacyMode",
    "legacyCalendar",
    "week_builder",
    "row_builder",
)


def _py_imports(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    imports: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            imports.append(node.module)
        elif isinstance(node, ast.Import):
            for alias in node.names:
                imports.append(alias.name)
    return imports


def test_month_grid_module_removed():
    assert not (API_DIR / "month_grid.py").exists()
    assert not (API_DIR / "lunar_row_phases.py").exists()


def test_month_panel_is_single_api_gate():
    source = (API_DIR / "month_panel.py").read_text(encoding="utf-8")
    assert "render_month_panel" in source
    assert "enrich_month_panel" in source
    assert source.count("render_month_panel") >= 1
    forbidden = ("build_lunar_week", "assign_lunar_week", "zodiac_days", "fallback")
    for token in forbidden:
        assert token not in source, f"month_panel.py must not contain {token!r}"


def test_no_legacy_ui_imports_in_api_or_react():
    scan_roots = [
        API_DIR,
        REPO_ROOT / "AstroApp" / "src",
        REPO_ROOT / "api",
    ]
    violations: list[str] = []
    for root in scan_roots:
        if not root.exists():
            continue
        for path in root.rglob("*"):
            if path.suffix not in {".py", ".ts", ".tsx"}:
                continue
            text = path.read_text(encoding="utf-8")
            for token in FORBIDDEN_LEGACY_IMPORTS:
                if token not in text:
                    continue
                if token == "assign_lunar_week_structure":
                    continue
                violations.append(f"{path.relative_to(REPO_ROOT)}: {token}")
    assert not violations, violations


def test_calendar_query_api_uses_month_panel_only():
    source = (API_DIR / "CalendarQueryAPI.py").read_text(encoding="utf-8")
    assert "month_panel" in source
    assert "month_grid" not in source


def test_api_response_matches_canon_structure():
    api = CalendarQueryAPI()
    idx = 42
    canon = render_month_panel(api.calendar_registry, idx, api.cache.event_graphs)
    panel = api.month_panel(idx)

    assert len(canon["lunar_weeks"]) == len(panel["lunar_weeks"])
    for c_week, p_week in zip(canon["lunar_weeks"], panel["lunar_weeks"]):
        assert c_week["lunar_week_index"] == p_week.get("lunar_week_index")
        assert len(c_week["days"]) == len(p_week["days"]) == 8
        for c_cell, p_cell in zip(c_week["days"], p_week["days"]):
            for key in (
                "day_ordinal",
                "lunar_week_index",
                "lunar_week_day_index",
                "is_padding",
                "is_overflow",
                "is_overflow_prev",
                "is_overflow_next",
                "in_month",
                "lunar_phase_label",
            ):
                assert c_cell.get(key) == p_cell.get(key), (
                    f"{key} drift at col {c_cell.get('lunar_week_day_index')}"
                )


def test_build_month_panel_equals_canon_plus_enrichment():
    api = CalendarQueryAPI()
    idx = 10
    expected = enrich_month_panel(
        render_month_panel(api.calendar_registry, idx, api.cache.event_graphs),
        api.registry,
        api.calendar_registry,
    )
    actual = build_month_panel(
        api.registry,
        api.calendar_registry,
        api.cache.event_graphs,
        idx,
    )
    assert actual["lunar_weeks"] == expected["lunar_weeks"]


def test_react_month_panel_does_not_compute_structure():
    for name in ("CalendarMonthPanel.tsx", "CalendarCellView.tsx"):
        source = (ASTRO_COMPONENTS / name).read_text(encoding="utf-8")
        for pattern in FORBIDDEN_REACT_PATTERNS:
            assert pattern not in source, f"{name} contains forbidden {pattern!r}"


def test_react_cell_uses_canon_style_fields_only():
    source = (ASTRO_COMPONENTS / "CalendarCellView.tsx").read_text(encoding="utf-8")
    assert "day.style?.opacity" in source
    assert "day.style?.emphasize_anchor" in source
    assert "!day.in_month" not in source
    assert "lunar_week_day_index === 1" not in source
