#!/usr/bin/env python3
"""
Launcher release lock verification (Phase 5M-3).

Validates dist/artifacts/desktop/release.lock.json against the executable
about to launch. Exit 0 on success, non-zero on failure.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from buildlib.dist_layout import ARTIFACT_DESKTOP
from buildlib.release_lock import (
    RELEASE_LOCK_FILENAME,
    ReleaseLockError,
    assert_release_lock_for_launch,
    validate_release_lock_for_launch,
)


def _default_exe(package_root: Path) -> Path | None:
    name = "OraeAevara.exe" if sys.platform == "win32" else "OraeAevara"
    candidates = (
        package_root / "tauri" / name,
        package_root / "dist" / "artifacts" / "desktop" / "tauri" / name,
        ARTIFACT_DESKTOP / "tauri" / name,
    )
    for path in candidates:
        if path.is_file():
            return path
    return None


def _default_lock(package_root: Path, exe_path: Path | None) -> Path:
    if exe_path is not None:
        desktop_root = exe_path.parent.parent
        candidate = desktop_root / RELEASE_LOCK_FILENAME
        if candidate.is_file():
            return candidate
    for root in (package_root / "dist" / "artifacts" / "desktop", ARTIFACT_DESKTOP):
        candidate = root / RELEASE_LOCK_FILENAME
        if candidate.is_file():
            return candidate
    return package_root / "dist" / "artifacts" / "desktop" / RELEASE_LOCK_FILENAME


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify release.lock.json before desktop launch")
    parser.add_argument("--package-root", type=Path, default=ROOT)
    parser.add_argument("--exe", type=Path, default=None, help="Path to OraeAevara executable")
    parser.add_argument("--lock", type=Path, default=None, help="Path to release.lock.json")
    args = parser.parse_args()

    package_root = args.package_root.resolve()
    exe = args.exe.resolve() if args.exe else _default_exe(package_root)
    lock = args.lock.resolve() if args.lock else _default_lock(package_root, exe)

    print(f"release lock: {lock}")
    if exe is not None:
        print(f"executable:   {exe}")
    else:
        print("executable:   MISSING", file=sys.stderr)

    if exe is None:
        print("error: executable not found — cannot verify release lock", file=sys.stderr)
        return 2

    errors = validate_release_lock_for_launch(lock, exe_path=exe)
    if errors:
        print("RELEASE_LOCK_VERIFY_FAILED", file=sys.stderr)
        for err in errors:
            print(f"  x {err}", file=sys.stderr)
        return 1

    try:
        assert_release_lock_for_launch(lock, exe_path=exe)
    except ReleaseLockError as exc:
        print(f"RELEASE_LOCK_VERIFY_FAILED: {exc}", file=sys.stderr)
        return 1

    record = json.loads(lock.read_text(encoding="utf-8"))
    print("RELEASE_LOCK_VERIFY_OK")
    print(f"  release_id: {record.get('release_id', 'unknown')}")
    print(f"  engine_sha256: {(record.get('wasm') or {}).get('engine_sha256', 'unknown')}")
    print(
        f"  cosmology_bundle_sha256: "
        f"{(record.get('cosmology') or {}).get('bundle_sha256', 'unknown')}"
    )
    print(f"  entry_bundle: {(record.get('frontend') or {}).get('entry_bundle', 'unknown')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
