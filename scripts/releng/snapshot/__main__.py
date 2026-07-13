"""CLI: create a Release Snapshot from certified BUILD_GRAPH outputs.

Usage:
  poetry run python -m releng.snapshot
  poetry run python -m releng.snapshot --no-readme
"""

from __future__ import annotations

import argparse
import sys

from releng.snapshot.create import SnapshotterError, create_snapshot


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Create a Release Snapshot (REL-2A.5). Does not rebuild science."
    )
    parser.add_argument(
        "--no-readme",
        action="store_true",
        help="Do not write optional README.md beside the manifest",
    )
    parser.add_argument(
        "--allow-uncertified",
        action="store_true",
        help="Allow non-PASS Runtime certification (engineering track only)",
    )
    args = parser.parse_args(argv)

    try:
        result = create_snapshot(
            require_certified=not args.allow_uncertified,
            write_readme=not args.no_readme,
        )
    except SnapshotterError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    print(f"SNAPSHOT_OK {result.snapshot_id}")
    print(result.manifest_path.as_posix())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
