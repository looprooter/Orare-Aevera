#!/usr/bin/env python3
"""Update channel CI gate — Phase 7."""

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
    proc = subprocess.run(cmd, cwd=cwd or ROOT, shell=False)
    return proc.returncode


def main() -> int:
    steps: list[tuple[str, list[str], Path | None]] = [
        ("verify_release_certification", [sys.executable, "scripts/verify_release_certification.py", "--skip-gate-subprocess"], ROOT),
        ("verify_distribution_integrity", [sys.executable, "scripts/verify_distribution_integrity.py"], ROOT),
        ("sync_version_registry", [sys.executable, "scripts/sync_version_registry.py"], ROOT),
        ("verify_update_channel_integrity", [sys.executable, "scripts/verify_update_channel_integrity.py"], ROOT),
        ("contract_frozen", [sys.executable, "scripts/run_contract_frozen.py"], ROOT),
        ("contract_parity", ["npm", "run", "test:contract-parity"], ASTROAPP),
    ]

    for name, cmd, cwd in steps:
        code = _run(cmd, cwd=cwd)
        if code != 0:
            print(f"\nUPDATE_CHANNEL_GATE_FAILED at {name}", file=sys.stderr)
            return code

    print("\nUPDATE_CHANNEL_GATE_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
