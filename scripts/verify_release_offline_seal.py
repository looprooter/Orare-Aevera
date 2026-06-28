#!/usr/bin/env python3
"""Phase 26E.3 — offline seal verifier CLI (orchestration only)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from release.gate_stages import run_offline_seal_for_root, write_certification_stage
from release.release_tree import discover_release_version_roots


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify Orae Aevara release offline seal")
    parser.add_argument(
        "--release-root",
        type=Path,
        default=None,
        help="Versioned release tree (default: auto-discover under dist/release/)",
    )
    parser.add_argument(
        "--write-report",
        action="store_true",
        help="Write dist/release/release_certification.json and RELEASE_REPORT.md",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Exit non-zero when release tree is missing (default: warn only)",
    )
    args = parser.parse_args()

    roots = [args.release_root] if args.release_root else discover_release_version_roots()
    if not roots:
        msg = "no versioned release tree found under dist/release/"
        if args.strict:
            print(f"VERIFY_OFFLINE_SEAL: FAIL — {msg}", file=sys.stderr)
            return 1
        print(f"VERIFY_OFFLINE_SEAL: WARN — {msg}")
        if args.write_report:
            write_certification_stage()
        return 0

    offline = run_offline_seal_for_root(args.release_root)

    if offline.warnings:
        print("Warnings:")
        for warn in offline.warnings:
            print(f"  ! {warn}")

    if offline.errors:
        print("Offline seal errors:", file=sys.stderr)
        for err in offline.errors:
            print(f"  x {err}", file=sys.stderr)

    if args.write_report:
        write_certification_stage(offline=offline, reproducibility=None)

    if offline.ok:
        print("VERIFY_OFFLINE_SEAL: PASS")
        return 0

    print("VERIFY_OFFLINE_SEAL: FAIL", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
