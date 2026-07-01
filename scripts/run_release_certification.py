#!/usr/bin/env python3
"""Final release certification gate — contract frozen + certificate + distribution lock."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _run(cmd: list[str], *, cwd: Path | None = None) -> int:
    print(f"\n>> {' '.join(cmd)}")
    if sys.platform == "win32" and cmd and cmd[0] == "npm":
        cmd = ["npm.cmd", *cmd[1:]]
    proc = subprocess.run(cmd, cwd=cwd or ROOT, shell=False)
    return proc.returncode


def main() -> int:
    steps: list[tuple[str, list[str], Path | None]] = [
        ("contract_frozen", [sys.executable, "scripts/run_contract_frozen.py"], ROOT),
        ("generate_release_certification", [sys.executable, "scripts/generate_release_certification.py"], ROOT),
        (
            "verify_release_certification",
            [sys.executable, "scripts/verify_release_certification.py", "--skip-gate-subprocess"],
            ROOT,
        ),
    ]

    for name, cmd, cwd in steps:
        code = _run(cmd, cwd=cwd)
        if code != 0:
            print(f"\nRELEASE_CERTIFICATION_GATE_FAILED at {name}", file=sys.stderr)
            return code

    print("\nRELEASE_CERTIFICATION_GATE_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
