"""SWAS v2 boundary reconciler — transfer reference."""

from __future__ import annotations

from pathlib import Path

import pytest

from CALENDAR.api import CalendarQueryAPI
from CALENDAR.swas_reconciler.v2_reconciler import (
    SWASV2Reconciler,
    apply_swas_v2_reconciliation,
)
from CALENDAR.swas_reconciler.week_builder import (
    _build_swas_v1_week_model,
    build_swas_week_model,
)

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
def v1_model(calendar, event_graphs):
    return _build_swas_v1_week_model(calendar.calendar_days, event_graphs)


@pytest.fixture(scope="module")
def v2_result(calendar, event_graphs, v1_model):
    model, result = apply_swas_v2_reconciliation(v1_model)
    return model, result


@pytest.fixture(scope="module")
def v2_model(v2_result):
    return v2_result[0]


def test_one_day_week_only_at_flagged_end_edge(v2_result, v1_model):
    model, result = v2_result
    assert v1_model.diagnostics.week_length_histogram.get(1, 0) == 1
    assert model.diagnostics.week_length_histogram.get(1, 0) == 1
    end_edge = next(e for e in result.flagged_edge_weeks if e.side == "end")
    assert end_edge.length == 1


def test_no_nine_day_weeks_in_interior(v2_model):
    assert v2_model.diagnostics.week_length_histogram.get(9, 0) == 0


def test_no_weeks_longer_than_nine_except_flagged_start(v2_model, v2_result):
    _, result = v2_result
    start_edge = next(e for e in result.flagged_edge_weeks if e.side == "start")
    assert start_edge.length == 11
    for week in v2_model.weeks:
        if week.length <= 9:
            continue
        assert week.length == 11
        assert week.week_id == 0


def test_rule_d_flags_start_and_end_edges(v2_result):
    _, result = v2_result
    assert len(result.flagged_edge_weeks) == 2
    sides = {e.side for e in result.flagged_edge_weeks}
    assert sides == {"start", "end"}
    lengths = {e.side: e.length for e in result.flagged_edge_weeks}
    assert lengths["start"] == 11
    assert lengths["end"] == 1


def test_flagged_unresolvable_horizon_clusters(v2_result):
    _, result = v2_result
    assert result.flagged_unresolvable_week_ids == (0,)


def test_si_day_completeness(v2_model, calendar):
    keys = {(d.zodiac_window_index, d.day_ordinal) for d in calendar.calendar_days}
    assert set(v2_model.day_to_week_id.keys()) == keys


def test_deterministic_rerun(v1_model):
    first, _ = apply_swas_v2_reconciliation(v1_model)
    second, _ = apply_swas_v2_reconciliation(v1_model)
    assert first.day_to_week_id == second.day_to_week_id
    assert [w.length for w in first.weeks] == [w.length for w in second.weeks]


def test_v1_anchor_assignments_unchanged(v1_model, v2_model):
    assert v1_model.assignments == v2_model.assignments


def test_six_day_weeks_reduced(v1_model, v2_model):
    v1_six = v1_model.diagnostics.week_length_histogram.get(6, 0)
    v2_six = v2_model.diagnostics.week_length_histogram.get(6, 0)
    assert v2_six < v1_six


def test_rule_c_exhaustion_eliminates_all_six_day_weeks(v2_model):
    """Phase 11.18 — Rule C runs to exhaustion; no 6-day weeks remain."""
    assert v2_model.diagnostics.week_length_histogram.get(6, 0) == 0


def test_exhausted_histogram_matches_phase11_16_reference(v2_model):
    """Phase 11.18 — final histogram matches audited exhaustion target."""
    expected = {1: 1, 7: 1129, 8: 700, 11: 1}
    assert dict(v2_model.diagnostics.week_length_histogram) == expected


def test_rule_c_transfer_count(v2_result):
    """Phase 11.18 — all v1 six-day weeks reconciled via Rule C."""
    _, result = v2_result
    rule_c = sum(1 for t in result.transfers if t.rule == "C")
    assert rule_c == 46


def test_temporal_order_within_weeks(v2_model):
    for week in v2_model.weeks:
        starts = [d.start_mayan_atomic_s for d in week.si_day_members]
        assert starts == sorted(starts)


def test_reconciler_logs_transfers(v1_model):
    reconciler = SWASV2Reconciler(v1_model.assignments)
    result = reconciler.reconcile_with_logs(list(v1_model.weeks))
    assert result.passes_run <= 3
    assert result.flagged_edge_weeks
    if result.transfers:
        assert result.transfers[0].rule in ("B", "C")


def test_pipeline_uses_reconciler(calendar, event_graphs):
    v1 = _build_swas_v1_week_model(calendar.calendar_days, event_graphs)
    pipeline = build_swas_week_model(calendar.calendar_days, event_graphs)
    assert v1.assignments == pipeline.assignments
    assert pipeline.diagnostics.week_length_histogram.get(9, 0) == 0


def test_phase11_17_equivalence_regression(calendar, event_graphs):
    """Phase 11.18 — production output matches Phase 11.16/11.17 audited state."""
    from CALENDAR._archive.phase11_forensics.phase11_17_production_patch_equivalence_audit import (
        run_phase11_17_production_patch_equivalence_audit,
    )

    report = run_phase11_17_production_patch_equivalence_audit(
        calendar,
        event_graphs,
    )
    assert report.audit_passed
    assert report.q30_classification == "SAFE_TO_PATCH"


def test_reconciler_does_not_mutate_v1_assignment_code():
    text = (_SWAS_ROOT / "v2_reconciler.py").read_text(encoding="utf-8").lower()
    forbidden = ("assign_si_days", "nearest_phase_anchor", "max_cols", "next_anchor")
    for token in forbidden:
        assert token not in text
    assert "_apply_rule_a" not in text
