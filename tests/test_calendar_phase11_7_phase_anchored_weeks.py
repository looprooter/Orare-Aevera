"""Phase 11.7 — phase-interval lunar week construction."""

from __future__ import annotations

import pytest

from CALENDAR.indexer.calendar import CalendarIndexer
from CALENDAR.indexer.calendar.lunar_week_builder import (
    validate_forbidden_coupling,
    validate_phase_anchored_integrity,
    week_length_histogram,
)
from CALENDAR.indexer.calendar.anchor_containment import validate_anchor_containment
from CALENDAR.indexer.calendar.anchor_first import measure_structural_compliance
from CALENDAR.indexer.calendar.validation import assert_indexer_has_no_projection_fields
from CALENDAR.events.graphs.horizon import PRIMARY_GRAPH_CYCLES
from CALENDAR.events.graphs.storage import graphs_package_root, read_event_graph
from CALENDAR.validation.alignment_certification import audit_lunar_anchors


@pytest.fixture(scope="module")
def calendar():
    base = graphs_package_root()
    graphs = {cid: read_event_graph(cid, base=base) for cid in PRIMARY_GRAPH_CYCLES}
    from CALENDAR.indexer.dynamic import DynamicCycleIndexer

    dynamic = DynamicCycleIndexer().index(graphs)
    indexer = CalendarIndexer()
    return indexer.index(dynamic, graphs), indexer.last_anchor_map, dynamic, graphs


def test_indexer_v6_truth_layer(calendar):
    reg, _, _, _ = calendar
    assert reg.metadata.get("indexer") == CalendarIndexer.INDEXER_ID


def test_forbidden_coupling_scan():
    ok, hits = validate_forbidden_coupling()
    assert ok, f"forbidden tokens in lunar_week_builder: {hits}"


def test_no_projection_in_indexer(calendar):
    reg, _, _, _ = calendar
    assert_indexer_has_no_projection_fields(reg)


def test_phase_anchor_integrity(calendar):
    reg, frozen_map, _, _ = calendar
    ok, violations = validate_phase_anchored_integrity(reg.calendar_days, frozen_map)
    assert ok, violations[:5]


def test_lunar_compliance_at_least_99_5_percent(calendar):
    reg, frozen_map, dynamic, graphs = calendar
    compliance = measure_structural_compliance(reg.calendar_days, frozen_map)
    assert compliance["lunar_anchor_compliance"] >= 0.995
    _, _, passed, checked = audit_lunar_anchors(dynamic, reg, graphs)
    assert passed / checked >= 0.995


def test_anchor_containment_unchanged(calendar):
    _, frozen_map, _, _ = calendar
    validate_anchor_containment(frozen_map, day_seconds=86400.0)


def test_no_single_day_weeks(calendar):
    reg, _, _, _ = calendar
    hist = week_length_histogram(reg.calendar_days)
    assert hist.get(1, 0) == 0
    assert hist.get(2, 0) == 0


def test_nine_day_phase_intervals_preserved(calendar):
    reg, _, _, _ = calendar
    hist = week_length_histogram(reg.calendar_days)
    assert hist.get(9, 0) == 49
