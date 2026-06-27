"""Phase 11.12 — read-only lunar phase interval validation audit tests."""

from __future__ import annotations

from pathlib import Path

import pytest

from CALENDAR.api import CalendarQueryAPI
from CALENDAR.validation.phase11_12_lunar_phase_interval_audit import (
    run_phase11_12_lunar_phase_interval_audit,
    write_phase_interval_audit_report,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
REPORT_MD = REPO_ROOT / "docs" / "PHASE11_12_LUNAR_PHASE_INTERVAL_AUDIT.md"
REPORT_JSON = REPO_ROOT / "docs" / "PHASE11_12_LUNAR_PHASE_INTERVAL_AUDIT.json"


@pytest.fixture(scope="module")
def api() -> CalendarQueryAPI:
    return CalendarQueryAPI()


@pytest.fixture(scope="module")
def audit_report(api: CalendarQueryAPI):
    return run_phase11_12_lunar_phase_interval_audit(
        api.registry,
        api.calendar_registry,
        api.cache.event_graphs,
    )


def test_phase_interval_audit_runs(audit_report):
    assert audit_report.total_lunar_weeks > 0
    assert sum(audit_report.indexed_histogram.values()) == audit_report.total_lunar_weeks


def test_histogram_has_standard_buckets(audit_report):
    assert audit_report.indexed_histogram.get(7, 0) > 0
    assert audit_report.indexed_histogram.get(9, 0) == 49


def test_all_six_and_nine_day_weeks_listed(audit_report):
    assert len(audit_report.six_day_weeks) == audit_report.indexed_histogram.get(6, 0)
    assert len(audit_report.nine_day_weeks) == audit_report.indexed_histogram.get(9, 0)


def test_extreme_weeks_have_duration_metrics(audit_report):
    for rec in audit_report.six_day_weeks + audit_report.nine_day_weeks:
        if rec.is_orphan_week or rec.is_horizon_tail:
            continue
        assert rec.anchor_timestamp is not None
        assert rec.next_anchor_timestamp is not None
        assert rec.duration_days is not None
        assert rec.quantization_error is not None


def test_verdict_present(audit_report):
    assert "indexer_probably_correct" in audit_report.verdict
    assert audit_report.verdict["nine_day_count"] == 49


def test_report_artifacts(audit_report):
    write_phase_interval_audit_report(
        audit_report,
        REPORT_MD,
        json_path=REPORT_JSON,
    )
    assert REPORT_MD.exists()
    assert REPORT_JSON.exists()
    text = REPORT_MD.read_text(encoding="utf-8")
    assert "Section 1 — Histogram" in text
    assert "Section 4 — All 9-Day Weeks" in text
    assert "Verdict" in text
