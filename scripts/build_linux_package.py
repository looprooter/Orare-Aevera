#!/usr/bin/env python3
"""Phase 23 — build Orae Aevara Linux runtime package."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from linux_package_common import build_linux_package  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Build Orae Aevara Linux runtime package")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=ROOT / "dist" / "OraeAevara_linux",
    )
    parser.add_argument("--python", dest="python_bin", default=None)
    args = parser.parse_args()
    build_linux_package(output_dir=args.output_dir, python_bin=args.python_bin)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
