"""Stage embedded Python engine assets for Android release builds (Phase 25.1)."""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / "AstroApp" / "assets" / "orae-engine-stage"
ENGINE_DIRS = ("engine", "CALENDAR", "COSMOLOGY", "DATA")


def stage(*, output: Path, slim: bool) -> None:
    output.mkdir(parents=True, exist_ok=True)
    marker = output / "README.txt"
    marker.write_text(
        "Staged engine tree copied at build time.\n"
        "Release APK extracts this to filesDir/orae-engine/runtime.\n",
        encoding="utf-8",
    )
    for name in ENGINE_DIRS:
        src = ROOT / name
        if not src.is_dir():
            print(f"warning: missing {name}/ — skipping")
            continue
        dest = output / name
        if dest.exists():
            shutil.rmtree(dest)
        ignore = shutil.ignore_patterns("__pycache__", "*.pyc") if slim else None
        shutil.copytree(src, dest, ignore=ignore)
        print(f"  staged {name}/")


def main() -> int:
    parser = argparse.ArgumentParser(description="Stage Orae engine files for mobile release")
    parser.add_argument("--output", type=Path, default=STAGE)
    parser.add_argument("--slim", action="store_true", help="Omit __pycache__")
    args = parser.parse_args()
    print(f"Staging engine assets -> {args.output.relative_to(ROOT)}")
    stage(output=args.output.resolve(), slim=args.slim)
    print("Done. Wire extraction in native bootstrap before shipping production APK.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
