"""Phase 11.16 — read-only Rule C exhaustion and convergence audit tests."""

from __future__ import annotations

from pathlib import Path

import pytest

from CALENDAR.api import CalendarQueryAPI
from CALENDAR._archive.phase11_forensics.phase11_16_rule_c_exhaustion_audit import (
    run_phase11_16_rule_c_exhaustion_audit,
    write_exhaustion_audit_report,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
REPORT_MD = REPO_ROOT / "docs" / "PHASE11_16_RULE_C_EXHAUSTION_AUDIT.md"
REPORT_JSON = REPO_ROOT / "docs" / "PHASE11_16_RULE_C_EXHAUSTION_AUDIT.json"


@pytest.fixture(scope="module")
def api() -> CalendarQueryAPI:
    return CalendarQueryAPI()


@pytest.fixture(scope="module")
def audit_report(api: CalendarQueryAPI):
    return run_phase11_16_rule_c_exhaustion_audit(
        api.calendar_registry,
        api.cache.event_graphs,
        random_trials=100,
    )


def test_v2_baseline(audit_report):
    assert audit_report.v2_six_day_count == 0
    assert audit_report.v2_histogram.get(6, 0) == 0


def test_q15_exhaustion_convergence(audit_report):
    p = audit_report.primary_exhaustion
    v = audit_report.verdict
    assert p.total_transfers == 0
    assert v["Q15_total_additional_transfers"] == 0
    assert p.final_six_day_count == 0
    assert p.final_histogram.get(6, 0) == 0
    assert p.final_seven_day_count == 1129
    assert p.final_eight_day_count == 700


def test_q16_no_new_six_day_weeks(audit_report):
    assert len(audit_report.primary_exhaustion.created_six_day_weeks) == 0
    assert audit_report.verdict["Q16_created_six_day_count"] == 0


def test_q17_donor_floor_preserved(audit_report):
    assert len(audit_report.primary_exhaustion.donor_floor_violations) == 0
    assert audit_report.verdict["Q17_donor_floor_violations"] == 0


def test_q19_no_oscillation(audit_report):
    p = audit_report.primary_exhaustion
    assert not p.cycle_detected
    assert not p.oscillation_detected
    assert p.six_day_count_monotonic


def test_q20_order_sensitivity(audit_report):
    o = audit_report.order_sensitivity
    assert o.random_trials == 100
    assert o.classification in {"ORDER_INVARIANT", "ORDER_DEPENDENT"}
    assert isinstance(o.identical_final_histogram, bool)
    assert isinstance(o.identical_week_assignments, bool)


def test_q22_post_patch_no_remaining_six_day(audit_report):
    assert audit_report.v2_six_day_count == 0
    assert audit_report.primary_exhaustion.final_six_day_count == 0


def test_report_artifacts(audit_report):
    write_exhaustion_audit_report(
        audit_report,
        REPORT_MD,
        json_path=REPORT_JSON,
    )
    assert REPORT_MD.exists()
    assert REPORT_JSON.exists()
    text = REPORT_MD.read_text(encoding="utf-8")
    assert "Phase 11.16" in text
    assert "Exhaustion Convergence" in text
    assert "diagnostic only" in text
    assert "MAX_PASSES" in text
