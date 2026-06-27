"""Phase 11.9 — ontology purification & truth-layer separation tests."""

from __future__ import annotations

from pathlib import Path

import pytest

from CALENDAR.indexer.calendar import CalendarIndexer
from CALENDAR.indexer.calendar.lunar_week_builder import (
    validate_forbidden_coupling,
    validate_phase_anchored_integrity,
    week_length_histogram,
)
from CALENDAR.indexer.calendar.validation import assert_indexer_has_no_projection_fields
from CALENDAR.projection.panel_projection import build_panel_projection
from CALENDAR.events.graphs.horizon import PRIMARY_GRAPH_CYCLES
from CALENDAR.events.graphs.storage import graphs_package_root, read_event_graph
from CALENDAR.validation.phase11_9_ontology_purity_audit import (
    run_phase11_9_ontology_purity_audit,
    write_purity_audit_report,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
REPORT_MD = REPO_ROOT / "docs" / "PHASE11_9_ONTOLOGY_PURITY_AUDIT.md"
REPORT_JSON = REPO_ROOT / "docs" / "PHASE11_9_ONTOLOGY_PURITY_AUDIT.json"


@pytest.fixture(scope="module")
def calendar():
    base = graphs_package_root()
    graphs = {cid: read_event_graph(cid, base=base) for cid in PRIMARY_GRAPH_CYCLES}
    from CALENDAR.indexer.dynamic import DynamicCycleIndexer

    dynamic = DynamicCycleIndexer().index(graphs)
    indexer = CalendarIndexer()
    return indexer.index(dynamic, graphs), indexer.last_anchor_map


@pytest.fixture(scope="module")
def purity_report(calendar):
    reg, _ = calendar
    return run_phase11_9_ontology_purity_audit(reg)


def test_indexer_v6_truth_layer(calendar):
    reg, _ = calendar
    assert reg.metadata.get("indexer") == CalendarIndexer.INDEXER_ID
    assert "truth_layer" in reg.metadata["indexer"]


def test_no_projection_fields_on_indexed_days(calendar):
    reg, _ = calendar
    assert_indexer_has_no_projection_fields(reg)


def test_no_max_cols_in_lunar_week_builder():
    ok, hits = validate_forbidden_coupling()
    assert ok, hits


def test_no_continuation_chunks(purity_report):
    assert purity_report.continuation_chunks == 0


def test_nine_day_weeks_preserved(purity_report):
    assert purity_report.nine_day_weeks == 49


def test_no_two_day_weeks(calendar):
    reg, _ = calendar
    hist = week_length_histogram(reg.calendar_days)
    assert hist.get(2, 0) == 0


def test_synthesizer_builds_panel_projection(calendar):
    reg, _ = calendar
    indices = tuple(sorted({d.zodiac_window_index for d in reg.calendar_days}))
    from CALENDAR.events.graphs.horizon import PRIMARY_GRAPH_CYCLES
    from CALENDAR.events.graphs.storage import graphs_package_root, read_event_graph

    base = graphs_package_root()
    graphs = {cid: read_event_graph(cid, base=base) for cid in PRIMARY_GRAPH_CYCLES}
    projection = build_panel_projection(reg, indices, graphs)
    assert len(projection.by_day_key) == len(reg.calendar_days)
    assert any(
        p.panel_membership
        for p in projection.by_day_key.values()
    )


def test_phase_anchor_integrity(calendar):
    reg, frozen = calendar
    ok, violations = validate_phase_anchored_integrity(reg.calendar_days, frozen)
    assert ok, violations[:5]


def test_purity_audit_passes(purity_report):
    assert purity_report.verdict == "PASS"


def test_repo_artifact(purity_report):
    write_purity_audit_report(
        purity_report,
        REPORT_MD,
        json_path=REPORT_JSON,
    )
    assert REPORT_MD.exists()
    assert REPORT_JSON.exists()
