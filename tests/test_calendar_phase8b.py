"""Phase 8B — Authoritative calendar day indexing tests."""

from __future__ import annotations

import inspect

import pytest

from CALENDAR.api import CalendarQueryAPI
from CALENDAR.panel_renderer import render_month_panel
from CALENDAR.indexer.calendar import (
    CALENDAR_DAY_SECONDS,
    CalendarDayInstance,
    CalendarIndexer,
    build_calendar_days,
    calendar_days_for_window,
)
from CALENDAR.specifier import DEFAULT_SPECIFICATION
from CALENDAR.indexer.dynamic import DynamicCycleIndexer
from CALENDAR.events.graphs.horizon import PRIMARY_GRAPH_CYCLES
from CALENDAR.events.graphs.storage import graphs_package_root, read_event_graph


@pytest.fixture(scope="module")
def api() -> CalendarQueryAPI:
    return CalendarQueryAPI()


@pytest.fixture(scope="module")
def registry(api):
    return api.registry


@pytest.fixture(scope="module")
def calendar_registry(api):
    return api.calendar_registry


def test_calendar_day_seconds_constant():
    assert CALENDAR_DAY_SECONDS == 86400.0


def test_calendar_day_instance_on_registry(calendar_registry):
    assert len(calendar_registry.calendar_days) > 0
    sample = calendar_registry.calendar_days[0]
    assert isinstance(sample, CalendarDayInstance)
    assert sample.day_ordinal >= 1


def test_build_calendar_days_ordinals_are_loop_indexed(registry):
    windows = registry.zodiac_windows[:3]
    days = build_calendar_days(windows, DEFAULT_SPECIFICATION)
    by_window: dict[int, list[int]] = {}
    for day in days:
        by_window.setdefault(day.zodiac_window_index, []).append(day.day_ordinal)
    for window in windows:
        ordinals = by_window[window.cycle_index]
        assert ordinals == list(range(1, len(ordinals) + 1))


def test_registry_calendar_days_strict_all_windows(calendar_registry, registry):
    """Every zodiac window: ordinals 1..N, unique, contiguous."""
    count = len(registry.zodiac_windows)
    for index in range(count):
        days = calendar_days_for_window(calendar_registry, index)
        assert days, f"window {index} has no calendar days"
        ordinals = [d.day_ordinal for d in days]
        n = len(ordinals)
        assert ordinals[0] == 1, f"window {index} first ordinal {ordinals[0]}"
        assert ordinals[-1] == n, f"window {index} last ordinal {ordinals[-1]} != {n}"
        assert ordinals == list(range(1, n + 1)), f"window {index} not sequential"
        assert all(d.day_ordinal >= 1 for d in days)
        assert all(d.zodiac_sign == registry.zodiac_windows[index].sign for d in days)


def test_month_panel_displays_all_calendar_days_once(api):
    """444/444: panel in-month cells match registry ordinals exactly."""
    count = len(api.registry.zodiac_windows)
    for index in range(count):
        panel = api.month_panel(index)
        duration = panel["window"]["duration_days"]
        registry_days = calendar_days_for_window(api.calendar_registry, index)
        assert duration == len(registry_days)

        in_month_cells = sorted(
            (
                day
                for week in panel["lunar_weeks"]
                for day in week["days"]
                if day["in_month"]
            ),
            key=lambda d: d["start_mayan_atomic_s"],
        )
        indices = [cell["day_index"] for cell in in_month_cells]
        assert len(indices) == duration, f"window {index}: {len(indices)} cells != {duration}"
        assert indices == list(range(1, duration + 1)), f"window {index}: {indices[:5]}…"


def test_panel_zero_starts_at_day_one(api):
    panel = api.month_panel(0)
    in_month = [
        day
        for week in panel["lunar_weeks"]
        for day in week["days"]
        if day["in_month"]
    ]
    ordinals = sorted(d["day_index"] for d in in_month)
    assert ordinals[0] == 1
    assert ordinals == list(range(1, panel["window"]["duration_days"] + 1))


def test_ui_canon_has_no_day_index_inference():
    import CALENDAR.panel_renderer.renderer as canon_renderer

    source = inspect.getsource(canon_renderer)
    forbidden = ("_month_day_index", "// SECONDS_PER_DAY", "max(1,")
    for token in forbidden:
        assert token not in source, f"UI canon still contains {token!r}"


def test_day_index_matches_registry_ordinal(api):
    panel = api.month_panel(42)
    registry_by_start = {
        d.start_mayan_atomic_s: d.day_ordinal
        for d in calendar_days_for_window(api.calendar_registry, 42)
    }
    for week in panel["lunar_weeks"]:
        for cell in week["days"]:
            if not cell["in_month"]:
                continue
            assert cell["day_index"] == registry_by_start[cell["start_mayan_atomic_s"]]


def test_lunar_week_rows_respect_natural_width(api):
    for index in range(len(api.registry.zodiac_windows)):
        panel = api.month_panel(index)
        for week in panel["lunar_weeks"]:
            assert week["week_length"] == len(week["days"])
            positions = [day["lunar_week_day_index"] for day in week["days"]]
            assert positions == list(range(1, len(positions) + 1))


def test_indexer_builds_calendar_days_from_graphs():
    base = graphs_package_root()
    graphs = {cid: read_event_graph(cid, base=base) for cid in PRIMARY_GRAPH_CYCLES}
    dynamic = DynamicCycleIndexer().index(graphs)
    calendar = CalendarIndexer().index(dynamic, graphs)
    assert len(calendar.calendar_days) > len(dynamic.zodiac_windows)
    total_from_dynamic_windows = sum(
        len(calendar_days_for_window(calendar, i))
        for i in range(len(dynamic.zodiac_windows))
    )
    # Phase 11.3 may emit one trailing partial month at the event-graph horizon.
    trailing_days = len(calendar.calendar_days) - total_from_dynamic_windows
    assert 0 <= trailing_days <= 1
    assert len(calendar.calendar_days) >= total_from_dynamic_windows
