"""Phase 11.15 — read-only SWAS v2 reconciler Rule C decision trace tests."""

from __future__ import annotations

from pathlib import Path

import pytest

from CALENDAR.api import CalendarQueryAPI
from CALENDAR._archive.phase11_forensics.phase11_15_swas_reconciler_decision_trace import (
    run_phase11_15_reconciler_decision_trace,
    write_decision_trace_report,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
REPORT_MD = REPO_ROOT / "docs" / "PHASE11_15_SWAS_RECONCILER_DECISION_TRACE.md"
REPORT_JSON = REPO_ROOT / "docs" / "PHASE11_15_SWAS_RECONCILER_DECISION_TRACE.json"


@pytest.fixture(scope="module")
def api() -> CalendarQueryAPI:
    return CalendarQueryAPI()


@pytest.fixture(scope="module")
def trace_report(api: CalendarQueryAPI):
    return run_phase11_15_reconciler_decision_trace(
        api.calendar_registry,
        api.cache.event_graphs,
    )


def test_remaining_six_day_week_count(trace_report):
    assert len(trace_report.remaining_six_day_week_ids) == 0
    assert trace_report.current_histogram.get(6, 0) == 0


def test_production_rule_c_exhaustion(trace_report):
    assert trace_report.verdict["actual_v2_rule_c_transfers"] == 46


def test_q10_through_q14(trace_report):
    v = trace_report.verdict
    assert v["Q11_weeks_with_valid_candidate"] == 0
    assert v["Q13_remaining_rule_c_transfers"] == 0
    assert trace_report.remaining_rule_c_transfers_after_convergence == 0


def test_every_trace_has_explicit_reason(trace_report):
    assert len(trace_report.decision_traces) == 0


def test_no_generic_false_in_pass_events(trace_report):
    for trace in trace_report.decision_traces:
        for event in trace.pass_events:
            if event.rejection_reason is not None:
                assert event.rejection_reason != "False"


def test_scheduling_bug_resolved(trace_report):
    assert not trace_report.verdict["scheduling_bug_indicated"]
    assert trace_report.verdict["weeks_never_selected_with_valid_candidates"] == 0


def test_report_artifacts(trace_report):
    write_decision_trace_report(
        trace_report,
        REPORT_MD,
        json_path=REPORT_JSON,
    )
    assert REPORT_MD.exists()
    assert REPORT_JSON.exists()
    text = REPORT_MD.read_text(encoding="utf-8")
    assert "Phase 11.15" in text
    assert "Reconciler Decision Trace" in text
    assert "diagnostic only" in text
