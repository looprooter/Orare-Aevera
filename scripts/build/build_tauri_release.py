#!/usr/bin/env python3
"""Phase CLEAN-14 — build and stage minimal Tauri desktop runtime."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "build"))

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
        help="Reuse existing Tauri binary without recompiling",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Override output directory (default: dist/artifacts/desktop)",
    )
    args = parser.parse_args()

    try:
        binary = build_tauri_release(stage_only=args.stage_only)
        stage_desktop_tauri_tree(
            args.output_dir or desktop_tauri_output_dir(),
            binary=binary,
            stage_only=args.stage_only,
        )
    except Exception as exc:  # noqa: BLE001
        print(f"BUILD_TAURI_RELEASE_FAILED: {exc}", file=sys.stderr)
        return 1

    print("BUILD_TAURI_RELEASE_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
