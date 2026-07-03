#!/usr/bin/env python3
"""
Scan frontend/transport layers for convenience drift (Phase 4 enforcement).

Fails on hidden time injection, calendar orchestration, or observatory assembly.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

SCAN_ROOTS = [
    ROOT / "AstroApp" / "src" / "engine",
    ROOT / "AstroApp" / "src" / "lib",
    ROOT / "AstroApp" / "src" / "shared",
]

ALLOWED_PATHS = {
    ROOT / "AstroApp" / "src" / "core" / "time" / "systemClock.ts",
    ROOT / "AstroApp" / "src" / "lib" / "calendarPresentation.ts",
    ROOT / "AstroApp" / "src" / "lib" / "observatoryAstTime.ts",
    ROOT / "AstroApp" / "src" / "components" / "CalendarAstHeader.tsx",
}

FORBIDDEN = [
    (re.compile(r"\bresolveEngineAtomicTime\b"), "time derivation"),
    (re.compile(r"\bresolveCalendarNow\b"), "calendar orchestration"),
    (re.compile(r"\bcalendarProjection\b"), "calendar projection"),
    (re.compile(r"\bnormalizeContractInput\b"), "contract normalization"),
    (re.compile(r"\butcMsToMayanAtomicS\b"), "atomic time conversion in transport"),
    (re.compile(r"\bgetSystemAtomicTime\b"), "wall-clock read in transport"),
    (re.compile(r"\bgetObservatory\b"), "observatory assembly"),
    (re.compile(r"\bbuild_live_output\b"), "cosmology pipeline"),
    (re.compile(r"view_model\.observatory\s*="), "client-side observatory assembly"),
]


def scan() -> list[dict[str, str]]:
    violations: list[dict[str, str]] = []
    for root in SCAN_ROOTS:
        if not root.is_dir():
            continue
        for path in root.rglob("*"):
            if path.suffix not in (".ts", ".tsx") or path in ALLOWED_PATHS:
                continue
            text = path.read_text(encoding="utf-8")
            for line_no, line in enumerate(text.splitlines(), start=1):
                for pattern, rule in FORBIDDEN:
                    if pattern.search(line):
                        violations.append(
                            {
                                "file": str(path.relative_to(ROOT)),
                                "line": str(line_no),
                                "rule": rule,
                                "snippet": line.strip()[:120],
                            }
                        )
    return violations


def main() -> int:
    violations = scan()
    if violations:
        payload = {
            "error": "CONVENIENCE_DRIFT_SCAN_FAILED",
            "details": violations,
        }
        print(json.dumps(payload, indent=2), file=sys.stderr)
        return 1

    print("CONVENIENCE_DRIFT_SCAN_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
