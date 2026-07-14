#!/usr/bin/env python3
"""Phase F — assemble a Release Candidate from snapshot + REL packages.

Never calls BUILD_GRAPH. Never embeds credentials.
Optional signing via REL signing layer (ORAE_SIGN_FIXTURE or production env).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

_SCRIPTS = ROOT / "scripts"
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))

from releng.common.paths import to_repo_relative  # noqa: E402
from releng.release_candidate import (  # noqa: E402
    ReleaseCandidateError,
    assemble_release_candidate,
)
from releng.signing import SigningError  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Assemble a deterministic Release Candidate binding snapshot science "
            "digests to REL platform packages."
        )
    )
    parser.add_argument("--snapshot-id", required=True)
    parser.add_argument("--snapshot-path", type=Path)
    parser.add_argument("--release-id", help="Default: OraeAevara-<version>")
    parser.add_argument(
        "--platform",
        action="append",
        dest="platforms",
        help="Limit to platform (repeatable). Default: all available",
    )
    parser.add_argument(
        "--require-platform",
        action="append",
        dest="require_platforms",
        help="Fail if platform package missing (repeatable)",
    )
    parser.add_argument(
        "--sign",
        action="store_true",
        help="Apply REL signing layer (fixture or production credentials)",
    )
    parser.add_argument(
        "--require-signed",
        action="store_true",
        help="Fail closed if any required platform is unsigned",
    )
    parser.add_argument(
        "--release-scope",
        default="all-platforms",
        help=(
            "Artifact Gate participation: windows-only | android-only | ios-only | "
            "linux-only | macos-only | all-platforms (default)"
        ),
    )
    args = parser.parse_args(argv)

    platforms = set(args.platforms) if args.platforms else None
    require = set(args.require_platforms) if args.require_platforms else None

    try:
        candidate = assemble_release_candidate(
            args.snapshot_id,
            release_id=args.release_id,
            snapshot_manifest_path=args.snapshot_path,
            platforms=platforms,
            require_platforms=require,
            sign=args.sign or args.require_signed,
            require_signed=args.require_signed,
            release_scope=args.release_scope,
        )
    except (ReleaseCandidateError, SigningError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    print("RELEASE_CANDIDATE_OK")
    print(f"release_id={candidate.release_id}")
    print(f"snapshot_id={candidate.snapshot_id}")
    print(f"runtime_bundle_sha256={candidate.runtime_bundle_sha256}")
    print(f"platforms={','.join(sorted(candidate.platforms)) or 'none'}")
    print(f"manifest={to_repo_relative(candidate.manifest_path)}")
    if candidate.evidence_path:
        print(f"evidence={to_repo_relative(candidate.evidence_path)}")
    for name, entry in sorted(candidate.platforms.items()):
        trust = "signed" if entry.signed else "unsigned"
        print(f"  {name}: {entry.package_sha256[:12]}... ({trust})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
