#!/usr/bin/env python3
"""
Record a physical device validation report into the append-only fingerprint registry.

Usage (after capturing report JSON from a physical build):
  python scripts/record_device_fingerprint.py --platform ios --report path/to/ios.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser(description="Append device fingerprint (forensic only)")
    parser.add_argument("--platform", required=True, choices=["ios", "android", "desktop", "web"])
    parser.add_argument("--report", required=True, type=Path, help="Device validation report JSON")
    parser.add_argument("--build-id", default="", help="Override build_id in report")
    args = parser.parse_args()

    if not args.report.is_file():
        print(f"missing report: {args.report}", file=sys.stderr)
        return 1

    sys.path.insert(0, str(ROOT))
    from scripts.real_device_validation_lib import append_fingerprint_entry, compare_to_reference, load_vectors

    report = json.loads(args.report.read_text(encoding="utf-8"))
    report["platform"] = args.platform
    if args.build_id:
        report["build_id"] = args.build_id

    from scripts.real_device_validation_lib import build_reference_report

    reference = build_reference_report()
    errors = compare_to_reference(report, reference)
    if errors:
        print(json.dumps({"valid": False, "errors": errors}, indent=2), file=sys.stderr)
        print("\nDEVICE_FINGERPRINT_REJECTED — parity mismatch", file=sys.stderr)
        return 1

    vector_hashes = {item["id"]: item["envelope_hash"] for item in report.get("results", [])}
    append_fingerprint_entry(
        {
            "platform": args.platform,
            "build_id": report.get("build_id", "unknown"),
            "release_version": report.get("release_version"),
            "wasm_bundle_hash": report.get("wasm_bundle_hash"),
            "certificate_hash": report.get("certificate_hash"),
            "vector_hashes": vector_hashes,
            "source": "physical",
        }
    )

    # ingest into dist/device/reports for gate
    dest = ROOT / "dist" / "device" / "reports" / f"{args.platform}.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    print(json.dumps({"valid": True, "platform": args.platform, "vectors": len(load_vectors())}, indent=2))
    print("\nDEVICE_FINGERPRINT_RECORDED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
