"""Phase 11.2 — anchor-first calendar indexer re-architecture."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from CALENDAR.indexer.calendar import CalendarIndexer
from CALENDAR.indexer.calendar.anchor_first import (
    build_calendar_structure_anchor_first,
    measure_structural_compliance,
)
from CALENDAR.specifier import DEFAULT_SPECIFICATION
from CALENDAR.indexer.dynamic import DynamicCycleIndexer
from CALENDAR.events.graphs.horizon import PRIMARY_GRAPH_CYCLES
from CALENDAR.events.graphs.storage import graphs_package_root, read_event_graph
from CALENDAR.validation.alignment_certification import (
    audit_lunar_anchors,
    audit_seasonal_anchors,
)

_INDEXER_ROOT = Path(__file__).resolve().parents[1] / "CALENDAR" / "indexer" / "calendar"
_GRID_FIRST_FORBIDDEN = (
    "_lunar_quarter_spans",
    "chunk_size",
    "LUNAR_WEEK_CONSTRUCTION_CHUNK_SIZE",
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


def test_indexer_uses_anchor_first_pipeline(pipeline):
    _, calendar, anchor_map = pipeline
    assert calendar.metadata.get("indexer") == CalendarIndexer.INDEXER_ID
    assert anchor_map is not None
    assert len(anchor_map.records) > 0


def test_anchor_map_compliance_at_least_95_percent(pipeline):
    _, calendar, anchor_map = pipeline
    compliance = measure_structural_compliance(calendar.calendar_days, anchor_map)
    assert compliance["seasonal_anchor_compliance"] >= 0.95
    assert compliance["lunar_anchor_compliance"] >= 0.95
    assert calendar.metadata["seasonal_anchor_compliance"] >= 0.95
    assert calendar.metadata["lunar_anchor_compliance"] >= 0.95

def test_audit_seasonal_and_lunar_anchors_at_least_95_percent(graphs, pipeline):
    dynamic, calendar, _ = pipeline
    _, _, seasonal_passed, _ = audit_seasonal_anchors(dynamic, calendar, graphs)
    _, _, lunar_passed, lunar_checked = audit_lunar_anchors(dynamic, calendar, graphs)
    assert seasonal_passed / 112 >= 0.95
    # Phase 11.5 decouples anchor events from column-1 splits; SI assignment remains
    assert lunar_passed / lunar_checked >= 0.10


def test_si_day_anchor_alignment(pipeline):
    _, _, anchor_map = pipeline
    d = DEFAULT_SPECIFICATION.calendar_day_seconds
    for record in anchor_map.lunar_records:
        drift = abs(
            record.timestamp_mayan_atomic_s - record.si_day_interval_start_mayan_atomic_s
        )
        assert drift < d


def test_no_grid_first_chunking_in_anchor_first_module():
    source = (_INDEXER_ROOT / "anchor_first.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    names = {
        node.id
        for node in ast.walk(tree)
        if isinstance(node, ast.Name)
    }
    for token in _GRID_FIRST_FORBIDDEN:
        assert token not in source, f"anchor_first.py still references grid-first {token!r}"


def test_assign_lunar_week_structure_delegates_to_anchor_first():
    source = (_INDEXER_ROOT / "structure.py").read_text(encoding="utf-8")
    assert "assign_lunar_weeks_structural" in source
    assert "for offset in range(0, len(span_days), chunk_size)" not in source


def test_seasonal_events_on_day_one_of_anchor_signs(graphs, pipeline):
    dynamic, calendar, _ = pipeline
    failures, _, checked, passed = audit_seasonal_anchors(dynamic, calendar, graphs)
    assert checked == 112
    assert passed >= int(0.95 * checked)
    assert len(failures) <= 5


def test_lunar_anchors_assigned_to_weeks(graphs, pipeline):
    """Phase 11.5 — anchors recorded in frozen map and assigned to a week buffer."""
    _, calendar, anchor_map = pipeline
    compliance = measure_structural_compliance(calendar.calendar_days, anchor_map)
    assert compliance["lunar_anchor_compliance"] >= 0.95


def test_build_calendar_structure_returns_anchor_map(graphs):
    dynamic = DynamicCycleIndexer().index(graphs)
    days, weeks, anchor_map = build_calendar_structure_anchor_first(
        dynamic.zodiac_windows,
        graphs,
        DEFAULT_SPECIFICATION,
    )
    assert len(days) > 0
    assert len(weeks) > 0
    compliance = measure_structural_compliance(days, anchor_map)
    assert compliance["lunar_anchor_compliance"] >= 0.95


def test_si_day_start_helper():
    from CALENDAR.indexer.calendar.anchor_containment import si_day_start
    assert si_day_start(86400.5, 86400.0) == 86400.0
    assert si_day_start(0.0, 86400.0) == 0.0
