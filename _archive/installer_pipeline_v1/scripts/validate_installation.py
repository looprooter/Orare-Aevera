#!/usr/bin/env python3
"""Phase CLEAN-11 — validate staged or installed Orae Aevara package tree."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from release.install_manifest import validate_staged_installation


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate Orae Aevara installation/staging tree")
    parser.add_argument(
        "package_root",
        type=Path,
        nargs="?",
        default=ROOT / "dist" / "OraeAevara_staging",
        help="Package or install root to validate",
    )
    args = parser.parse_args()
    root = args.package_root.resolve()
    if not root.is_dir():
        print(f"validation failed: missing package root {root}", file=sys.stderr)
        return 1

    errors = validate_staged_installation(root)
    if errors:
        print("installation validation failed:", file=sys.stderr)
        for err in errors:
            print(f"  x {err}", file=sys.stderr)
        return 1

    print(f"installation validation PASS: {root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
