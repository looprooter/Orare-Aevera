#!/usr/bin/env python3
"""REL-2B — Windows release builder (thin CLI).

Formats:
  portable  — ZIP (REL-2B.1)
  installer — Inno Setup .exe (REL-2B.2)

Consumes a Release Snapshot. Never rebuilds science / BUILD_GRAPH.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Ensure scripts/ is importable when invoked as a file path.
_SCRIPTS = Path(__file__).resolve().parents[1]
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))

from releng.common.paths import to_repo_relative  # noqa: E402
from releng.common.validation import PackagingGateError  # noqa: E402
from releng.windows.installer import (  # noqa: E402
    WindowsInstallerError,
    build_windows_installer,
)
from releng.windows.portable import (  # noqa: E402
    WindowsPortableError,
    build_windows_portable,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Build a Windows package from a Release Snapshot "
            "(portable ZIP and/or Inno installer). "
            "Does not call build_project.py or rebuild science."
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
        choices=("portable", "installer"),
        default=None,
        help="Package format (default: portable unless --installer is set)",
    )
    parser.add_argument(
        "--installer",
        action="store_true",
        help="Shorthand for --format installer",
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

    if args.format and args.installer and args.format != "installer":
        parser.error("--installer conflicts with --format portable")

    fmt = args.format or ("installer" if args.installer else "portable")

    snapshot_id = args.snapshot_id
    snapshot_path = args.snapshot_path
    if snapshot_path is not None and snapshot_id is None:
        snapshot_id = snapshot_path.parent.name

    if not snapshot_id:
        parser.error("could not determine snapshot id")

    try:
        if fmt == "portable":
            result = build_windows_portable(
                snapshot_id,
                snapshot_manifest_path=snapshot_path,
                require_certified=not args.allow_uncertified,
                force=args.force,
            )
            label = "WINDOWS_PORTABLE_OK"
        else:
            result = build_windows_installer(
                snapshot_id,
                snapshot_manifest_path=snapshot_path,
                require_certified=not args.allow_uncertified,
                force=args.force,
            )
            label = "WINDOWS_INSTALLER_OK"
    except (
        WindowsPortableError,
        WindowsInstallerError,
        PackagingGateError,
        ValueError,
    ) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    print(label)
    print(f"format={fmt}")
    print(f"snapshot_id={result.snapshot.snapshot_id}")
    print(f"package={to_repo_relative(result.package_path)}")
    print(f"package_sha256={result.package_sha256}")
    print(f"manifest={to_repo_relative(result.manifest_path)}")
    print(
        "NOTE: unsigned development package (REL-2B) — "
        "not an official signed release"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
