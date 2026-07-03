#!/usr/bin/env python3
"""Phase 8 device simulation + installer manifest gate."""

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
        ("installer_transport_lint", [sys.executable, "scripts/installer_transport_lint.py"], ROOT),
        ("build_installer_manifests", [sys.executable, "scripts/build_installer_manifests.py"], ROOT),
        ("device_simulation_harness", [sys.executable, "tests/simulation/aevaran_device_simulation_harness.py"], ROOT),
        ("device_parity_ts", ["npm", "run", "test:device-parity"], ASTROAPP),
    ]

    for name, cmd, cwd in steps:
        if _run(cmd, cwd=cwd) != 0:
            print(f"\nDEVICE_SIMULATION_GATE_FAILED at {name}", file=sys.stderr)
            return 1

    print("\nDEVICE_SIMULATION_GATE_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
