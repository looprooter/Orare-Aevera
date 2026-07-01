#!/usr/bin/env python3
"""Release certification helpers — attestation and distribution lock (Phase 5)."""

from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
CONTRACT_RELEASE_DIR = ROOT / "contract" / "release"
DIST_CI_DIR = ROOT / "dist" / "ci"
FREEZE_LOCK_PATH = ROOT / "contract" / "freeze" / "contract.freeze.lock.json"
GOLDEN_PATH = ROOT / "wasm" / "golden" / "canonical_outputs.json"
UI_COVERAGE_PATH = ROOT / "tests" / "engine_contract" / "ui_coverage.json"
GOLDEN_REPORT_SRC = ROOT / "dist" / "wasm" / "golden_coverage_report.json"
WASM_DIST_PATH = ROOT / "dist" / "wasm" / "engine.wasm"

CERTIFICATE_REPO_PATH = CONTRACT_RELEASE_DIR / "aevaran_release_certificate.json"
DISTRIBUTION_LOCK_REPO_PATH = CONTRACT_RELEASE_DIR / "distribution.lock.json"

CERTIFICATE_DIST_PATH = DIST_CI_DIR / "aevaran_release_certificate.json"
DISTRIBUTION_LOCK_DIST_PATH = DIST_CI_DIR / "distribution.lock.json"
RELEASE_REPORT_DIST_PATH = DIST_CI_DIR / "aevaran_release_report.json"
GOLDEN_REPORT_DIST_PATH = DIST_CI_DIR / "golden_coverage_report.json"

AEvaran_RELEASE_VERSION = "1.0.0"
ENGINE_CONTRACT_VERSION = "v1"
PLATFORM_TARGETS = ["ios", "android", "desktop", "wasm_web"]

CERTIFICATE_SCHEMA = "orae-aevaran-release-certificate/v1"
DISTRIBUTION_LOCK_SCHEMA = "orae-distribution-lock/v1"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def sha256_json(obj: dict[str, Any]) -> str:
    payload = json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return sha256_bytes(payload)


def git_commit() -> str:
    try:
        proc = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode == 0:
            return proc.stdout.strip()
    except OSError:
        pass
    return "unknown"


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def load_freeze_lock() -> dict[str, Any]:
    if not FREEZE_LOCK_PATH.is_file():
        raise FileNotFoundError(f"missing freeze lock: {FREEZE_LOCK_PATH}")
    return json.loads(FREEZE_LOCK_PATH.read_text(encoding="utf-8"))


def freeze_lock_hash() -> str:
    return sha256_file(FREEZE_LOCK_PATH)


def collect_ui_metrics() -> dict[str, int]:
    import sys

    sys.path.insert(0, str(ROOT))
    from scripts.golden_coverage import build_contract_surface_manifest, verify_golden_coverage

    golden = json.loads(GOLDEN_PATH.read_text(encoding="utf-8"))
    coverage = verify_golden_coverage(golden)
    manifest = build_contract_surface_manifest()
    return {
        "golden_entries": len(golden),
        "ui_ops": len(manifest["ui_required_ops"]),
        "unresolved_count": 0 if coverage["complete"] else len(coverage["missing"]),
    }


def run_parity_snapshot() -> dict[str, Any]:
    import sys

    sys.path.insert(0, str(ROOT))
    from scripts.parity_snapshot import run_snapshot

    return run_snapshot()


def load_embedded_frontend_attestation() -> dict[str, Any] | None:
    """Return FPR/TER fingerprint when desktop build artifacts exist."""
    import sys

    sys.path.insert(0, str(ROOT))
    sys.path.insert(0, str(ROOT / "scripts"))
    from release.embedded_frontend_cert import collect_embedded_frontend_fingerprint
    from release.frontend_provenance import ProvenanceError

    dist_dir = ROOT / "frontend" / "dist"
    try:
        from tauri_bundle import find_tauri_cargo_binary, tauri_cargo_release_dir
    except ImportError:
        return None

    exe = find_tauri_cargo_binary()
    if exe is None or not dist_dir.is_dir():
        return None
    ter = tauri_cargo_release_dir() / ".orae-tauri-embed-stamp.json"
    try:
        fp = collect_embedded_frontend_fingerprint(
            dist_dir=dist_dir,
            exe_path=exe,
            ter_file=ter if ter.is_file() else None,
        )
    except ProvenanceError:
        return None
    return {
        "frontend_dist_hash": fp["frontend_dist_hash"],
        "embedded_frontend_hash": fp["embedded_frontend_hash"],
        "match": fp["match"],
    }


def build_release_certificate(
    *,
    ci_verified: bool,
    parity_verified: bool,
    strict_contract_null_policy: bool,
    timestamp: str | None = None,
) -> dict[str, Any]:
    lock = load_freeze_lock()
    commit = git_commit()
    cert: dict[str, Any] = {
        "schema": CERTIFICATE_SCHEMA,
        "release_version": AEvaran_RELEASE_VERSION,
        "engine_contract_version": ENGINE_CONTRACT_VERSION,
        "contract_frozen": True,
        "freeze_lock_hash": freeze_lock_hash(),
        "golden_coverage_hash": lock["golden_coverage_sha256"],
        "wasm_bundle_hash": lock.get("wasm_artifact_sha256") or lock.get("engine_version_wasm_sha256"),
        "python_engine_commit": commit,
        "wasm_build_commit": commit,
        "ui_wire_manifest_hash": lock["ui_coverage_sha256"],
        "ci_verified": ci_verified,
        "parity_verified": parity_verified,
        "strict_contract_null_policy": strict_contract_null_policy,
        "timestamp": timestamp or utc_now_iso(),
    }
    embedded = load_embedded_frontend_attestation()
    if embedded is not None:
        cert["embedded_frontend"] = embedded
    return cert


def build_distribution_lock(
    certificate: dict[str, Any],
    *,
    build_timestamp: str | None = None,
) -> dict[str, Any]:
    lock = load_freeze_lock()
    cert_hash = sha256_json(certificate)
    ts = build_timestamp or certificate.get("timestamp") or utc_now_iso()
    return {
        "schema": DISTRIBUTION_LOCK_SCHEMA,
        "release_version": AEvaran_RELEASE_VERSION,
        "engine_contract_version": ENGINE_CONTRACT_VERSION,
        "hashes": {
            "wasm_bundle_sha256": lock.get("wasm_artifact_sha256"),
            "golden_coverage_sha256": lock["golden_coverage_sha256"],
            "contract_freeze_lock_sha256": freeze_lock_hash(),
            "ui_wire_manifest_sha256": lock["ui_coverage_sha256"],
            "release_certificate_sha256": cert_hash,
        },
        "build_timestamp": ts,
        "platform_targets": PLATFORM_TARGETS,
    }


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def publish_dist_ci_artifacts(
    certificate: dict[str, Any],
    distribution_lock: dict[str, Any],
) -> None:
    write_json(CERTIFICATE_REPO_PATH, certificate)
    write_json(DISTRIBUTION_LOCK_REPO_PATH, distribution_lock)
    write_json(CERTIFICATE_DIST_PATH, certificate)
    write_json(DISTRIBUTION_LOCK_DIST_PATH, distribution_lock)

    if GOLDEN_REPORT_SRC.is_file():
        write_json(
            GOLDEN_REPORT_DIST_PATH,
            json.loads(GOLDEN_REPORT_SRC.read_text(encoding="utf-8")),
        )


def cross_artifact_hash_agreement(
    certificate: dict[str, Any],
    distribution_lock: dict[str, Any],
) -> list[str]:
    reasons: list[str] = []
    lock = load_freeze_lock()
    dist_hashes = distribution_lock.get("hashes") or {}

    expected_pairs = [
        ("golden_coverage_hash", "golden_coverage_sha256", lock["golden_coverage_sha256"]),
        ("wasm_bundle_hash", "wasm_bundle_sha256", lock.get("wasm_artifact_sha256")),
        ("ui_wire_manifest_hash", "ui_wire_manifest_sha256", lock["ui_coverage_sha256"]),
        ("freeze_lock_hash", "contract_freeze_lock_sha256", freeze_lock_hash()),
    ]
    for cert_field, dist_field, live_value in expected_pairs:
        cert_val = certificate.get(cert_field)
        dist_val = dist_hashes.get(dist_field)
        if cert_val != live_value:
            reasons.append(f"certificate.{cert_field} != live ({cert_val} != {live_value})")
        if dist_val != live_value:
            reasons.append(f"distribution_lock.hashes.{dist_field} != live ({dist_val} != {live_value})")
        if cert_val != dist_val:
            reasons.append(f"{cert_field} != distribution_lock.{dist_field}")

    cert_hash = sha256_json(certificate)
    if dist_hashes.get("release_certificate_sha256") != cert_hash:
        reasons.append("distribution_lock release_certificate_sha256 mismatch")

    if certificate.get("engine_contract_version") != ENGINE_CONTRACT_VERSION:
        reasons.append("certificate engine_contract_version must be v1")
    if distribution_lock.get("engine_contract_version") != ENGINE_CONTRACT_VERSION:
        reasons.append("distribution_lock engine_contract_version must be v1")
    if certificate.get("release_version") != AEvaran_RELEASE_VERSION:
        reasons.append(f"certificate release_version must be {AEvaran_RELEASE_VERSION}")

    if RELEASE_REPORT_DIST_PATH.is_file():
        report = json.loads(RELEASE_REPORT_DIST_PATH.read_text(encoding="utf-8"))
        report_hashes = report.get("hashes") or {}
        for field, cert_key in (
            ("golden_coverage_sha256", "golden_coverage_hash"),
            ("wasm_artifact_sha256", "wasm_bundle_hash"),
        ):
            report_val = report_hashes.get(field)
            cert_val = certificate.get(cert_key)
            if report_val and cert_val and report_val != cert_val:
                reasons.append(f"aevaran_release_report.{field} != certificate")

    return reasons
