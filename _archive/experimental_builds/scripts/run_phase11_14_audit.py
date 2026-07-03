#!/usr/bin/env python3
"""Run Phase 11.14 SWAS reconciliation forensic audit and write docs artifacts."""

from __future__ import annotations

from pathlib import Path

from CALENDAR.api import CalendarQueryAPI
from CALENDAR._archive.phase11_forensics.phase11_14_swas_reconciliation_audit import (
    run_phase11_14_swas_reconciliation_audit,
    write_swas_reconciliation_audit_report,
)

REPO = Path(__file__).resolve().parents[1]


def main() -> None:
    api = CalendarQueryAPI()
    report = run_phase11_14_swas_reconciliation_audit(
        api.calendar_registry,
        api.cache.event_graphs,
    )
    write_swas_reconciliation_audit_report(
        report,
        REPO / "docs" / "PHASE11_14_SWAS_RECONCILIATION_AUDIT.md",
        json_path=REPO / "docs" / "PHASE11_14_SWAS_RECONCILIATION_AUDIT.json",
    )
    v = report.verdict
    print("Phase 11.14 audit complete")
    print(f"  remaining 6-day: {v['remaining_six_day_weeks']}")
    print(f"  UNAVOIDABLE: {report.count_unavoidable}")
    print(f"  POLICY_REJECTION: {report.count_policy_rejection}")
    print(f"  BUG_POSSIBLE: {report.count_bug_possible}")
    print(f"  PROJECTION_OR_UI_DEFECT: {report.count_projection_defect}")


if __name__ == "__main__":
    main()
