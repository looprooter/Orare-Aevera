#!/usr/bin/env python3
"""Assemble Executable Runtime Bundle and stage shell targets (OBS-3C / OBS-3G2-B)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from buildlib.runtime_bundle import (
    RuntimeBundleBuilder,
    ShellTarget,
    assemble_runtime_bundle,
    assert_shell_bundle_parity,
    stage_all_shell_bundles,
)


def main() -> int:
    parser = argparse.ArgumentParser(description="Assemble Orae Runtime Bundle (OBS-3C)")
    parser.add_argument(
        "--shell",
        choices=[s.value for s in ShellTarget if s != ShellTarget.CANONICAL],
        help="Stage a single shell target after assembly",
    )
    parser.add_argument(
        "--parity-check",
        action="store_true",
        help="Verify Expo/web/desktop bundles match canonical tree hash",
    )
    parser.add_argument(
        "--no-rebuild",
        action="store_true",
        help="Reuse existing canonical tree when present (default: wipe and rebuild)",
    )
    parser.add_argument(
        "--stage-only",
        action="store_true",
        help="Stage shells from existing canonical bundle without assembling",
    )
    args = parser.parse_args()

    try:
        if args.stage_only:
            if args.shell:
                RuntimeBundleBuilder().stage_shell_bundle(ShellTarget(args.shell))
            else:
                stage_all_shell_bundles()
        elif args.shell:
            assemble_runtime_bundle(rebuild=not args.no_rebuild)
            RuntimeBundleBuilder().stage_shell_bundle(ShellTarget(args.shell))
        else:
            assemble_runtime_bundle(rebuild=not args.no_rebuild)
            stage_all_shell_bundles()
        if args.parity_check:
            assert_shell_bundle_parity()
    except (FileNotFoundError, RuntimeError) as exc:
        print(f"RUNTIME_BUNDLE_FAILED: {exc}", file=sys.stderr)
        return 1

    print("RUNTIME_BUNDLE_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
