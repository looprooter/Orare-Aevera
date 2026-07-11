#!/usr/bin/env python3
"""
OBS-3G2 Phase 4 — Runtime Invariants Suite runner.

Delegates to AstroApp/tests/runtime_invariants/run_all.ts (same architectural suite).
Does not run during normal builds — invoke explicitly or via CI.

Usage:
  poetry run python scripts/runtime_invariants.py
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASTRO = ROOT / "AstroApp"
ENTRY = ASTRO / "tests" / "runtime_invariants" / "run_all.ts"


def main() -> int:
    if not ENTRY.is_file():
        print(f"Runtime invariants entry missing: {ENTRY}", file=sys.stderr)
        return 2

    npx = shutil.which("npx") or shutil.which("npx.cmd")
    if not npx:
        print("npx not found — install Node.js to run Runtime Invariants", file=sys.stderr)
        return 2

    cmd = [npx, "tsx", str(ENTRY.relative_to(ASTRO))]
    print("Running Orae Runtime Invariants Suite...")
    print(f"  cwd: {ASTRO}")
    print(f"  cmd: {' '.join(cmd)}")
    print()
    env = os.environ.copy()
    proc = subprocess.run(cmd, cwd=str(ASTRO), env=env)
    return int(proc.returncode)


if __name__ == "__main__":
    raise SystemExit(main())
