#!/usr/bin/env python3
"""Phase 10.9G — Locked Aevaran installer integrity gate."""

from __future__ import annotations

import argparse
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
    parser = argparse.ArgumentParser(description="Phase 10.9G installer integrity validation")
    parser.add_argument(
        "--rebuild-state",
        action="store_true",
        help="Regenerate aevara_state.lock.json before validation",
    )
    parser.add_argument(
        "--with-installer-staging",
        action="store_true",
        help="Run windows installer protocol validation when staging exists",
    )
    args = parser.parse_args()

    if args.rebuild_state:
        code = _run([sys.executable, "scripts/generate_aevara_state.py"])
        if code != 0:
            print("\nPHASE_10_9G_FAILED at generate_aevara_state", file=sys.stderr)
            return code
        code = _run([sys.executable, "scripts/update_contract_freeze.py"])
        if code != 0:
            print("\nPHASE_10_9G_FAILED at update_contract_freeze", file=sys.stderr)
            return code

    print("=== Phase 10.9G — temporal proof chain (10.9F) ===")
    code = _run([sys.executable, "scripts/run_phase_10_9f_validation.py"])
    if code != 0:
        print("\nPHASE_10_9G_FAILED at phase_10_9f", file=sys.stderr)
        return code

    print("\n=== Phase 10.9G — temporal state fingerprint ===")
    code = _run([sys.executable, "scripts/generate_aevara_state.py", "--verify-only"])
    if code != 0:
        print("\nPHASE_10_9G_FAILED at aevara_state_verify", file=sys.stderr)
        return code

    sys.path.insert(0, str(ROOT))
    from release.aevara_state import assert_aevara_state_locked, load_aevara_state_lock

    state = assert_aevara_state_locked()
    print(f"  ok temporal_fingerprint {state['temporal_fingerprint_sha256'][:16]}…")
    print(f"  ok wasm_sha256             {state['wasm_sha256'][:16]}…")

    print("\n=== Phase 10.9G — contract integrity (fingerprint in freeze lock) ===")
    from scripts.contract_integrity import verify_integrity

    integrity = verify_integrity()
    if not integrity["ok"]:
        for mismatch in integrity["mismatches"]:
            print(f"  FAIL {mismatch['field']}", file=sys.stderr)
        print("\nPHASE_10_9G_FAILED at contract_integrity", file=sys.stderr)
        return 1
    print("  ok contract.freeze.lock.json includes temporal fingerprint")

    print("\n=== Phase 10.9G — installer binding tests ===")
    code = _run(["npm", "run", "test:phase-10-9g-installer-binding"], cwd=ASTROAPP)
    if code != 0:
        print("\nPHASE_10_9G_FAILED at installer_binding_tests", file=sys.stderr)
        return code

    if args.with_installer_staging:
        staging = ROOT / "dist" / "OraeAevara_staging"
        if staging.is_dir():
            code = _run(
                [sys.executable, "scripts/validate_windows_installer_protocol.py", "--staging-only"],
            )
            if code != 0:
                print("\nPHASE_10_9G_FAILED at windows_installer_staging", file=sys.stderr)
                return code
        else:
            print("  skip installer staging (dist/OraeAevara_staging not present)")

    lock = load_aevara_state_lock()
    print(f"\n  locked state certified_at: {lock.get('certified_at')}")
    print("\nPHASE_10_9G_VALIDATION_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
