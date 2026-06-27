"""Phase 8D — UI canon is the sole layout source; React is presentation-only."""

from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

from CALENDAR.api import CalendarQueryAPI
from CALENDAR.specifier import (
    LUNAR_WEEK_ANCHOR_PHASES,
    illumination_label_for_column,
)

_MONTH_GRID_PATH = (
    Path(__file__).resolve().parents[1] / "CALENDAR" / "panel_renderer"
)


@pytest.fixture(scope="module")
def api() -> CalendarQueryAPI:
    return CalendarQueryAPI()


def _ui_canon_sources() -> str:
    return "\n".join(
        path.read_text(encoding="utf-8")
        for path in _MONTH_GRID_PATH.rglob("*.py")
        if path.name != "__init__.py"
    )


def test_ui_canon_forbidden_patterns():
    source = _ui_canon_sources()
    forbidden = [
        (r"\b86400\b", "86400 day arithmetic"),
        (r"window_start", "window_start layout inference"),
        (r"\*\s*0\.5", "midpoint arithmetic"),
        (r"midpoint", "midpoint logic"),
        (r"phase_label_at", "phase inference in UI layer"),
        (r"lunar_row_phases", "lunar_row_phases import in UI layer"),
        (r"_chunk_days", "row chunking / splitting"),
        (r"_split_", "interval splitting"),
        (r"group.*phase", "phase-based grouping"),
        (r"graph_lookup_snapshot", "graph lookup in renderer"),
    ]
    violations = [msg for pattern, msg in forbidden if re.search(pattern, source)]
    assert not violations, f"calendar_ui_v1 contains forbidden logic: {violations}"


def test_ui_canon_no_date_arithmetic_in_ast():
    for path in _MONTH_GRID_PATH.rglob("*.py"):
        if path.name == "__init__.py":
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
                if isinstance(node.left, ast.Constant) and node.left.value == 86400:
                    pytest.fail(f"{path.name} must not divide by 86400")
                if isinstance(node.right, ast.Constant) and node.right.value == 86400:
                    pytest.fail(f"{path.name} must not use 86400 division")


def test_fixed_nine_column_display_rows(api):
    for index in range(min(20, len(api.registry.zodiac_windows))):
        panel = api.month_panel(index)
        assert panel["panel_width"] == 9
        for week in panel["lunar_weeks"]:
            assert week["week_length"] == 9
            assert len(week["days"]) == 9


def test_cells_sourced_from_indexer_fields(api):
    """Non-padding cells expose indexer lunar_week_* and day_ordinal only."""
    for index in range(min(50, len(api.registry.zodiac_windows))):
        panel = api.month_panel(index)
        for week in panel["lunar_weeks"]:
            for cell in week["days"]:
                if cell.get("is_padding") or cell["day_ordinal"] is None:
                    continue
                key = (cell["zodiac_window_index"], cell["day_ordinal"])
                registry_day = next(
                    d
                    for d in api.calendar_registry.calendar_days
                    if (d.zodiac_window_index, d.day_ordinal) == key
                )
                assert cell["day_ordinal"] == registry_day.day_ordinal
                assert cell["day_index"] == registry_day.day_ordinal
                assert cell["lunar_week_index"] == registry_day.lunar_week_index
                assert cell["lunar_week_day_index"] == registry_day.lunar_week_day_index
                assert cell["lunar_phase_label"] == registry_day.lunar_phase_label


def test_no_duplicate_ordinals_in_panel(api):
    for index in range(len(api.registry.zodiac_windows)):
        panel = api.month_panel(index)
        in_month_keys: list[tuple[int, int]] = []
        for week in panel["lunar_weeks"]:
            for cell in week["days"]:
                if cell.get("in_month") and not cell.get("is_padding"):
                    in_month_keys.append((cell["zodiac_window_index"], cell["day_ordinal"]))
        assert len(in_month_keys) == len(set(in_month_keys))


def test_in_month_ordinal_coverage(api):
    for index in range(len(api.registry.zodiac_windows)):
        panel = api.month_panel(index)
        duration = panel["window"]["duration_days"]
        in_month = sorted(
            (
                cell
                for week in panel["lunar_weeks"]
                for cell in week["days"]
                if cell.get("in_month") and not cell.get("is_padding")
            ),
            key=lambda c: c["start_mayan_atomic_s"],
        )
        ordinals = [cell["day_ordinal"] for cell in in_month]
        assert ordinals == list(range(1, duration + 1)), f"window {index}"


def test_overflow_days_remain_in_rows(api):
    found = False
    for index in range(1, len(api.registry.zodiac_windows)):
        panel = api.month_panel(index)
        overflow = [
            cell
            for week in panel["lunar_weeks"]
            for cell in week["days"]
            if cell.get("is_overflow")
        ]
        if overflow:
            found = True
            assert all(cell["start_mayan_atomic_s"] is not None for cell in overflow)
            break
    assert found, "expected at least one panel with overflow cells"


def test_lunar_phase_label_only_in_cells(api):
    for index in range(len(api.registry.zodiac_windows)):
        panel = api.month_panel(index)
        for week in panel["lunar_weeks"]:
            assert "row_phase" not in week
            for cell in week["days"]:
                if cell.get("is_padding"):
                    continue
                col = cell["lunar_week_day_index"]
                label = cell.get("lunar_phase_label")
                if col == 1 and label is not None:
                    assert label in LUNAR_WEEK_ANCHOR_PHASES or label is None
                elif col is not None and col > 1 and label is not None:
                    assert label not in LUNAR_WEEK_ANCHOR_PHASES


def test_indexer_lunar_week_positions_are_positive(api):
    for day in api.calendar_registry.calendar_days:
        if day.lunar_week_index < 0:
            continue
        assert day.lunar_week_day_index >= 1


def test_illumination_mapping_unit():
    assert illumination_label_for_column("New Moon", 1) == "New Moon"
    assert illumination_label_for_column("New Moon", 2) == "Waxing Crescent"
    assert illumination_label_for_column("Full Moon", 3) == "Waning Gibbous"
