#!/usr/bin/env python3
"""Regenerate Phase 11.17 production patch equivalence audit artifacts."""

from __future__ import annotations

from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from CALENDAR.api import CalendarQueryAPI
from CALENDAR._archive.phase11_forensics.phase11_17_production_patch_equivalence_audit import (
    run_phase11_17_production_patch_equivalence_audit,
    write_equivalence_audit_report,
)

REPORT_MD = REPO_ROOT / "docs" / "PHASE11_17_PRODUCTION_PATCH_EQUIVALENCE_AUDIT.md"
REPORT_JSON = REPO_ROOT / "docs" / "PHASE11_17_PRODUCTION_PATCH_EQUIVALENCE_AUDIT.json"


def main() -> None:
    api = CalendarQueryAPI()
    report = run_phase11_17_production_patch_equivalence_audit(
        api.calendar_registry,
        api.cache.event_graphs,
    )
    write_equivalence_audit_report(report, REPORT_MD, json_path=REPORT_JSON)
    print(f"Wrote {REPORT_MD}")
    print(f"Wrote {REPORT_JSON}")
    print(f"Audit passed: {report.audit_passed}")
    print(f"Classification: {report.q30_classification}")


if __name__ == "__main__":
    main()
