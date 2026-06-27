"""Phase 11.10 — superseded by 11.11; synthesizer truth rows remain variable-length."""

from __future__ import annotations

from pathlib import Path

import pytest

from CALENDAR.api import CalendarQueryAPI
from CALENDAR.indexer.calendar.lunar_week_builder import (
    validate_forbidden_coupling,
    validate_phase_anchored_integrity,
    week_length_histogram,
)
from CALENDAR.indexer.calendar.validation import assert_indexer_has_no_projection_fields
from CALENDAR.specifier.ALIGNMENT_SPECIFIER.alignment_rules import (
    validate_lunar_week_column_assignment,
)
from CALENDAR.projection.month_projection import build_month_projection
from CALENDAR_UI_GRID_ADAPTER import UI_GRID_COLUMNS
from CALENDAR.panel_renderer.layout_invariants import assert_fixed_nine_column_grid

_INDEXER_ROOT = Path(__file__).resolve().parents[1] / "CALENDAR" / "indexer" / "calendar"
_UI_ROOT = Path(__file__).resolve().parents[1] / "CALENDAR" / "panel_renderer"


@pytest.fixture(scope="module")
def api() -> CalendarQueryAPI:
    return CalendarQueryAPI()


@pytest.fixture(scope="module")
def calendar(api: CalendarQueryAPI):
    return api.calendar_registry


def test_indexer_has_no_grid_coupling():
    ok, hits = validate_forbidden_coupling()
    assert ok, hits
    text = (_INDEXER_ROOT / "lunar_week_builder.py").read_text(encoding="utf-8")
    scan = text.split("def validate_forbidden_coupling", 1)[0]
    assert "max_cols" not in scan
    assert "_chunk_span_length" not in scan


def test_indexer_no_projection_fields(calendar):
    assert_indexer_has_no_projection_fields(calendar)


def test_nine_day_weeks_single_row_in_truth(calendar):
    hist = week_length_histogram(calendar.calendar_days)
    assert hist.get(9, 0) == 49
    assert hist.get(2, 0) == 0


def test_month_projection_natural_week_lengths(calendar, api):
    proj = build_month_projection(calendar, 0, api.cache.event_graphs)
    assert not hasattr(proj, "panel_width")
    assert all(6 <= r.week_length <= 9 for r in proj.rows)
    assert all(r.week_length == len(r.days) for r in proj.rows)


def test_ui_renders_fixed_nine_column_grid(api: CalendarQueryAPI):
    for idx in range(min(30, len(api.registry.zodiac_windows))):
        panel = api.month_panel(idx)
        assert_fixed_nine_column_grid(panel)
        assert panel["panel_width"] == UI_GRID_COLUMNS


def test_nine_day_week_renders_nine_cells(api: CalendarQueryAPI):
    found = False
    for idx in range(len(api.registry.zodiac_windows)):
        panel = api.month_panel(idx)
        for week in panel["lunar_weeks"]:
            occupied = [c for c in week["days"] if not c.get("is_padding")]
            if len(occupied) == 9:
                found = True
                assert len(week["days"]) == 9
                positions = [c["lunar_week_day_index"] for c in week["days"]]
                assert positions == list(range(1, 10))
                break
        if found:
            break
    assert found, "expected at least one fully occupied 9-column row"


def test_alignment_allows_position_nine():
    assert validate_lunar_week_column_assignment(
        lunar_week_day_index=9,
        column_index=9,
    )


def test_ui_source_uses_fixed_grid_adapter():
    text = "\n".join(
        p.read_text(encoding="utf-8")
        for p in _UI_ROOT.rglob("*.py")
        if p.name not in ("__init__.py", "layout_invariants.py")
    )
    assert "build_fixed_month_grid" in text or "UI_GRID_COLUMNS" in text
    assert "compute_panel_width" not in text
    assert "LUNAR_WEEK_COLUMNS = 8" not in text
    assert "display_row_chunks" not in text


def test_phase_anchor_integrity_unchanged(calendar):
    from CALENDAR.indexer.calendar.anchor_map import FrozenAnchorMap, AnchorRecord

    raw = calendar.metadata.get("anchor_map", {})
    records = tuple(AnchorRecord(**r) for r in raw.get("records", []))
    frozen = FrozenAnchorMap(records=records)
    ok, violations = validate_phase_anchored_integrity(calendar.calendar_days, frozen)
    assert ok, violations[:3]
