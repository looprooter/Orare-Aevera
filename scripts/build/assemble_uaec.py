#!/usr/bin/env python3
"""Assemble UAEC unified bundle and mirror to Expo assets (Phase 03)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from buildlib.uaec import assemble_unified_bundle, mirror_unified_to_expo


def main() -> int:
    parser = argparse.ArgumentParser(description="Assemble UAEC unified artifact bundle")
    parser.add_argument(
        "--mirror-expo",
        action="store_true",
        default=True,
        help="Mirror unified bundle to AstroApp/assets (default: true)",
    )
    parser.add_argument(
        "--no-mirror-expo",
        action="store_true",
        help="Skip Expo mirror step",
    )
    args = parser.parse_args()
    try:
        assemble_unified_bundle()
        if not args.no_mirror_expo:
            mirror_unified_to_expo()
    except (FileNotFoundError, OSError) as exc:
        print(f"UAEC_ASSEMBLE_FAILED: {exc}", file=sys.stderr)
        return 1
    print("UAEC_ASSEMBLE_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
