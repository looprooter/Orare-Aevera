#!/usr/bin/env python3
"""Distribution hardening helpers — Phase 6 (packaging only, no engine logic)."""

from __future__ import annotations

import hashlib
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DISTRIBUTION_CONTRACT_DIR = ROOT / "contract" / "distribution"
DISTRIBUTION_OUT_DIR = ROOT / "dist" / "distribution"

CERTIFICATE_PATH = ROOT / "contract" / "release" / "aevaran_release_certificate.json"
DISTRIBUTION_LOCK_PATH = ROOT / "contract" / "release" / "distribution.lock.json"
MANIFEST_PATH = DISTRIBUTION_CONTRACT_DIR / "aevaran_distribution_manifest.json"
SIGNATURE_PATH = DISTRIBUTION_OUT_DIR / "distribution_signature.json"
WASM_SRC = ROOT / "dist" / "wasm" / "engine.wasm"

DISTRIBUTION_VERSION = "1.0.0"
RELEASE_VERSION = "1.0.0"
ENGINE_CONTRACT_VERSION = "v1"
MANIFEST_SCHEMA = "orae-aevaran-distribution-manifest/v1"
SIGNATURE_SCHEMA = "orae-distribution-signature/v1"

PLATFORM_BUNDLE_DIRS = {
    "ios": "ios_bundle",
    "android": "android_bundle",
    "desktop": "desktop_bundle",
    "web": "web_bundle",
}

PLATFORM_CONFIG: dict[str, dict[str, str]] = {
    "ios": {"bundle_type": "expo", "engine_mode": "WASM_TRANSPORT", "entry": "AstroApp"},
    "android": {"bundle_type": "expo", "engine_mode": "WASM_TRANSPORT", "entry": "AstroApp"},
    "desktop": {"bundle_type": "tauri", "engine_mode": "WASM_TRANSPORT", "entry": "AstroApp"},
    "web": {"bundle_type": "wasm", "engine_mode": "WASM_TRANSPORT", "entry": "AstroApp"},
}

RUNTIME_MANIFEST_ASSET = ROOT / "AstroApp" / "assets" / "distribution" / "runtime_manifest.json"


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
        raise FileNotFoundError(f"missing required artifact: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def validate_certification_artifacts() -> list[str]:
    errors: list[str] = []
    if not CERTIFICATE_PATH.is_file():
        errors.append("aevaran_release_certificate.json missing")
        return errors
    if not DISTRIBUTION_LOCK_PATH.is_file():
        errors.append("distribution.lock.json missing")
        return errors
    if not WASM_SRC.is_file():
        errors.append("dist/wasm/engine.wasm missing")

    certificate = load_json(CERTIFICATE_PATH)
    lock = load_json(DISTRIBUTION_LOCK_PATH)
    lock_hashes = lock.get("hashes") or {}

    if certificate.get("engine_contract_version") != ENGINE_CONTRACT_VERSION:
        errors.append("certificate engine_contract_version must be v1")
    if lock.get("engine_contract_version") != ENGINE_CONTRACT_VERSION:
        errors.append("distribution.lock engine_contract_version must be v1")
    if certificate.get("release_version") != RELEASE_VERSION:
        errors.append(f"certificate release_version must be {RELEASE_VERSION}")

    cert_hash = sha256_json(certificate)
    if lock_hashes.get("release_certificate_sha256") != cert_hash:
        errors.append("distribution.lock release_certificate_sha256 mismatch")

    if WASM_SRC.is_file():
        wasm_hash = sha256_file(WASM_SRC)
        if lock_hashes.get("wasm_bundle_sha256") and lock_hashes["wasm_bundle_sha256"] != wasm_hash:
            errors.append("WASM artifact hash != distribution.lock")
        if certificate.get("wasm_bundle_hash") and certificate["wasm_bundle_hash"] != wasm_hash:
            errors.append("WASM artifact hash != release certificate")

    if not certificate.get("contract_frozen"):
        errors.append("release certificate contract_frozen must be true")
    if not certificate.get("ci_verified"):
        errors.append("release certificate ci_verified must be true")

    return errors


def build_distribution_manifest(*, timestamp: str | None = None) -> dict[str, Any]:
    certificate = load_json(CERTIFICATE_PATH)
    lock = load_json(DISTRIBUTION_LOCK_PATH)
    return {
        "schema": MANIFEST_SCHEMA,
        "distribution_version": DISTRIBUTION_VERSION,
        "engine_contract_version": ENGINE_CONTRACT_VERSION,
        "release_version": RELEASE_VERSION,
        "platforms": PLATFORM_CONFIG,
        "certification_seal": sha256_file(DISTRIBUTION_LOCK_PATH),
        "engine_attestation": sha256_file(CERTIFICATE_PATH),
        "wasm_bundle_hash": lock.get("hashes", {}).get("wasm_bundle_sha256")
        or certificate.get("wasm_bundle_hash"),
        "timestamp": timestamp or utc_now_iso(),
    }


def _bundle_meta(platform: str, *, wasm_hash: str) -> dict[str, Any]:
    cfg = PLATFORM_CONFIG[platform]
    return {
        "platform": platform,
        "bundle_type": cfg["bundle_type"],
        "engine_mode": cfg["engine_mode"],
        "entry": cfg["entry"],
        "engine_contract_version": ENGINE_CONTRACT_VERSION,
        "release_version": RELEASE_VERSION,
        "wasm_bundle_sha256": wasm_hash,
    }


def build_platform_bundles(manifest: dict[str, Any]) -> dict[str, Path]:
    if not WASM_SRC.is_file():
        raise FileNotFoundError(f"missing WASM artifact: {WASM_SRC}")

    certificate = load_json(CERTIFICATE_PATH)
    wasm_hash = sha256_file(WASM_SRC)
    bundle_paths: dict[str, Path] = {}

    DISTRIBUTION_OUT_DIR.mkdir(parents=True, exist_ok=True)
    write_json(DISTRIBUTION_OUT_DIR / "aevaran_distribution_manifest.json", manifest)

    for platform, dirname in PLATFORM_BUNDLE_DIRS.items():
        bundle_dir = DISTRIBUTION_OUT_DIR / dirname
        if bundle_dir.exists():
            shutil.rmtree(bundle_dir)
        bundle_dir.mkdir(parents=True)

        shutil.copy2(WASM_SRC, bundle_dir / "engine.wasm")
        write_json(bundle_dir / "aevaran_release_certificate.json", certificate)
        write_json(bundle_dir / "aevaran_distribution_manifest.json", manifest)
        write_json(bundle_dir / "bundle_meta.json", _bundle_meta(platform, wasm_hash=wasm_hash))
        bundle_paths[platform] = bundle_dir

    runtime_manifest = {
        "distribution_version": manifest["distribution_version"],
        "engine_contract_version": manifest["engine_contract_version"],
        "release_version": manifest["release_version"],
        "platforms": manifest["platforms"],
        "wasm_bundle_hash": manifest["wasm_bundle_hash"],
    }
    write_json(RUNTIME_MANIFEST_ASSET, runtime_manifest)
    return bundle_paths


def distribution_tree_hash() -> str:
    """Canonical hash over manifest + platform bundle payloads."""
    if not MANIFEST_PATH.is_file() and (DISTRIBUTION_OUT_DIR / "aevaran_distribution_manifest.json").is_file():
        manifest_path = DISTRIBUTION_OUT_DIR / "aevaran_distribution_manifest.json"
    else:
        manifest_path = MANIFEST_PATH

    parts: list[str] = []
    if manifest_path.is_file():
        parts.append(sha256_file(manifest_path))

    for dirname in sorted(PLATFORM_BUNDLE_DIRS.values()):
        bundle_dir = DISTRIBUTION_OUT_DIR / dirname
        if not bundle_dir.is_dir():
            continue
        bundle_parts: list[str] = []
        for rel in sorted(p.name for p in bundle_dir.iterdir() if p.is_file()):
            bundle_parts.append(f"{rel}:{sha256_file(bundle_dir / rel)}")
        parts.append(f"{dirname}|" + ";".join(bundle_parts))

    return sha256_bytes("\n".join(parts).encode("utf-8"))


def build_distribution_signature(*, signed_at: str | None = None) -> dict[str, Any]:
    certificate = load_json(CERTIFICATE_PATH)
    return {
        "schema": SIGNATURE_SCHEMA,
        "signature_version": DISTRIBUTION_VERSION,
        "distribution_hash": distribution_tree_hash(),
        "certificate_hash": sha256_json(certificate),
        "manifest_hash": sha256_file(MANIFEST_PATH)
        if MANIFEST_PATH.is_file()
        else sha256_file(DISTRIBUTION_OUT_DIR / "aevaran_distribution_manifest.json"),
        "signed_at": signed_at or utc_now_iso(),
    }
