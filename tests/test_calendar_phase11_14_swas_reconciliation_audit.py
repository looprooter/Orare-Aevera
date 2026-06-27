"""Phase 11.14 — read-only SWAS reconciliation forensic audit tests."""

from __future__ import annotations

from pathlib import Path

import pytest

from CALENDAR.api import CalendarQueryAPI
from CALENDAR._archive.phase11_forensics.phase11_14_swas_reconciliation_audit import (
    run_phase11_14_swas_reconciliation_audit,
    write_swas_reconciliation_audit_report,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
REPORT_MD = REPO_ROOT / "docs" / "PHASE11_14_SWAS_RECONCILIATION_AUDIT.md"
REPORT_JSON = REPO_ROOT / "docs" / "PHASE11_14_SWAS_RECONCILIATION_AUDIT.json"


@pytest.fixture(scope="module")
def api() -> CalendarQueryAPI:
    return CalendarQueryAPI()


@pytest.fixture(scope="module")
def audit_report(api: CalendarQueryAPI):
    return run_phase11_14_swas_reconciliation_audit(
        api.calendar_registry,
        api.cache.event_graphs,
    )


def test_audit_runs_with_expected_histograms(audit_report):
    assert audit_report.swas_v1_histogram.get(6, 0) == 46
    assert audit_report.swas_v2_histogram.get(6, 0) == 0
    assert audit_report.verdict["six_day_weeks_reconciled"] == 46


def test_every_remaining_six_day_week_classified(audit_report):
    assert len(audit_report.remaining_six_day_weeks) == 0
    categories = {r.classification for r in audit_report.remaining_six_day_weeks}
    assert categories <= {
        "UNAVOIDABLE",
        "POLICY_REJECTION",
        "BUG_POSSIBLE",
        "PROJECTION_OR_UI_DEFECT",
    }
    assert audit_report.verdict["all_weeks_classified"]


def test_summary_counts_match_records(audit_report):
    records = audit_report.remaining_six_day_weeks
    assert audit_report.count_unavoidable == sum(
        1 for r in records if r.classification == "UNAVOIDABLE"
    )
    assert audit_report.count_policy_rejection == sum(
        1 for r in records if r.classification == "POLICY_REJECTION"
    )
    assert audit_report.count_bug_possible == sum(
        1 for r in records if r.classification == "BUG_POSSIBLE"
    )
    assert audit_report.count_projection_defect == sum(
        1 for r in records if r.classification == "PROJECTION_OR_UI_DEFECT"
    )
    assert (
        audit_report.count_unavoidable
        + audit_report.count_policy_rejection
        + audit_report.count_bug_possible
        + audit_report.count_projection_defect
        == len(records)
    )


def test_neighbor_fields_populated(audit_report):
    for rec in audit_report.remaining_six_day_weeks:
        assert rec.week_length == 6
        assert rec.anchor_id
        assert isinstance(rec.donor_exists, bool)
        if rec.left_neighbor_week_id is not None:
            assert rec.left_neighbor_length is not None
        if rec.right_neighbor_week_id is not None:
            assert rec.right_neighbor_length is not None


def test_lineage_si_day_integrity(audit_report):
    for rec in audit_report.remaining_six_day_weeks:
        assert rec.lineage.si_day_unique
        assert rec.lineage.si_day_count == 6
        assert rec.lineage.projection_matches_swas
        assert rec.lineage.ui_matches_projection


def test_ranked_opportunities_sorted(audit_report):
    costs = [o["best_candidate_cost_s"] for o in audit_report.ranked_opportunities]
    assert costs == sorted(costs)
    assert len(audit_report.ranked_opportunities) == audit_report.count_bug_possible
    assert audit_report.count_bug_possible == 0


def test_report_artifacts(audit_report):
    write_swas_reconciliation_audit_report(
        audit_report,
        REPORT_MD,
        json_path=REPORT_JSON,
    )
    assert REPORT_MD.exists()
    assert REPORT_JSON.exists()
    text = REPORT_MD.read_text(encoding="utf-8")
    assert "Phase 11.14" in text
    assert "UNAVOIDABLE" in text
    assert "diagnostic only" in text
