#!/usr/bin/env python3
"""Regenerate Phase 11.16 Rule C exhaustion audit artifacts."""

from __future__ import annotations

from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from CALENDAR.api import CalendarQueryAPI
from CALENDAR._archive.phase11_forensics.phase11_16_rule_c_exhaustion_audit import (
    run_phase11_16_rule_c_exhaustion_audit,
    write_exhaustion_audit_report,
)

REPORT_MD = REPO_ROOT / "docs" / "PHASE11_16_RULE_C_EXHAUSTION_AUDIT.md"
REPORT_JSON = REPO_ROOT / "docs" / "PHASE11_16_RULE_C_EXHAUSTION_AUDIT.json"


def main() -> None:
    api = CalendarQueryAPI()
    report = run_phase11_16_rule_c_exhaustion_audit(
        api.calendar_registry,
        api.cache.event_graphs,
        random_trials=100,
    )
    write_exhaustion_audit_report(report, REPORT_MD, json_path=REPORT_JSON)
    v = report.verdict
    print(f"Wrote {REPORT_MD}")
    print(f"Wrote {REPORT_JSON}")
    print(f"Classification: {report.recommended_classification}")
    print(f"Q15 transfers: {v['Q15_total_additional_transfers']}")
    print(f"Q15 final histogram: {v['Q15_final_histogram']}")
    print(f"Q20 order: {v['Q20_order_classification']}")


if __name__ == "__main__":
    main()
