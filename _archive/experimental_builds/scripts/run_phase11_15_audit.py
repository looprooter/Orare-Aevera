#!/usr/bin/env python3
"""Regenerate Phase 11.15 SWAS v2 reconciler decision trace artifacts."""

from __future__ import annotations

from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from CALENDAR.api import CalendarQueryAPI
from CALENDAR._archive.phase11_forensics.phase11_15_swas_reconciler_decision_trace import (
    run_phase11_15_reconciler_decision_trace,
    write_decision_trace_report,
)

REPORT_MD = REPO_ROOT / "docs" / "PHASE11_15_SWAS_RECONCILER_DECISION_TRACE.md"
REPORT_JSON = REPO_ROOT / "docs" / "PHASE11_15_SWAS_RECONCILER_DECISION_TRACE.json"


def main() -> None:
    api = CalendarQueryAPI()
    report = run_phase11_15_reconciler_decision_trace(
        api.calendar_registry,
        api.cache.event_graphs,
    )
    write_decision_trace_report(report, REPORT_MD, json_path=REPORT_JSON)
    print(f"Wrote {REPORT_MD}")
    print(f"Wrote {REPORT_JSON}")
    print(f"Q13 remaining Rule C transfers: {report.remaining_rule_c_transfers_after_convergence}")
    print(f"Current histogram: {report.current_histogram}")
    print(f"Greedy projected: {report.greedy_projected_histogram}")


if __name__ == "__main__":
    main()
