#!/usr/bin/env python3
"""
Lint installer/platform transport layers for forbidden engine logic.

Scans Reference Transport Layer files and installer boot specification (declarative only).
Production runtime is wasmMobileRuntime — not platform/transports/*.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SCAN_DIRS = [
    ROOT / "AstroApp" / "src" / "platform" / "transports",
    ROOT / "AstroApp" / "src" / "engine" / "transport",
    ROOT / "AstroApp" / "src" / "platform" / "installerBoot.ts",
    ROOT / "AstroApp" / "src" / "platform" / "runtimeEntry.ts",
]

FORBIDDEN = [
    (re.compile(r"\bDate\.now\s*\("), "system clock for engine ops"),
    (re.compile(r"\bresolveEngineAtomicTime\b"), "time derivation"),
    (re.compile(r"\bcalendarProjection\b"), "calendar projection"),
    (re.compile(r"\bnormalizeContractInput\b"), "contract normalization"),
    (re.compile(r"\bgetObservatory\b"), "observatory assembly"),
    (re.compile(r"\bbuild_live_output\b"), "cosmology pipeline"),
]


def scan() -> list[dict[str, str]]:
    violations: list[dict[str, str]] = []
    files: list[Path] = []
    for target in SCAN_DIRS:
        if target.is_file():
            files.append(target)
        elif target.is_dir():
            files.extend(target.rglob("*.ts"))

    for path in files:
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
        print(json.dumps({"error": "INSTALLER_TRANSPORT_LINT_FAILED", "details": violations}, indent=2), file=sys.stderr)
        return 1
    print("INSTALLER_TRANSPORT_LINT_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
