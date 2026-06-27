"""Phase 11.5 — phase-interval lunar week stabilization (superseded by 11.9 truth layer)."""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path

import pytest

from CALENDAR.indexer.calendar import CalendarIndexer
from CALENDAR.indexer.calendar.lunar_week_builder import week_length_histogram
from CALENDAR.events.graphs.horizon import PRIMARY_GRAPH_CYCLES
from CALENDAR.events.graphs.storage import graphs_package_root, read_event_graph

_INDEXER_ROOT = Path(__file__).resolve().parents[1] / "CALENDAR" / "indexer" / "calendar"


@pytest.fixture(scope="module")
def calendar():
    base = graphs_package_root()
    graphs = {cid: read_event_graph(cid, base=base) for cid in PRIMARY_GRAPH_CYCLES}
    from CALENDAR.indexer.dynamic import DynamicCycleIndexer

    dynamic = DynamicCycleIndexer().index(graphs)
    return CalendarIndexer().index(dynamic, graphs)


def test_indexer_v6_truth_layer(calendar):
    assert calendar.metadata.get("indexer") == CalendarIndexer.INDEXER_ID
    assert "truth_layer" in calendar.metadata["indexer"]


def test_no_single_day_lunar_weeks(calendar):
    hist = week_length_histogram(calendar.calendar_days)
    assert hist.get(1, 0) == 0


def test_no_display_lattice_continuation_weeks(calendar):
    hist = week_length_histogram(calendar.calendar_days)
    assert hist.get(2, 0) == 0


def test_week_lengths_natural_distribution(calendar):
    hist = week_length_histogram(calendar.calendar_days)
    core = sum(hist.get(n, 0) for n in (6, 7, 8, 9))
    total = sum(hist.values())
    assert core / total >= 0.95


def test_all_days_assigned_to_weeks(calendar):
    unassigned = [
        d
        for d in calendar.calendar_days
        if d.lunar_week_index < 0 or d.lunar_week_day_index <= 0
    ]
    assert unassigned == []


def test_si_days_contiguous_within_weeks(calendar):
    by_week: dict[int, list] = defaultdict(list)
    for day in calendar.calendar_days:
        if day.lunar_week_index >= 0:
            by_week[day.lunar_week_index].append(day)
    for days in by_week.values():
        ordered = sorted(days, key=lambda d: d.start_mayan_atomic_s)
        for i in range(1, len(ordered)):
            prev_end = ordered[i - 1].end_mayan_atomic_s
            assert abs(ordered[i].start_mayan_atomic_s - prev_end) < 1e-3


def test_no_duplicate_position_per_week(calendar):
    by_week: dict[int, set[int]] = defaultdict(set)
    for day in calendar.calendar_days:
        if day.lunar_week_index >= 0:
            pos = day.lunar_week_day_index
            assert pos not in by_week[day.lunar_week_index], (
                f"week {day.lunar_week_index} duplicate position {pos}"
            )
            by_week[day.lunar_week_index].add(pos)


def test_lunar_week_builder_module_exists():
    assert (_INDEXER_ROOT / "lunar_week_builder.py").is_file()
