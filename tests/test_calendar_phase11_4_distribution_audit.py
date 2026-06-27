"""Phase 11.4 — read-only lunar week & month distribution audit tests."""

from __future__ import annotations

from pathlib import Path

import pytest

from CALENDAR.api import CalendarQueryAPI
from CALENDAR.validation.phase11_4_distribution_audit import (
    run_phase11_4_distribution_audit,
    write_distribution_audit_report,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
REPORT_MD = REPO_ROOT / "docs" / "PHASE11_4_DISTRIBUTION_AUDIT.md"
REPORT_JSON = REPO_ROOT / "docs" / "PHASE11_4_DISTRIBUTION_AUDIT.json"


@pytest.fixture(scope="module")
def api() -> CalendarQueryAPI:
    return CalendarQueryAPI()


@pytest.fixture(scope="module")
def audit_report(api: CalendarQueryAPI):
    return run_phase11_4_distribution_audit(
        api.registry,
        api.calendar_registry,
        api.cache.event_graphs,
    )


def test_distribution_audit_runs(audit_report):
    assert audit_report.total_lunar_weeks > 0
    assert audit_report.total_zodiac_months > 0
    assert audit_report.lunar_week_stats.total == audit_report.total_lunar_weeks


def test_lunar_histogram_buckets(audit_report):
    hist = {b.bucket_id: b.count for b in audit_report.lunar_week_stats.histogram}
    assert sum(hist.values()) == audit_report.total_lunar_weeks
    assert hist.get("7_day", 0) > 0
    assert audit_report.lunar_week_stats.mean > 0


def test_month_histogram_and_bands(audit_report):
    assert audit_report.zodiac_month_stats.total >= 444
    full = sum(1 for m in audit_report.zodiac_month_records if m.month_band == "full")
    assert full > 0


def test_degenerate_traces_for_short_weeks(audit_report):
    short = [r for r in audit_report.lunar_week_records if r.week_length_days <= 3]
    assert len(audit_report.degenerate_week_traces) == len(short)
    for trace in audit_report.degenerate_week_traces:
        assert trace.week_length_days <= 3
        assert trace.anomaly_class != "NONE"


def test_no_single_day_weeks_after_phase11_5(audit_report):
    assert audit_report.lunar_week_stats.histogram[0].bucket_id == "1_day"
    assert audit_report.lunar_week_stats.histogram[0].count == 0


def test_ui_indexer_no_split_bug(audit_report):
    assert len(audit_report.ui_indexer_mismatches) == 0
    assert audit_report.diagnostic_summary["ui_split_confirmed"] is False


def test_report_artifacts(audit_report, tmp_path):
    md = write_distribution_audit_report(
        audit_report,
        tmp_path / "dist.md",
        json_path=tmp_path / "dist.json",
    )
    assert md.exists()
    assert "Phase 11.4" in md.read_text(encoding="utf-8")
    assert (tmp_path / "dist.json").exists()


def test_repo_artifact_present(audit_report):
    write_distribution_audit_report(
        audit_report,
        REPORT_MD,
        json_path=REPORT_JSON,
    )
    assert REPORT_MD.exists()
    assert REPORT_JSON.exists()
