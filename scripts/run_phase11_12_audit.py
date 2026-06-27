"""One-shot runner for Phase 11.12 lunar phase interval audit."""

from __future__ import annotations

from pathlib import Path

from CALENDAR.api import CalendarQueryAPI
from CALENDAR.validation.phase11_12_lunar_phase_interval_audit import (
    run_phase11_12_lunar_phase_interval_audit,
    write_phase_interval_audit_report,
)

REPO = Path(__file__).resolve().parents[1]


def main() -> None:
    api = CalendarQueryAPI()
    report = run_phase11_12_lunar_phase_interval_audit(
        api.registry,
        api.calendar_registry,
        api.cache.event_graphs,
    )
    write_phase_interval_audit_report(
        report,
        REPO / "docs" / "PHASE11_12_LUNAR_PHASE_INTERVAL_AUDIT.md",
        json_path=REPO / "docs" / "PHASE11_12_LUNAR_PHASE_INTERVAL_AUDIT.json",
    )
    print("HIST", report.indexed_histogram)
    print("LEGITIMACY", report.legitimacy_counts)
    print("VERDICT", report.verdict)


if __name__ == "__main__":
    main()
