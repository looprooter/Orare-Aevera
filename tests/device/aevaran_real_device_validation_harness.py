#!/usr/bin/env python3
"""
Real device validation harness — Phase 9.

Compares device validation reports against certified WASM reference.
CI mode: synthesizes reports via Node transport when physical reports absent.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]  # repo root (tests/device/…)
ASTROAPP = ROOT / "AstroApp"
REPORTS_DIR = ROOT / "dist" / "device" / "reports"


def _ensure_device_reports() -> None:
    missing = [p for p in ("ios", "android", "desktop", "web") if not (REPORTS_DIR / f"{p}.json").is_file()]
    if not missing:
        return
    cmd = ["npm", "run", "export:device-reports"]
    if sys.platform == "win32":
        cmd = ["npm.cmd", "run", "export:device-reports"]
    proc = subprocess.run(cmd, cwd=ASTROAPP, shell=False)
    if proc.returncode != 0:
        raise RuntimeError("failed to export device validation reports")


def run_validation() -> dict[str, Any]:
    sys.path.insert(0, str(ROOT))
    from scripts.real_device_validation_lib import (
        PLATFORMS,
        append_fingerprint_entry,
        build_reference_report,
        compare_to_reference,
        load_device_report,
    )

    _ensure_device_reports()
    reference = build_reference_report(platform="reference")
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    (REPORTS_DIR / "reference.json").write_text(json.dumps(reference, indent=2) + "\n", encoding="utf-8")

    platform_results: dict[str, bool] = {}
    errors: list[str] = []

    for platform in PLATFORMS:
        report = load_device_report(platform)
        if report is None:
            errors.append(f"missing device report: {platform}")
            platform_results[platform] = False
            continue

        platform_errors = compare_to_reference(report, reference)
        if platform_errors:
            errors.extend(platform_errors)
            platform_results[platform] = False
        else:
            platform_results[platform] = True
            vector_hashes = {item["id"]: item["envelope_hash"] for item in report.get("results", [])}
            append_fingerprint_entry(
                {
                    "platform": platform,
                    "build_id": report.get("build_id", "local-simulated"),
                    "release_version": report.get("release_version"),
                    "wasm_bundle_hash": report.get("wasm_bundle_hash"),
                    "certificate_hash": report.get("certificate_hash"),
                    "vector_hashes": vector_hashes,
                }
            )

    simulator_matches = all(platform_results.get(p, False) for p in PLATFORMS)

    return {
        "valid": len(errors) == 0,
        "simulator_equals_reference": simulator_matches,
        "platform_results": platform_results,
        "errors": errors,
        "reference_release": reference.get("release_version"),
        "vector_count": len(reference.get("results", [])),
    }


def main() -> int:
    try:
        report = run_validation()
    except Exception as exc:  # noqa: BLE001 — harness boundary
        payload = {"error": "REAL_DEVICE_VALIDATION_FAILED", "details": [{"message": str(exc)}]}
        print(json.dumps(payload, indent=2), file=sys.stderr)
        return 1

    print(json.dumps(report, indent=2))
    if not report["valid"]:
        print("\nREAL_DEVICE_VALIDATION_FAILED", file=sys.stderr)
        print("HARD LAW: simulation/reference parity required; real device divergence invalidates release", file=sys.stderr)
        return 1

    print("\nREAL_DEVICE_VALIDATION_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
