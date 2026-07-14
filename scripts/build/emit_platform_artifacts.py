#!/usr/bin/env python3
"""BUILD_GRAPH — emit platform artifacts (Phase E).

Consumes already-built host binaries / mobile package inputs.
Never rebuilds Runtime Bundle, Calendar, or COSMOLOGY.
Never creates release packages.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from buildlib.platform_artifacts import (  # noqa: E402
    PlatformArtifactError,
    emit_platform_artifacts,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Emit certified platform artifacts under dist/artifacts/platforms/. "
            "Adapter layer only — desktop + optional mobile registration."
        )
    )
    parser.add_argument("--require-windows", action="store_true")
    parser.add_argument("--require-linux", action="store_true")
    parser.add_argument("--require-macos", action="store_true")
    parser.add_argument("--require-android", action="store_true")
    parser.add_argument("--require-ios", action="store_true")
    parser.add_argument("--linux-source", type=Path)
    parser.add_argument("--macos-source", type=Path)
    parser.add_argument("--windows-source", type=Path)
    parser.add_argument("--android-apk", type=Path)
    parser.add_argument("--android-aab", type=Path)
    parser.add_argument("--ios-app", type=Path)
    parser.add_argument("--ios-ipa", type=Path)
    parser.add_argument(
        "--desktop-only",
        action="store_true",
        help="Skip mobile registration even if env sources are set",
    )
    args = parser.parse_args(argv)

    try:
        result = emit_platform_artifacts(
            windows_source=args.windows_source,
            linux_source=args.linux_source,
            macos_source=args.macos_source,
            android_apk=args.android_apk,
            android_aab=args.android_aab,
            ios_app=args.ios_app,
            ios_ipa=args.ios_ipa,
            require_windows=args.require_windows,
            require_linux=args.require_linux,
            require_macos=args.require_macos,
            require_android=args.require_android,
            require_ios=args.require_ios,
            include_mobile=not args.desktop_only,
        )
    except PlatformArtifactError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    print("PLATFORM_ARTIFACTS_OK")
    print(f"index={result.index_path}")
    if result.matrix_path is not None:
        print(f"matrix={result.matrix_path}")
    for role in result.all_roles:
        if role in result.records:
            record = result.records[role]
            digest = record.sha256 or record.manifest_sha256 or "-"
            print(f"  {role}: {record.path} ({digest[:12]}…)")
        else:
            entry = result.mobile_entries[role]
            digest = entry.get("manifest_sha256") or entry.get("sha256") or "-"
            print(f"  {role}: {entry.get('path')} ({str(digest)[:12]}…)")
    if not result.all_roles:
        print("  (no platform artifacts emitted — host sources unavailable)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
