"""Phase 10 — indexer + alignment enforcement migration."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest

from CALENDAR.api import CalendarQueryAPI
from CALENDAR.indexer.calendar import (
    CalendarDayInstance,
    CalendarIndexer,
    CalendarRegistry,
    CalendarStructureError,
    assert_no_policy_leakage,
    calendar_days_for_window,
    validate_calendar_structure,
)
from CALENDAR.specifier import DEFAULT_SPECIFICATION
from CALENDAR.specifier.ALIGNMENT_SPECIFIER import (
    CalendarAlignmentError,
    validate_alignment,
)
from CALENDAR.specifier.ALIGNMENT_SPECIFIER.enforcement import (
    validate_misaligned_example_fails,
)
from CALENDAR.indexer.dynamic import DynamicCycleIndexer
from CALENDAR.events.graphs.horizon import PRIMARY_GRAPH_CYCLES
from CALENDAR.events.graphs.storage import graphs_package_root, read_event_graph

_DYNAMIC_PKG = Path(__file__).resolve().parents[1] / "CALENDAR" / "indexer" / "dynamic"
_FORBIDDEN_KEYWORDS = frozenset({"week", "panel", "overflow", "column", "grid"})


@pytest.fixture(scope="module")
def api() -> CalendarQueryAPI:
    return CalendarQueryAPI()


@pytest.fixture(scope="module")
def calendar_registry(api):
    return api.calendar_registry


def test_dynamic_indexer_has_no_calendar_policy_keywords():
    """DYNAMIC_CYCLE_INDEXER must remain strictly astronomical."""
    for py_file in _DYNAMIC_PKG.rglob("*.py"):
        assert_no_policy_leakage(py_file)


def test_dynamic_indexer_source_has_no_forbidden_substrings():
    for py_file in _DYNAMIC_PKG.rglob("*.py"):
        text = py_file.read_text(encoding="utf-8").lower()
        for token in _FORBIDDEN_KEYWORDS:
            assert token not in text, f"{py_file.name} contains forbidden {token!r}"


def test_calendar_indexer_produces_valid_phase_interval_weeks(calendar_registry):
    for day in calendar_registry.calendar_days:
        if day.lunar_week_index < 0:
            continue
        assert day.lunar_week_day_index >= 1
        assert not day.panel_membership
        assert not day.is_overflow_prev and not day.is_overflow_next

    for index in range(50):
        days = calendar_days_for_window(calendar_registry, index)
        if not days:
            break
        ordinals = [d.day_ordinal for d in days]
        assert ordinals == list(range(1, len(ordinals) + 1))


def test_calendar_indexer_validates_against_specifiers(calendar_registry):
    validate_calendar_structure(calendar_registry, DEFAULT_SPECIFICATION)
    validate_alignment(calendar_registry, spec=DEFAULT_SPECIFICATION)


def test_misaligned_structure_fails_validation():
    validate_misaligned_example_fails()
    bad = CalendarDayInstance(
        zodiac_window_index=0,
        day_ordinal=1,
        start_mayan_atomic_s=0.0,
        end_mayan_atomic_s=86400.0,
        zodiac_sign="aries",
        lunar_week_index=0,
        lunar_week_day_index=2,
        lunar_phase_label="New Moon",
    )
    registry = CalendarRegistry(
        calendar_spec_id=DEFAULT_SPECIFICATION.spec_id,
        cosmology_version="cosmology_v1",
        legacy_calendar_model_id="calendar_v1.0",
        calendar_days=(bad,),
    )
    with pytest.raises(CalendarAlignmentError):
        validate_alignment(registry, spec=DEFAULT_SPECIFICATION)


def test_calendar_indexer_is_sole_structure_builder():
    base = graphs_package_root()
    graphs = {cid: read_event_graph(cid, base=base) for cid in PRIMARY_GRAPH_CYCLES}
    dynamic = DynamicCycleIndexer().index(graphs)
    assert not hasattr(dynamic, "calendar_days")
    assert not hasattr(dynamic, "zodiac_days")
    assert not hasattr(dynamic, "epoch_segment")

    calendar = CalendarIndexer().index(dynamic, graphs)
    assert len(calendar.calendar_days) > 0
    assert calendar.epoch_segment is not None


def test_indexer_rejects_invalid_ordinals():
    base = graphs_package_root()
    graphs = {cid: read_event_graph(cid, base=base) for cid in PRIMARY_GRAPH_CYCLES}
    dynamic = DynamicCycleIndexer().index(graphs)
    calendar = CalendarIndexer().index(dynamic, graphs)
    bad_day = replace(calendar.calendar_days[0], day_ordinal=99)
    bad_registry = replace(
        calendar,
        calendar_days=(bad_day,) + calendar.calendar_days[1:],
    )
    with pytest.raises(CalendarStructureError):
        validate_calendar_structure(bad_registry, DEFAULT_SPECIFICATION)
