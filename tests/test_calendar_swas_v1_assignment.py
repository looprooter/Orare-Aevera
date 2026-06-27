"""SWAS v1 — synthesizer nearest-anchor week assignment reference."""

from __future__ import annotations

from pathlib import Path

import pytest

from CALENDAR.api import CalendarQueryAPI
from CALENDAR.swas_reconciler.lunar_week_assignment import (
    assign_si_days_nearest_anchor,
    nearest_phase_anchor,
    phase_anchors_from_event_graphs,
    reconstruct_assignment_from_geometry,
    si_day_center,
)
from CALENDAR.swas_reconciler.week_builder import _build_swas_v1_week_model

_SWAS_ROOT = Path(__file__).resolve().parents[1] / "CALENDAR" / "swas_reconciler"


@pytest.fixture(scope="module")
def api() -> CalendarQueryAPI:
    return CalendarQueryAPI()


@pytest.fixture(scope="module")
def calendar(api: CalendarQueryAPI):
    return api.calendar_registry


@pytest.fixture(scope="module")
def event_graphs(api: CalendarQueryAPI):
    return api.cache.event_graphs


@pytest.fixture(scope="module")
def swas_model(calendar, event_graphs):
    return _build_swas_v1_week_model(calendar.calendar_days, event_graphs)


def test_every_si_day_assigned_exactly_once(swas_model, calendar):
    keys = {(d.zodiac_window_index, d.day_ordinal) for d in calendar.calendar_days}
    assert len(swas_model.assignments) == len(keys)
    assert set(swas_model.assignments.keys()) == keys
    assert len(swas_model.day_to_week_id) == len(keys)
    assert len(swas_model.day_positions) == len(keys)


def test_nearest_anchor_assignment_rule(swas_model, calendar, event_graphs):
    anchors = phase_anchors_from_event_graphs(event_graphs)
    for day in calendar.calendar_days:
        key = (day.zodiac_window_index, day.day_ordinal)
        assigned = swas_model.assignments[key].anchor
        expected = reconstruct_assignment_from_geometry(day, anchors)
        assert assigned.anchor_id == expected.anchor_id


def test_deterministic_rerun(calendar, event_graphs):
    first = _build_swas_v1_week_model(calendar.calendar_days, event_graphs)
    second = _build_swas_v1_week_model(calendar.calendar_days, event_graphs)
    assert first.day_to_week_id == second.day_to_week_id
    assert first.day_positions == second.day_positions
    assert [w.length for w in first.weeks] == [w.length for w in second.weeks]


def test_no_double_assignment_in_weeks(swas_model):
    seen: set[tuple[int, int]] = set()
    for week in swas_model.weeks:
        for day in week.si_day_members:
            key = (day.zodiac_window_index, day.day_ordinal)
            assert key not in seen
            seen.add(key)
    assert len(seen) == swas_model.diagnostics.total_si_days


def test_reconstruct_from_midpoint_and_anchors_only(calendar, event_graphs):
    anchors = phase_anchors_from_event_graphs(event_graphs)
    assignments, _ = assign_si_days_nearest_anchor(calendar.calendar_days, event_graphs)
    for day in calendar.calendar_days:
        center = si_day_center(day)
        anchor, dist, _ = nearest_phase_anchor(center, anchors)
        key = (day.zodiac_window_index, day.day_ordinal)
        assert assignments[key].anchor.anchor_id == anchor.anchor_id
        assert abs(assignments[key].distance_s - dist) < 1e-9


def test_diagnostics_histogram(swas_model):
    hist = swas_model.diagnostics.week_length_histogram
    assert sum(hist.values()) == len(swas_model.weeks)
    assert swas_model.diagnostics.total_si_days > 0
    assert len(swas_model.diagnostics.assignment_distances_s) == swas_model.diagnostics.total_si_days


def test_no_forbidden_synthesizer_patterns():
    text = "\n".join(
        (_SWAS_ROOT / name).read_text(encoding="utf-8")
        for name in ("lunar_week_assignment.py", "week_builder.py")
    ).lower()
    forbidden = (
        "max_cols",
        "compute_panel_width",
        "next_anchor",
        "accumulate until",
        "display_row_chunks",
        "lunar_week_columns",
    )
    for token in forbidden:
        assert token not in text, f"forbidden token {token!r} in SWAS sources"


def test_swas_reduces_extreme_week_artifacts_vs_indexer(calendar, swas_model):
    """SWAS should not reproduce indexer 6/9-day accumulation artifacts at same rate."""
    from collections import defaultdict

    indexer_by_week: dict[int, int] = defaultdict(int)
    for day in calendar.calendar_days:
        if day.lunar_week_index >= 0:
            indexer_by_week[day.lunar_week_index] += 1
    indexer_six = sum(1 for c in indexer_by_week.values() if c == 6)
    indexer_nine = sum(1 for c in indexer_by_week.values() if c == 9)
    swas_hist = swas_model.diagnostics.week_length_histogram
    swas_six = swas_hist.get(6, 0)
    swas_nine = swas_hist.get(9, 0)
    assert swas_six + swas_nine < indexer_six + indexer_nine
