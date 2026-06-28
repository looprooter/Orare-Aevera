#!/usr/bin/env python3
"""
DEPRECATED (Phase 26B): use scripts/build_release_all.py instead.

Thin wrapper retained for backward-compatible CI references.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    warnings.warn(
        "build_all_platforms.py is deprecated — use scripts/build_release_all.py (Phase 26B)",
        DeprecationWarning,
        stacklevel=1,
    )
    parser = argparse.ArgumentParser(description="[DEPRECATED] Build all Orae Aevara release artifacts")
    parser.add_argument("--skip-wasm", action="store_true")
    parser.add_argument("--skip-mobile", action="store_true")
    parser.add_argument("--skip-frontend", action="store_true")
    parser.add_argument("--skip-windows", action="store_true")
    parser.add_argument("--skip-linux", action="store_true")
    parser.add_argument("--skip-tauri", action="store_true", help="ignored — use build_release_all")
    parser.add_argument("--skip-parity", action="store_true", help="ignored — gate runs in build_release_all")
    args = parser.parse_args()

    cmd = [sys.executable, str(ROOT / "scripts" / "build_release_all.py"), "--skip-gate"]
    if args.skip_wasm:
        cmd.append("--skip-wasm")
    if args.skip_mobile:
        cmd.append("--skip-mobile")
    if args.skip_frontend:
        cmd.append("--skip-frontend")
    if args.skip_windows:
        cmd.append("--skip-windows")
    if args.skip_linux:
        cmd.append("--skip-linux")
    if args.skip_tauri:
        pass
    if args.skip_parity:
        pass

    return subprocess.run(cmd, cwd=ROOT).returncode


if __name__ == "__main__":
    raise SystemExit(main())
