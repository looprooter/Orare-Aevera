#!/usr/bin/env python3
"""
Phase 20.7 / 25.C7 / 26B — build Orae Aevara release bundle.

DEPRECATED entry point — prefer scripts/build_release_all.py for full cross-platform release.
Delegates to build_windows_installer for Windows portable/installer output.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from build_windows_installer import build_windows_installer


def main() -> int:
    parser = argparse.ArgumentParser(description="Build Orae Aevara release bundle")
    parser.add_argument("--force-embedded", action="store_true")
    parser.add_argument("--skip-installer", action="store_true")
    args = parser.parse_args()
    try:
        build_windows_installer(
            force_embedded=args.force_embedded,
            skip_installer=args.skip_installer,
        )
    except Exception as exc:  # noqa: BLE001
        print(f"Release build failed: {exc}", file=sys.stderr)
        return 1
    print("\nRelease build complete.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

