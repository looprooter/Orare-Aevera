#!/usr/bin/env python3
"""CI release readiness gate (Phase 25.C6 / 26B — build_release_all only)."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run_gate(*, full_build: bool = False, skip_build: bool = False) -> int:
    print("=== Orae Aevara CI Release Gate (C6/C7) ===\n")

    if full_build and not skip_build:
        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "build_release_all.py")],
            cwd=ROOT,
            check=False,
        )
        if proc.returncode != 0:
            print("\nCI_RELEASE_GATE: FAIL (build_release_all)")
            return proc.returncode
    elif not skip_build:
        proc = subprocess.run(
            [
                sys.executable,
                str(ROOT / "scripts" / "build_release_all.py"),
                "--skip-windows",
                "--skip-linux",
                "--skip-android",
                "--skip-ios",
                "--skip-gate",
            ],
            cwd=ROOT,
            check=False,
        )
        if proc.returncode != 0:
            print("\nCI_RELEASE_GATE: FAIL (core build)")
            return proc.returncode

    tests = [
        "tests/test_cross_platform_parity_c6.py",
        "tests/test_release_integrity_c6.py",
        "tests/test_wasm_parity_c4.py",
        "tests/test_mobile_wasm_c5.py",
        "tests/test_installer_c7.py",
        "tests/test_phase26c_p0_universal_wasm.py",
    ]
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", *tests, "-q"],
        cwd=ROOT,
        check=False,
    )
    if proc.returncode != 0:
        print("\nCI_RELEASE_GATE: FAIL (parity/integrity tests)")
        return proc.returncode

    print("\nCI_RELEASE_GATE: PASS")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Orae Aevara release CI gate")
    parser.add_argument(
        "--full-build",
        action="store_true",
        help="Run complete build_release_all (slow, platform-specific)",
    )
    parser.add_argument(
        "--skip-build",
        action="store_true",
        help="Only run validation tests against existing artifacts",
    )
    args = parser.parse_args()
    return run_gate(full_build=args.full_build, skip_build=args.skip_build)


if __name__ == "__main__":
    raise SystemExit(main())
