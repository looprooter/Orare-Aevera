#!/usr/bin/env python3
"""Phase CLEAN-11 — archive legacy install trees (move, do not delete)."""

from __future__ import annotations

import argparse
import shutil
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ARCHIVE_ROOT = ROOT / "_archive" / "legacy_runtime"

LEGACY_CANDIDATES = [
    Path(r"C:\Program Files\Orae Aevara"),
    ROOT / "dist" / "test_install_clean",
    ROOT / "dist" / "desktop-tauri",
    ROOT / "dist" / "OraeAevara_staging",
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Archive legacy Orae Aevara install/runtime trees")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--force", action="store_true", help="Required to move paths")
    args = parser.parse_args()

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    moved = 0

    for src in LEGACY_CANDIDATES:
        if not src.exists():
            continue
        dest = ARCHIVE_ROOT / stamp / src.name
        print(f"{'would archive' if args.dry_run else 'archiving'}: {src} -> {dest}")
        if args.dry_run:
            moved += 1
            continue
        if not args.force:
            print("Refusing to archive without --force")
            return 2
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.exists():
            shutil.rmtree(dest)
        shutil.move(str(src), str(dest))
        moved += 1

    print(f"\n{'Would archive' if args.dry_run else 'Archived'} {moved} path(s) under {ARCHIVE_ROOT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
