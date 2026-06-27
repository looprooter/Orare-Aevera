"""Phase 11.17 — read-only production patch equivalence audit tests."""

from __future__ import annotations

from pathlib import Path

import pytest

from CALENDAR.api import CalendarQueryAPI
from CALENDAR._archive.phase11_forensics.phase11_17_production_patch_equivalence_audit import (
    run_phase11_17_production_patch_equivalence_audit,
    write_equivalence_audit_report,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
REPORT_MD = REPO_ROOT / "docs" / "PHASE11_17_PRODUCTION_PATCH_EQUIVALENCE_AUDIT.md"
REPORT_JSON = REPO_ROOT / "docs" / "PHASE11_17_PRODUCTION_PATCH_EQUIVALENCE_AUDIT.json"


@pytest.fixture(scope="module")
def api() -> CalendarQueryAPI:
    return CalendarQueryAPI()


@pytest.fixture(scope="module")
def equivalence_report(api: CalendarQueryAPI):
    return run_phase11_17_production_patch_equivalence_audit(
        api.calendar_registry,
        api.cache.event_graphs,
    )


def test_q23_histogram_equivalence(equivalence_report):
    q = equivalence_report.q23_histogram
    assert q.identical
    assert q.transfer_count_identical
    assert q.reference_transfer_count == 46
    assert q.shadow_transfer_count == 46
    assert q.reference_histogram.get(6, 0) == 0
    assert q.shadow_histogram.get(6, 0) == 0


def test_q24_assignments_identical(equivalence_report):
    assert equivalence_report.q24_assignments.verdict == "ASSIGNMENTS_IDENTICAL"
    assert equivalence_report.q24_assignments.identical


def test_q25_anchors_identical(equivalence_report):
    assert equivalence_report.q25_anchors.verdict == "ANCHORS_IDENTICAL"
    assert equivalence_report.q25_anchors.identical


def test_q26_projection_identical(equivalence_report):
    assert equivalence_report.q26_projection.verdict == "PROJECTION_IDENTICAL"
    assert equivalence_report.q26_projection.identical


def test_q27_synthesis_identical(equivalence_report):
    assert equivalence_report.q27_synthesis.verdict == "SYNTHESIS_IDENTICAL"
    assert equivalence_report.q27_synthesis.identical


def test_q28_ui_identical(equivalence_report):
    assert equivalence_report.q28_ui.verdict == "UI_IDENTICAL"
    assert equivalence_report.q28_ui.identical


def test_q29_hashes_match(equivalence_report):
    h = equivalence_report.q29_hashes
    assert h.all_match
    assert h.swas_assignments == "MATCH"
    assert h.month_projections == "MATCH"
    assert h.synthesized_structures == "MATCH"
    assert h.ui_structures == "MATCH"


def test_q30_safe_to_patch(equivalence_report):
    assert equivalence_report.audit_passed
    assert equivalence_report.q30_classification == "SAFE_TO_PATCH"
    assert equivalence_report.verdict["answer"] == "yes"


def test_report_artifacts(equivalence_report):
    write_equivalence_audit_report(
        equivalence_report,
        REPORT_MD,
        json_path=REPORT_JSON,
    )
    assert REPORT_MD.exists()
    assert REPORT_JSON.exists()
    text = REPORT_MD.read_text(encoding="utf-8")
    assert "Phase 11.17" in text
    assert "SAFE_TO_PATCH" in text
    assert "diagnostic only" in text
