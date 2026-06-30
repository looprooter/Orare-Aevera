#!/usr/bin/env python3
"""Phase 26D.1 — build and stage self-contained Tauri desktop runtime."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from release.installer_seal import verify_installer_seal
from tauri_bundle import (
    build_tauri_release,
    desktop_tauri_output_dir,
    stage_desktop_tauri_tree,
)


def main() -> int:
    parser = argparse.ArgumentParser(description="Build and stage Tauri desktop release bundle")
    parser.add_argument(
        "--stage-only",
        action="store_true",
        help=(
            "Stage from existing validated Tauri binary (no compile). "
            "Fails if frontend provenance requires a rebuild."
        ),
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Override output directory (default: dist/desktop-tauri)",
    )
    args = parser.parse_args()

    try:
        binary = build_tauri_release(stage_only=args.stage_only)
        out = stage_desktop_tauri_tree(
            args.output_dir or desktop_tauri_output_dir(),
            binary=binary,
            stage_only=args.stage_only,
        )
        errors = verify_installer_seal(out)
        if errors:
            print("Desktop Tauri verification failed:", file=sys.stderr)
            for err in errors:
                print(f"  x {err}", file=sys.stderr)
            return 1
    except Exception as exc:  # noqa: BLE001
        print(f"BUILD_TAURI_RELEASE_FAILED: {exc}", file=sys.stderr)
        return 1

    print("BUILD_TAURI_RELEASE_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
