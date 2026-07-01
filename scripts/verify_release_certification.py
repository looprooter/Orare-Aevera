#!/usr/bin/env python3
"""Verify Aevaran release certification and distribution lock (Phase 5)."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
ASTROAPP = ROOT / "AstroApp"


def _run(cmd: list[str], *, cwd: Path | None = None) -> bool:
    if sys.platform == "win32" and cmd and cmd[0] == "npm":
        cmd = ["npm.cmd", *cmd[1:]]
    proc = subprocess.run(cmd, cwd=cwd or ROOT, capture_output=True, text=True)
    return proc.returncode == 0


def verify_release_certification(*, skip_gate_subprocess: bool = False) -> dict[str, Any]:
    sys.path.insert(0, str(ROOT))
    from scripts.contract_integrity import verify_integrity
    from scripts.golden_coverage import build_contract_surface_manifest, verify_golden_coverage
    from scripts.parity_snapshot import run_snapshot
    from scripts.release_certification_lib import (
        AEvaran_RELEASE_VERSION,
        CERTIFICATE_DIST_PATH,
        CERTIFICATE_REPO_PATH,
        DISTRIBUTION_LOCK_DIST_PATH,
        DISTRIBUTION_LOCK_REPO_PATH,
        ENGINE_CONTRACT_VERSION,
        FREEZE_LOCK_PATH,
        GOLDEN_PATH,
        UI_COVERAGE_PATH,
        WASM_DIST_PATH,
        cross_artifact_hash_agreement,
        freeze_lock_hash,
        load_freeze_lock,
        sha256_file,
        sha256_json,
    )

    reasons: list[str] = []
    metrics: dict[str, int] = {
        "golden_entries": 0,
        "ui_ops": 0,
        "unresolved_count": 0,
    }

    if not FREEZE_LOCK_PATH.is_file():
        reasons.append("contract.freeze.lock.json missing")
        return _result(False, reasons, metrics)

    integrity = verify_integrity()
    if not integrity["ok"]:
        for mismatch in integrity["mismatches"]:
            reasons.append(f"integrity mismatch: {mismatch['field']}")

    lock = load_freeze_lock()
    live_freeze_hash = freeze_lock_hash()
    if lock.get("golden_coverage_sha256") != sha256_file(GOLDEN_PATH):
        reasons.append("golden coverage hash != freeze lock")
    if WASM_DIST_PATH.is_file():
        wasm_hash = sha256_file(WASM_DIST_PATH)
        if lock.get("wasm_artifact_sha256") and lock["wasm_artifact_sha256"] != wasm_hash:
            reasons.append("WASM artifact hash != freeze lock")
    else:
        reasons.append("dist/wasm/engine.wasm missing")
    if sha256_file(UI_COVERAGE_PATH) != lock.get("ui_coverage_sha256"):
        reasons.append("UI wire manifest hash != freeze lock")

    golden = json.loads(GOLDEN_PATH.read_text(encoding="utf-8"))
    coverage = verify_golden_coverage(golden)
    manifest = build_contract_surface_manifest()
    metrics["golden_entries"] = len(golden)
    metrics["ui_ops"] = len(manifest["ui_required_ops"])

    if not coverage["complete"]:
        for item in coverage["missing"]:
            reasons.append(f"missing golden for UI op: {item['id']} ({item['op']})")

    parity = run_snapshot()
    metrics["unresolved_count"] = int(parity.get("unresolved_count") or 0)
    if not parity.get("matched"):
        for item in parity.get("mismatches") or []:
            reasons.append(f"parity mismatch: {item.get('id', item.get('field'))}")
    if metrics["unresolved_count"] > 0:
        reasons.append(f"unexpected unresolved_count: {metrics['unresolved_count']}")

    if lock.get("engine_contract_version") != ENGINE_CONTRACT_VERSION:
        reasons.append("engine_contract_version must be v1")

    if not skip_gate_subprocess:
        gate_checks = [
            ([sys.executable, "scripts/verify_contract_integrity.py"], ROOT),
            ([sys.executable, "scripts/verify_contract_parity.py"], ROOT),
            ([sys.executable, "scripts/parity_snapshot.py"], ROOT),
            (["npm", "run", "test:contract-parity"], ASTROAPP),
            (["npm", "run", "test:strict-contract"], ASTROAPP),
        ]
        for cmd, cwd in gate_checks:
            if not _run(cmd, cwd=cwd):
                reasons.append(f"gate failed: {' '.join(cmd)}")

    for path in (CERTIFICATE_REPO_PATH, CERTIFICATE_DIST_PATH, DISTRIBUTION_LOCK_REPO_PATH, DISTRIBUTION_LOCK_DIST_PATH):
        if not path.is_file():
            reasons.append(f"missing release artifact: {path.relative_to(ROOT)}")

    if CERTIFICATE_REPO_PATH.is_file() and DISTRIBUTION_LOCK_REPO_PATH.is_file():
        certificate = json.loads(CERTIFICATE_REPO_PATH.read_text(encoding="utf-8"))
        distribution_lock = json.loads(DISTRIBUTION_LOCK_REPO_PATH.read_text(encoding="utf-8"))

        if not certificate.get("contract_frozen"):
            reasons.append("certificate contract_frozen must be true")
        if not certificate.get("ci_verified"):
            reasons.append("certificate ci_verified must be true")
        if not certificate.get("parity_verified"):
            reasons.append("certificate parity_verified must be true")
        if not certificate.get("strict_contract_null_policy"):
            reasons.append("certificate strict_contract_null_policy must be true")
        if certificate.get("release_version") != AEvaran_RELEASE_VERSION:
            reasons.append(f"certificate release_version must be {AEvaran_RELEASE_VERSION}")
        if certificate.get("freeze_lock_hash") != live_freeze_hash:
            reasons.append("certificate freeze_lock_hash stale")

        reasons.extend(cross_artifact_hash_agreement(certificate, distribution_lock))

        if CERTIFICATE_DIST_PATH.is_file():
            dist_cert = json.loads(CERTIFICATE_DIST_PATH.read_text(encoding="utf-8"))
            if sha256_json(dist_cert) != sha256_json(certificate):
                reasons.append("dist/ci certificate != contract/release certificate")
        if DISTRIBUTION_LOCK_DIST_PATH.is_file():
            dist_lock = json.loads(DISTRIBUTION_LOCK_DIST_PATH.read_text(encoding="utf-8"))
            if sha256_json(dist_lock) != sha256_json(distribution_lock):
                reasons.append("dist/ci distribution.lock != contract/release distribution.lock")

    passed = len(reasons) == 0
    return _result(passed, reasons, metrics)


def _result(passed: bool, reasons: list[str], metrics: dict[str, int]) -> dict[str, Any]:
    return {
        "release_certification_status": "PASS" if passed else "FAIL",
        "reasons": reasons,
        "metrics": metrics,
    }


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Verify Aevaran release certification")
    parser.add_argument(
        "--skip-gate-subprocess",
        action="store_true",
        help="Validate artifacts only (gates already ran)",
    )
    args = parser.parse_args()

    report = verify_release_certification(skip_gate_subprocess=args.skip_gate_subprocess)
    print(json.dumps(report, indent=2))

    if report["release_certification_status"] != "PASS":
        print("\nRELEASE_CERTIFICATION_FAILED", file=sys.stderr)
        return 1

    print("\nRELEASE_CERTIFICATION_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
