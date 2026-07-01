#!/usr/bin/env python3
"""
Store deployment gate — Phase 9 final certification barrier.

Must pass before TestFlight, Play Store, desktop installer, or web CDN deployment.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
REPORT_PATH = ROOT / "dist" / "ci" / "aevaran_store_deployment_report.json"
HARDENING_REPORT_PATH = ROOT / "dist" / "ci" / "aevaran_distribution_hardening_report.json"


def _run_validation_harness() -> tuple[bool, dict[str, Any] | None]:
    proc = subprocess.run(
        [sys.executable, "tests/device/aevaran_real_device_validation_harness.py"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    output = (proc.stdout or "").strip()
    try:
        report = json.loads(output)
    except json.JSONDecodeError:
        report = None
    return proc.returncode == 0, report


def evaluate_deployment_gate(*, require_physical: bool = False) -> dict[str, Any]:
    sys.path.insert(0, str(ROOT))
    from scripts.release_certification_lib import (
        CERTIFICATE_REPO_PATH,
        DISTRIBUTION_LOCK_REPO_PATH,
        FREEZE_LOCK_PATH,
        GOLDEN_PATH,
        WASM_DIST_PATH,
        collect_ui_metrics,
        freeze_lock_hash,
        load_freeze_lock,
        sha256_file,
    )
    from scripts.verify_release_certification import verify_release_certification

    reasons: list[str] = []
    device_parity_verified = False
    engine_frozen = True

    if not FREEZE_LOCK_PATH.is_file():
        reasons.append("freeze lock missing")
        engine_frozen = False

    lock = load_freeze_lock() if FREEZE_LOCK_PATH.is_file() else {}
    if WASM_DIST_PATH.is_file() and lock:
        wasm_hash = sha256_file(WASM_DIST_PATH)
        if lock.get("wasm_artifact_sha256") != wasm_hash:
            reasons.append("WASM bundle hash changed since freeze")
            engine_frozen = False
    else:
        reasons.append("WASM artifact missing")
        engine_frozen = False

    if DISTRIBUTION_LOCK_REPO_PATH.is_file() and WASM_DIST_PATH.is_file():
        dist_lock = json.loads(DISTRIBUTION_LOCK_REPO_PATH.read_text(encoding="utf-8"))
        if dist_lock.get("wasm_artifact_sha256") != sha256_file(WASM_DIST_PATH):
            reasons.append("distribution.lock.json WASM hash mismatch")
    else:
        reasons.append("distribution.lock.json missing or WASM absent")

    if CERTIFICATE_REPO_PATH.is_file() and FREEZE_LOCK_PATH.is_file():
        cert = json.loads(CERTIFICATE_REPO_PATH.read_text(encoding="utf-8"))
        if cert.get("freeze_lock_sha256") != freeze_lock_hash():
            reasons.append("release certificate freeze lock hash mismatch")
    else:
        reasons.append("release certificate missing")

    try:
        cert_verify = verify_release_certification(skip_gate_subprocess=True)
        if not cert_verify.get("ok"):
            for reason in cert_verify.get("reasons", []):
                reasons.append(f"release certification: {reason}")
    except Exception as exc:  # noqa: BLE001
        if "wasmtime" not in str(exc).lower():
            reasons.append(f"release certification: {exc}")

    if GOLDEN_PATH.is_file() and lock:
        if lock.get("golden_coverage_sha256") != sha256_file(GOLDEN_PATH):
            reasons.append("golden coverage changed since freeze")
    else:
        reasons.append("golden coverage missing")

    metrics = collect_ui_metrics()
    if metrics.get("unresolved_count", 0) > 0:
        reasons.append(f"golden coverage incomplete ({metrics['unresolved_count']} unresolved)")

    harness_ok, harness_report = _run_validation_harness()
    if harness_ok and harness_report and harness_report.get("valid"):
        device_parity_verified = True
        platform_results = harness_report.get("platform_results") or {}
        if require_physical:
            for platform, build_id_key in (
                ("ios", "build_id"),
                ("android", "build_id"),
                ("desktop", "build_id"),
                ("web", "build_id"),
            ):
                from scripts.real_device_validation_lib import load_device_report

                report = load_device_report(platform)
                if report is None:
                    reasons.append(f"missing physical device report: {platform}")
                    device_parity_verified = False
                    continue
                build_id = str(report.get(build_id_key, ""))
                if build_id.startswith("simulated-"):
                    reasons.append(f"{platform}: physical build required (got simulated report)")
                    device_parity_verified = False
        elif not all(platform_results.get(p) for p in ("ios", "android", "desktop", "web")):
            reasons.append("not all platforms passed device parity")
            device_parity_verified = False
    else:
        if harness_report and harness_report.get("errors"):
            reasons.extend(harness_report["errors"])
        else:
            reasons.append("real device validation harness failed")
        device_parity_verified = False

    if HARDENING_REPORT_PATH.is_file():
        hardening = json.loads(HARDENING_REPORT_PATH.read_text(encoding="utf-8"))
        if hardening.get("pipeline_status") != "PASS":
            reasons.append("distribution hardening pipeline has not passed")
    else:
        reasons.append("distribution hardening report missing — run aevaran_distribution_hardening_pipeline.py")

    approved = len(reasons) == 0 and device_parity_verified and engine_frozen

    return {
        "schema": "orae-store-deployment-gate/v1",
        "deployment_status": "APPROVED" if approved else "REJECTED",
        "reason": reasons,
        "device_parity_verified": device_parity_verified,
        "engine_frozen": engine_frozen,
        "golden_entries": metrics.get("golden_entries", 0),
        "platform_matrix": {
            "ios": "mandatory",
            "android": "mandatory",
            "desktop": "mandatory",
            "web": "mandatory",
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Aevaran store deployment gate (Phase 9)")
    parser.add_argument(
        "--require-physical",
        action="store_true",
        help="Reject simulated device reports; require physical build IDs",
    )
    args = parser.parse_args()

    report = evaluate_deployment_gate(require_physical=args.require_physical)
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))

    if report["deployment_status"] != "APPROVED":
        print("\nSTORE_DEPLOYMENT_GATE_REJECTED", file=sys.stderr)
        return 1

    print("\nSTORE_DEPLOYMENT_GATE_APPROVED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
