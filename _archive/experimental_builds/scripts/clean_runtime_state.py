#!/usr/bin/env python3
"""Phase CLEAN-11 — purge runtime-generated caches (never source or build trees)."""

from __future__ import annotations

import argparse
import glob
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _targets() -> list[Path]:
    local = os.environ.get("LOCALAPPDATA", "")
    roaming = os.environ.get("APPDATA", "")
    temp = os.environ.get("TEMP", "")

    fixed: list[Path] = []
    if local:
        fixed.append(Path(local) / "OraeAevara")
    if roaming:
        fixed.append(Path(roaming) / "OraeAevara")

    globs: list[str] = []
    if temp:
        globs.extend(
            [
                str(Path(temp) / "orae*"),
                str(Path(temp) / "expo*"),
                str(Path(temp) / "metro*"),
                str(Path(temp) / "tauri*"),
            ]
        )

    resolved: list[Path] = []
    for path in fixed:
        if path.exists():
            resolved.append(path)
    for pattern in globs:
        for match in glob.glob(pattern):
            p = Path(match)
            if p.exists():
                resolved.append(p)

    # Orphan wasm engine artifacts in temp/user caches only
    for base in (Path(temp) if temp else None, Path(local) if local else None):
        if base and base.is_dir():
            for path in base.rglob("orae_engine_wasm-*"):
                resolved.append(path)

    # De-dupe preserving order
    seen: set[str] = set()
    unique: list[Path] = []
    for path in resolved:
        key = str(path.resolve()).lower()
        if key not in seen:
            seen.add(key)
            unique.append(path)
    return unique


def _delete_path(path: Path) -> None:
    if path.is_dir():
        shutil.rmtree(path)
    elif path.is_file():
        path.unlink()


def main() -> int:
    parser = argparse.ArgumentParser(description="Purge Orae Aevara runtime-generated cache artifacts")
    parser.add_argument("--dry-run", action="store_true", help="List targets only")
    parser.add_argument(
        "--force",
        action="store_true",
        help="Required to perform deletion (ignored with --dry-run)",
    )
    args = parser.parse_args()

    targets = _targets()
    if not targets:
        print("No runtime cache targets found.")
        return 0

    for path in targets:
        rel = path
        print(f"{'would remove' if args.dry_run else 'removing'}: {rel}")

    if args.dry_run:
        print(f"\nDry run complete — {len(targets)} target(s).")
        return 0

    if not args.force:
        print("\nRefusing to delete without --force", file=sys.stderr)
        return 2

    for path in targets:
        _delete_path(path)
    print(f"\nRemoved {len(targets)} runtime cache target(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
