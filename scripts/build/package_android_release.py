#!/usr/bin/env python3
"""REL-3C — Android release packaging CLI.

Consumes platform_artifacts.android.application_package → APK/AAB.
Distinct from build_android_release.py (BUILD_GRAPH registrar).
Never rebuilds science / BUILD_GRAPH. No Play Store upload / production signing.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

_SCRIPTS = Path(__file__).resolve().parents[1]
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))

from releng.android.apk import (  # noqa: E402
    AndroidCapabilityError,
    AndroidPackageError,
    build_android_aab,
    build_android_apk,
)
from releng.common.paths import to_repo_relative  # noqa: E402
from releng.common.validation import PackagingGateError  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Package Android APK/AAB from a Release Snapshot. "
            "Does not call build_project.py or rebuild science. "
            "Does not replace BUILD_GRAPH build_android_release.py."
        )
    )
    parser.add_argument(
        "--snapshot-id",
        help="Release Snapshot ID under dist/release/snapshots/<id>/",
    )
    parser.add_argument(
        "--snapshot-path",
        type=Path,
        help="Path to snapshot_manifest.json (dev/test override)",
    )
    parser.add_argument(
        "--format",
        choices=("apk", "aab"),
        default="apk",
        help="Package format (default: apk)",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Overwrite an existing package at the output path",
    )
    parser.add_argument(
        "--allow-uncertified",
        action="store_true",
        help="Allow non-PASS Runtime certification (engineering track only)",
    )
    args = parser.parse_args(argv)

    if not args.snapshot_id and not args.snapshot_path:
        parser.error("one of --snapshot-id or --snapshot-path is required")

    snapshot_id = args.snapshot_id
    snapshot_path = args.snapshot_path
    if snapshot_path is not None and snapshot_id is None:
        snapshot_id = snapshot_path.parent.name

    if not snapshot_id:
        parser.error("could not determine snapshot id")

    try:
        if args.format == "aab":
            result = build_android_aab(
                snapshot_id,
                snapshot_manifest_path=snapshot_path,
                require_certified=not args.allow_uncertified,
                force=args.force,
            )
            label = "ANDROID_AAB_OK"
        else:
            result = build_android_apk(
                snapshot_id,
                snapshot_manifest_path=snapshot_path,
                require_certified=not args.allow_uncertified,
                force=args.force,
            )
            label = "ANDROID_APK_OK"
    except (
        AndroidPackageError,
        AndroidCapabilityError,
        PackagingGateError,
        ValueError,
    ) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    print(label)
    print(f"format={args.format}")
    print(f"snapshot_id={result.snapshot.snapshot_id}")
    print(f"package={to_repo_relative(result.package_path)}")
    print(f"package_sha256={result.package_sha256}")
    print(f"manifest={to_repo_relative(result.manifest_path)}")
    print(
        "NOTE: unsigned development package (REL-3C) — "
        "not an official signed release"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
