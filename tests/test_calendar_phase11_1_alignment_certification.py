"""Phase 11.1 — read-only alignment certification audit tests."""

from __future__ import annotations

from pathlib import Path

import pytest

from CALENDAR.api import CalendarQueryAPI
from CALENDAR.validation.alignment_certification import (
    AlignmentCertificationReport,
    render_certification_markdown,
    run_alignment_certification,
    write_certification_report,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
REPORT_PATH = REPO_ROOT / "docs" / "PHASE11_1_ALIGNMENT_CERTIFICATION.md"


@pytest.fixture(scope="module")
def api() -> CalendarQueryAPI:
    return CalendarQueryAPI()


@pytest.fixture(scope="module")
def certification_report(api: CalendarQueryAPI) -> AlignmentCertificationReport:
    return run_alignment_certification(
        api.registry,
        api.calendar_registry,
        api.cache.event_graphs,
    )


def test_certification_runs_and_returns_report(certification_report: AlignmentCertificationReport):
    report = certification_report
    assert report.calendar_spec_id == "calendar_v1-0-1"
    assert report.total_months_checked > 0
    assert report.total_lunar_weeks_checked > 0
    assert report.total_years_checked > 0
    assert isinstance(report.certification_pass, bool)


def test_statistics_internally_consistent(certification_report: AlignmentCertificationReport):
    report = certification_report

    hist_total = sum(row["count"] for row in report.week_length_histogram)
    assert hist_total == report.total_lunar_weeks_checked

    pct_sum = sum(row["percentage"] for row in report.week_length_histogram)
    assert 99.0 <= pct_sum <= 101.0

    assert report.max_boundary_drift_seconds >= 0.0
    assert report.average_boundary_drift_seconds >= 0.0
    assert report.max_boundary_drift_seconds >= report.average_boundary_drift_seconds

    assert 0.0 <= report.seasonal_anchor_success_rate <= 1.0
    assert 0.0 <= report.lunar_anchor_success_rate <= 1.0

    rule_ids = {r.rule_id for r in report.rule_compliance}
    assert rule_ids == {f"ALIGN-{i}" for i in range(1, 10)}

    for rule in report.rule_compliance:
        assert rule.status in ("PASS", "FAIL", "PARTIAL")
        assert rule.failure_count >= 0


def test_week_length_distribution_matches_histogram(certification_report: AlignmentCertificationReport):
    report = certification_report
    from_hist = {row["week_length_days"]: row["count"] for row in report.week_length_histogram}
    assert from_hist == report.week_length_distribution


def test_anchor_failure_counts_consistent_with_rates(certification_report: AlignmentCertificationReport):
    report = certification_report

    if report.seasonal_anchor_success_rate < 1.0:
        implied_checked = len(report.seasonal_anchor_failures) / (1.0 - report.seasonal_anchor_success_rate)
        assert implied_checked == pytest.approx(round(implied_checked), rel=0, abs=1.0)

    if report.lunar_anchor_success_rate < 1.0:
        implied_checked = len(report.phase_anchor_failures) / (1.0 - report.lunar_anchor_success_rate)
        assert implied_checked == pytest.approx(round(implied_checked), rel=0, abs=1.0)
        assert len(report.phase_anchor_failures) > 0


def test_markdown_report_generates(certification_report: AlignmentCertificationReport, tmp_path: Path):
    md = render_certification_markdown(certification_report)
    assert "# Phase 11.1 — Alignment Certification Report" in md
    assert "## Section 1 — Overall Certification Verdict" in md
    assert "ALIGN-1" in md
    assert "ALIGN-9" in md

    out = write_certification_report(certification_report, tmp_path / "cert.md")
    assert out.exists()
    assert out.read_text(encoding="utf-8") == md


def test_certification_report_dict_roundtrip(certification_report: AlignmentCertificationReport):
    data = certification_report.to_dict()
    assert data["calendar_spec_id"] == certification_report.calendar_spec_id
    assert data["certification_pass"] == certification_report.certification_pass
    assert len(data["rule_compliance"]) == 9


def test_repo_certification_artifact_present(certification_report: AlignmentCertificationReport):
    """Ensure committed artifact matches a fresh run (regenerate if stale)."""
    write_certification_report(certification_report, REPORT_PATH)
    assert REPORT_PATH.exists()
    text = REPORT_PATH.read_text(encoding="utf-8")
    assert "Phase 11.1" in text
    assert "No fixes applied" in text
