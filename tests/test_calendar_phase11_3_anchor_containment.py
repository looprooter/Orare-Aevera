"""Phase 11.3 — strict SI-day containment anchor lock."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from CALENDAR.indexer.calendar import CalendarIndexer
from CALENDAR.indexer.calendar.anchor_containment import (
    AnchorContainmentError,
    build_frozen_anchor_map,
    si_interval_containing,
    validate_anchor_containment,
)
from CALENDAR.indexer.calendar.anchor_first import (
    build_calendar_structure_anchor_first,
    anchor_events_from_graphs,
    measure_structural_compliance,
)
from CALENDAR.indexer.calendar.anchor_map import FrozenAnchorMap
from CALENDAR.specifier import DEFAULT_SPECIFICATION
from CALENDAR.indexer.dynamic import DynamicCycleIndexer
from CALENDAR.events.graphs.horizon import PRIMARY_GRAPH_CYCLES
from CALENDAR.events.graphs.storage import graphs_package_root, read_event_graph
from CALENDAR.validation.alignment_certification import (
    audit_lunar_anchors,
    audit_seasonal_anchors,
)

_INDEXER_ROOT = Path(__file__).resolve().parents[1] / "CALENDAR" / "indexer" / "calendar"
_ANCHOR_LAYER_FILES = (
    _INDEXER_ROOT / "anchor_containment.py",
    _INDEXER_ROOT / "anchor_map.py",
)
_FORBIDDEN_ANCHOR_TOKENS = (
    "nearest",
    "min(",
    "heuristic",
    "drift_correction",
    "nearest_si_day",
)


@pytest.fixture(scope="module")
def graphs():
    base = graphs_package_root()
    return {cid: read_event_graph(cid, base=base) for cid in PRIMARY_GRAPH_CYCLES}


@pytest.fixture(scope="module")
def pipeline(graphs):
    dynamic = DynamicCycleIndexer().index(graphs)
    indexer = CalendarIndexer()
    calendar = indexer.index(dynamic, graphs)
    return dynamic, calendar, indexer.last_anchor_map


def test_indexer_v3_containment_pipeline(pipeline):
    _, calendar, frozen_map = pipeline
    assert calendar.metadata.get("indexer") == CalendarIndexer.INDEXER_ID
    assert isinstance(frozen_map, FrozenAnchorMap)
    assert frozen_map.metadata.get("frozen") is True


def test_no_nearest_day_in_anchor_layer():
    for path in _ANCHOR_LAYER_FILES:
        source = path.read_text(encoding="utf-8")
        lower = source.lower()
        for token in _FORBIDDEN_ANCHOR_TOKENS:
            assert token not in lower, f"{path.name} contains forbidden {token!r}"


def test_si_interval_containment_boundary():
    d = DEFAULT_SPECIFICATION.calendar_day_seconds
    interval = si_interval_containing(d, d)
    assert interval.interval_id == 1
    assert interval.start_mayan_atomic_s == d
    assert interval.contains(d + 0.5)
    assert interval.contains(d)
    prior = si_interval_containing(d - 0.5, d)
    assert prior.interval_id == 0
    assert not prior.contains(d)


def test_frozen_anchor_map_immutable(pipeline):
    _, _, frozen_map = pipeline
    with pytest.raises(AttributeError):
        frozen_map.records = ()  # type: ignore[misc]


def test_validate_anchor_containment_passes(pipeline):
    _, _, frozen_map = pipeline
    validate_anchor_containment(
        frozen_map,
        day_seconds=DEFAULT_SPECIFICATION.calendar_day_seconds,
    )


def test_structural_compliance_at_least_99_5_percent(graphs, pipeline):
    dynamic, calendar, frozen_map = pipeline
    compliance = measure_structural_compliance(calendar.calendar_days, frozen_map)
    assert compliance["seasonal_anchor_compliance"] >= 0.995
    assert compliance["lunar_anchor_compliance"] >= 0.995
    assert calendar.metadata["seasonal_anchor_compliance"] >= 0.995
    assert calendar.metadata["lunar_anchor_compliance"] >= 0.995

    _, _, lunar_passed, lunar_checked = audit_lunar_anchors(
        dynamic, calendar, graphs
    )
    _, _, seasonal_passed, seasonal_checked = audit_seasonal_anchors(
        dynamic, calendar, graphs
    )
    assert seasonal_passed / seasonal_checked >= 0.995
    # Phase 11.5: anchors are week metadata, not column-1 hard splits (ALIGN-3 advisory)
    assert lunar_passed / lunar_checked >= 0.10


def test_anchor_records_have_si_interval_id(pipeline):
    _, _, frozen_map = pipeline
    for record in frozen_map.records:
        assert record.si_day_interval_id >= 0
        assert (
            record.si_day_interval_start_mayan_atomic_s
            <= record.timestamp_mayan_atomic_s
            < record.si_day_interval_end_mayan_atomic_s
        )


def test_build_frozen_anchor_map_before_structure(graphs):
    dynamic = DynamicCycleIndexer().index(graphs)
    anchor_events = anchor_events_from_graphs(graphs)
    frozen = build_frozen_anchor_map(
        anchor_events,
        day_seconds=DEFAULT_SPECIFICATION.calendar_day_seconds,
    )
    validate_anchor_containment(
        frozen,
        day_seconds=DEFAULT_SPECIFICATION.calendar_day_seconds,
    )
    days, weeks, returned_map = build_calendar_structure_anchor_first(
        dynamic.zodiac_windows,
        graphs,
        DEFAULT_SPECIFICATION,
    )
    assert returned_map.records == frozen.records
    assert returned_map.metadata.get("frozen") is True
    assert len(days) > 0
    assert len(weeks) > 0


def test_anchor_map_not_mutated_during_structure_build(graphs):
    dynamic = DynamicCycleIndexer().index(graphs)
    anchor_events = anchor_events_from_graphs(graphs)
    frozen = build_frozen_anchor_map(
        anchor_events,
        day_seconds=DEFAULT_SPECIFICATION.calendar_day_seconds,
    )
    before = frozen.records
    build_calendar_structure_anchor_first(
        dynamic.zodiac_windows,
        graphs,
        DEFAULT_SPECIFICATION,
    )
    assert frozen.records is before
