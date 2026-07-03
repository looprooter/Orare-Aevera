#!/usr/bin/env python3
"""Update channel & version registry governance — Phase 7 (no engine logic)."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
UPDATE_DIR = ROOT / "contract" / "update"
UPDATE_CHANNEL_PATH = UPDATE_DIR / "aevaran_update_channel.json"
VERSION_REGISTRY_PATH = UPDATE_DIR / "aevaran_version_registry.json"
REGISTRY_SEAL_PATH = UPDATE_DIR / "version_registry_seal.json"
INSTALLED_STATE_PATH = ROOT / "dist" / "install" / "installed_state.json"
RUNTIME_ASSETS_DIR = ROOT / "AstroApp" / "assets" / "update"

CERTIFICATE_PATH = ROOT / "contract" / "release" / "aevaran_release_certificate.json"
DISTRIBUTION_LOCK_PATH = ROOT / "contract" / "release" / "distribution.lock.json"
DISTRIBUTION_MANIFEST_PATH = ROOT / "contract" / "distribution" / "aevaran_distribution_manifest.json"
DISTRIBUTION_SIGNATURE_PATH = ROOT / "dist" / "distribution" / "distribution_signature.json"
FREEZE_LOCK_PATH = ROOT / "contract" / "freeze" / "contract.freeze.lock.json"
WASM_PATH = ROOT / "dist" / "wasm" / "engine.wasm"

ENGINE_CONTRACT_VERSION = "v1"
UPDATE_CHANNEL_VERSION = "1.0.0"
REGISTRY_SCHEMA = "orae-aevaran-version-registry/v1"
SEAL_SCHEMA = "orae-version-registry-seal/v1"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def sha256_json(obj: dict[str, Any]) -> str:
    payload = json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return sha256_bytes(payload)


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def load_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise FileNotFoundError(f"missing: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def canonical_update_channel() -> dict[str, Any]:
    return {
        "schema": "orae-aevaran-update-channel/v1",
        "update_channel_version": UPDATE_CHANNEL_VERSION,
        "engine_contract_version": ENGINE_CONTRACT_VERSION,
        "release_model": "immutable_artifact_chain",
        "update_strategy": "append_only_versions",
        "allowed_operations": [
            "add_release",
            "validate_release",
            "select_distribution",
            "rollback_to_previous_release",
        ],
        "forbidden_operations": [
            "modify_engine_logic",
            "modify_contract_semantics",
            "modify_golden_generation",
            "modify_wasm_transport",
            "modify_python_transport",
        ],
    }


def update_channel_hash() -> str:
    return sha256_json(canonical_update_channel())


def build_release_record(version: str) -> dict[str, Any]:
    certificate = load_json(CERTIFICATE_PATH)
    distribution = load_json(DISTRIBUTION_LOCK_PATH)
    if certificate.get("release_version") != version:
        raise ValueError(
            f"certificate release_version {certificate.get('release_version')!r} != {version!r}"
        )
    if distribution.get("release_version") != version:
        raise ValueError(
            f"distribution.lock release_version {distribution.get('release_version')!r} != {version!r}"
        )
    dist_hashes = distribution.get("hashes") or {}
    return {
        "certificate": "contract/release/aevaran_release_certificate.json",
        "distribution": "contract/release/distribution.lock.json",
        "distribution_manifest": "contract/distribution/aevaran_distribution_manifest.json",
        "distribution_signature": "dist/distribution/distribution_signature.json",
        "freeze_lock": "contract/freeze/contract.freeze.lock.json",
        "wasm_bundle": "dist/wasm/engine.wasm",
        "certificate_hash": sha256_json(certificate),
        "distribution_hash": sha256_file(DISTRIBUTION_LOCK_PATH),
        "distribution_manifest_hash": sha256_file(DISTRIBUTION_MANIFEST_PATH)
        if DISTRIBUTION_MANIFEST_PATH.is_file()
        else None,
        "distribution_signature_hash": sha256_file(DISTRIBUTION_SIGNATURE_PATH)
        if DISTRIBUTION_SIGNATURE_PATH.is_file()
        else None,
        "freeze_lock_hash": dist_hashes.get("contract_freeze_lock_sha256")
        or certificate.get("freeze_lock_hash"),
        "golden_coverage_hash": dist_hashes.get("golden_coverage_sha256")
        or certificate.get("golden_coverage_hash"),
        "wasm_bundle_hash": dist_hashes.get("wasm_bundle_sha256")
        or certificate.get("wasm_bundle_hash"),
        "engine_contract_version": ENGINE_CONTRACT_VERSION,
        "registered_at": utc_now_iso(),
    }


def validate_release_record(version: str, record: dict[str, Any]) -> list[str]:
    errors: list[str] = []

    if record.get("engine_contract_version") != ENGINE_CONTRACT_VERSION:
        errors.append(f"{version}: engine_contract_version must be v1")

    cert_path = ROOT / str(record.get("certificate", ""))
    if cert_path.is_file():
        cert = load_json(cert_path)
        if record.get("certificate_hash") != sha256_json(cert):
            errors.append(f"{version}: certificate_hash stale")
        if record.get("wasm_bundle_hash") and cert.get("wasm_bundle_hash") != record["wasm_bundle_hash"]:
            errors.append(f"{version}: wasm_bundle_hash != certificate")
    else:
        errors.append(f"{version}: certificate missing")

    dist_path = ROOT / str(record.get("distribution", ""))
    if dist_path.is_file():
        if record.get("distribution_hash") != sha256_file(dist_path):
            errors.append(f"{version}: distribution_hash stale")
    else:
        errors.append(f"{version}: distribution.lock missing")

    if WASM_PATH.is_file() and record.get("wasm_bundle_hash"):
        if sha256_file(WASM_PATH) != record["wasm_bundle_hash"]:
            errors.append(f"{version}: WASM bundle hash mismatch")

    if DISTRIBUTION_SIGNATURE_PATH.is_file() and record.get("distribution_signature_hash"):
        if sha256_file(DISTRIBUTION_SIGNATURE_PATH) != record["distribution_signature_hash"]:
            errors.append(f"{version}: distribution signature hash mismatch")
        sig = load_json(DISTRIBUTION_SIGNATURE_PATH)
        if record.get("certificate_hash") and sig.get("certificate_hash") != record["certificate_hash"]:
            errors.append(f"{version}: signature certificate_hash mismatch")

    if record.get("golden_coverage_hash") and FREEZE_LOCK_PATH.is_file():
        freeze = load_json(FREEZE_LOCK_PATH)
        if freeze.get("golden_coverage_sha256") != record["golden_coverage_hash"]:
            errors.append(f"{version}: golden_coverage_hash != freeze lock")

    return errors


def load_version_registry() -> dict[str, Any]:
    return load_json(VERSION_REGISTRY_PATH)


def load_registry_seal() -> dict[str, Any]:
    return load_json(REGISTRY_SEAL_PATH)


def write_registry_seal(registry: dict[str, Any]) -> dict[str, Any]:
    releases = registry.get("releases") or {}
    seal = {
        "schema": SEAL_SCHEMA,
        "immutable_release_hashes": {
            version: sha256_json(entry)
            for version, entry in sorted(releases.items())
        },
        "sealed_at": utc_now_iso(),
    }
    write_json(REGISTRY_SEAL_PATH, seal)
    return seal


def stage_runtime_update_assets(registry: dict[str, Any], channel: dict[str, Any]) -> None:
    RUNTIME_ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    write_json(RUNTIME_ASSETS_DIR / "aevaran_version_registry.json", registry)
    write_json(RUNTIME_ASSETS_DIR / "aevaran_update_channel.json", channel)
    active = registry.get("active_release")
    if active and active in (registry.get("releases") or {}):
        write_json(
            RUNTIME_ASSETS_DIR / "active_release.json",
            {"active_release": active, "release": registry["releases"][active]},
        )


def load_installed_state() -> dict[str, Any]:
    if not INSTALLED_STATE_PATH.is_file():
        return {
            "schema": "orae-installed-state/v1",
            "active_release": None,
            "installed_releases": [],
        }
    return load_json(INSTALLED_STATE_PATH)


def write_installed_state(state: dict[str, Any]) -> None:
    write_json(INSTALLED_STATE_PATH, state)
