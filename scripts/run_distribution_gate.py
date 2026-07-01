#!/usr/bin/env python3
"""Distribution hardening gate — build, sign, verify (Phase 6)."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _run(cmd: list[str]) -> int:
    print(f"\n>> {' '.join(cmd)}")
    proc = subprocess.run(cmd, cwd=ROOT, shell=False)
    return proc.returncode


def main() -> int:
    steps = [
        ("build_aevaran_distribution", [sys.executable, "scripts/build_aevaran_distribution.py"]),
        ("sign_distribution", [sys.executable, "scripts/sign_distribution.py"]),
        ("verify_distribution_integrity", [sys.executable, "scripts/verify_distribution_integrity.py"]),
    ]

    for name, cmd in steps:
        if _run(cmd) != 0:
            print(f"\nDISTRIBUTION_GATE_FAILED at {name}", file=sys.stderr)
            return 1

    print("\nDISTRIBUTION_GATE_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
