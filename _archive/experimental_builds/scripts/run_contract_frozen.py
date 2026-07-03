#!/usr/bin/env python3
"""CI gate: contract freeze + parity + transport lint + WASM replay tests."""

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
        ("wasm_transport_lint", [sys.executable, "scripts/wasm_transport_lint.py"], ROOT),
        ("convenience_drift_scan", [sys.executable, "scripts/convenience_drift_scan.py"], ROOT),
        ("verify_contract_integrity", [sys.executable, "scripts/verify_contract_integrity.py"], ROOT),
        ("verify_golden_reproducibility", [sys.executable, "scripts/verify_golden_reproducibility.py"], ROOT),
        ("verify_contract_parity", [sys.executable, "scripts/verify_contract_parity.py"], ROOT),
        ("parity_snapshot", [sys.executable, "scripts/parity_snapshot.py"], ROOT),
        ("test_contract_parity", ["npm", "run", "test:contract-parity"], ASTROAPP),
        ("test_strict_contract", ["npm", "run", "test:strict-contract"], ASTROAPP),
        ("test_temporal_firewall", ["npm", "run", "test:temporal-firewall"], ASTROAPP),
        ("test_phase_10_9f_e2e", ["npm", "run", "test:phase-10-9f-e2e-temporal"], ASTROAPP),
        ("generate_aevara_state_verify", [sys.executable, "scripts/generate_aevara_state.py", "--verify-only"], ROOT),
        ("test_phase_10_9g_installer_binding", ["npm", "run", "test:phase-10-9g-installer-binding"], ASTROAPP),
    ]

    for name, cmd, cwd in steps:
        code = _run(cmd, cwd=cwd)
        if code != 0:
            print(f"\nCONTRACT_FROZEN_FAILED at {name}", file=sys.stderr)
            return code

    report_code = _run(
        [sys.executable, "scripts/aevaran_release_report.py", "--skip-gates"],
        cwd=ROOT,
    )
    if report_code != 0:
        print("\nCONTRACT_FROZEN_FAILED at aevaran_release_report", file=sys.stderr)
        return report_code

    print("\nCONTRACT_FROZEN_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
