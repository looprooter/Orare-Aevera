#!/usr/bin/env python3
"""Phase 9 real device validation gate."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASTROAPP = ROOT / "AstroApp"


def _run(cmd: list[str], *, cwd: Path | None = None) -> int:
    print(f"\n>> {' '.join(cmd)}")
    if sys.platform == "win32" and cmd and cmd[0] == "npm":
        cmd = ["npm.cmd", *cmd[1:]]
    return subprocess.run(cmd, cwd=cwd or ROOT, shell=False).returncode


def main() -> int:
    steps: list[tuple[str, list[str], Path | None]] = [
        ("export_device_reports", ["npm", "run", "export:device-reports"], ASTROAPP),
        (
            "real_device_validation_harness",
            [sys.executable, "tests/device/aevaran_real_device_validation_harness.py"],
            ROOT,
        ),
    ]

    for name, cmd, cwd in steps:
        if _run(cmd, cwd=cwd) != 0:
            print(f"\nREAL_DEVICE_GATE_FAILED at {name}", file=sys.stderr)
            return 1

    print("\nREAL_DEVICE_GATE_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
