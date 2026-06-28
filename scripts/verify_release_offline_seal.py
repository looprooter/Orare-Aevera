#!/usr/bin/env python3
"""Phase 26D.2 — authoritative offline seal verifier for dist/release/."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from release.certification_report import build_certification_report, write_certification_artifacts
from release.constants import release_tree_root
from release.offline_seal import discover_release_version_roots, verify_all_release_trees, verify_offline_seal
from release.reproducibility_verify import verify_release_reproducibility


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
            report = build_certification_report()
            json_path, md_path = write_certification_artifacts(report)
            print(f"Certification report -> {json_path.relative_to(ROOT)}")
            print(f"Release report -> {md_path.relative_to(ROOT)}")
        return 0

    offline = verify_offline_seal(args.release_root) if args.release_root else verify_all_release_trees()
    reproducibility = verify_release_reproducibility(
        args.release_root or release_tree_root(),
        include_wasm_parity=False,
    )

    if offline.warnings:
        print("Warnings:")
        for warn in offline.warnings:
            print(f"  ! {warn}")

    if offline.errors:
        print("Offline seal errors:", file=sys.stderr)
        for err in offline.errors:
            print(f"  x {err}", file=sys.stderr)

    if reproducibility.errors:
        print("Reproducibility errors:", file=sys.stderr)
        for err in reproducibility.errors:
            print(f"  x {err}", file=sys.stderr)

    runtime_purity = not offline.forbidden_hits
    report = build_certification_report(
        offline=offline,
        reproducibility=reproducibility,
        runtime_purity_ok=runtime_purity,
    )

    if args.write_report:
        json_path, md_path = write_certification_artifacts(report)
        print(f"Certification report -> {json_path.relative_to(ROOT)}")
        print(f"Release report -> {md_path.relative_to(ROOT)}")

    if offline.ok and reproducibility.ok:
        print("VERIFY_OFFLINE_SEAL: PASS")
        return 0

    print("VERIFY_OFFLINE_SEAL: FAIL", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
