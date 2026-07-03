#!/usr/bin/env python3
"""Report whether frontend/dist is writable for Expo export --clear (informational only)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DIST = ROOT / "frontend" / "dist"

sys.path.insert(0, str(ROOT))
from buildlib.frontend_export_lock import (  # noqa: E402
    check_frontend_export_directory,
    format_lock_diagnostic,
)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Check whether frontend/dist is locked before a release export"
    )
    parser.add_argument(
        "--dist-dir",
        type=Path,
        default=DEFAULT_DIST,
        help="Export directory to probe (default: frontend/dist)",
    )
    args = parser.parse_args()
    report = check_frontend_export_directory(args.dist_dir.resolve())

    if report.locked:
        print(format_lock_diagnostic(report), file=sys.stderr)
        return 1

    print(f"frontend export directory is clear: {report.path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
