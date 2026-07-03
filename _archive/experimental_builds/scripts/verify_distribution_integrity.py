#!/usr/bin/env python3
"""Verify cross-platform distribution integrity (Phase 6)."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]


def verify_distribution_integrity() -> dict[str, Any]:
    sys.path.insert(0, str(ROOT))
    from scripts.distribution_lib import (
        CERTIFICATE_PATH,
        DISTRIBUTION_LOCK_PATH,
        DISTRIBUTION_OUT_DIR,
        ENGINE_CONTRACT_VERSION,
        MANIFEST_PATH,
        PLATFORM_BUNDLE_DIRS,
        RELEASE_VERSION,
        RUNTIME_MANIFEST_ASSET,
        SIGNATURE_PATH,
        build_distribution_signature,
        distribution_tree_hash,
        load_json,
        sha256_file,
        sha256_json,
        validate_certification_artifacts,
    )

    errors: list[str] = []
    platforms_valid: dict[str, bool] = {p: False for p in PLATFORM_BUNDLE_DIRS}

    errors.extend(validate_certification_artifacts())

    if not MANIFEST_PATH.is_file():
        errors.append("contract/distribution/aevaran_distribution_manifest.json missing")
    if not SIGNATURE_PATH.is_file():
        errors.append("dist/distribution/distribution_signature.json missing")

    certificate = load_json(CERTIFICATE_PATH) if CERTIFICATE_PATH.is_file() else {}
    lock = load_json(DISTRIBUTION_LOCK_PATH) if DISTRIBUTION_LOCK_PATH.is_file() else {}
    lock_hashes = lock.get("hashes") or {}

    if MANIFEST_PATH.is_file():
        manifest = load_json(MANIFEST_PATH)
        if manifest.get("engine_contract_version") != ENGINE_CONTRACT_VERSION:
            errors.append("manifest engine_contract_version must be v1")
        if manifest.get("release_version") != RELEASE_VERSION:
            errors.append(f"manifest release_version must be {RELEASE_VERSION}")
        if manifest.get("certification_seal") != sha256_file(DISTRIBUTION_LOCK_PATH):
            errors.append("manifest certification_seal != distribution.lock hash")
        if manifest.get("engine_attestation") != sha256_file(CERTIFICATE_PATH):
            errors.append("manifest engine_attestation != release certificate hash")

        for platform, cfg in (manifest.get("platforms") or {}).items():
            if platform not in PLATFORM_BUNDLE_DIRS:
                errors.append(f"unknown platform in manifest: {platform}")
                continue
            if cfg.get("engine_mode") != "WASM_TRANSPORT":
                errors.append(f"{platform}: engine_mode must be WASM_TRANSPORT")

    if SIGNATURE_PATH.is_file():
        signature = load_json(SIGNATURE_PATH)
        expected = build_distribution_signature(signed_at=signature.get("signed_at"))
        if signature.get("distribution_hash") != expected["distribution_hash"]:
            errors.append("distribution_signature distribution_hash stale")
        if signature.get("certificate_hash") != sha256_json(certificate):
            errors.append("distribution_signature certificate_hash mismatch")
        if signature.get("distribution_hash") != distribution_tree_hash():
            errors.append("distribution_hash != live distribution tree")

    expected_wasm_hash = lock_hashes.get("wasm_bundle_sha256") or certificate.get("wasm_bundle_hash")

    for platform, dirname in PLATFORM_BUNDLE_DIRS.items():
        bundle_dir = DISTRIBUTION_OUT_DIR / dirname
        platform_ok = True
        if not bundle_dir.is_dir():
            errors.append(f"missing platform bundle: {dirname}")
            platform_ok = False
        else:
            wasm_path = bundle_dir / "engine.wasm"
            cert_path = bundle_dir / "aevaran_release_certificate.json"
            manifest_path = bundle_dir / "aevaran_distribution_manifest.json"
            meta_path = bundle_dir / "bundle_meta.json"
            for required in (wasm_path, cert_path, manifest_path, meta_path):
                if not required.is_file():
                    errors.append(f"{dirname}: missing {required.name}")
                    platform_ok = False
            if wasm_path.is_file() and expected_wasm_hash:
                if sha256_file(wasm_path) != expected_wasm_hash:
                    errors.append(f"{dirname}: WASM hash != distribution.lock")
                    platform_ok = False
            if cert_path.is_file() and certificate:
                embedded = load_json(cert_path)
                if sha256_json(embedded) != sha256_json(certificate):
                    errors.append(f"{dirname}: embedded certificate mismatch")
                    platform_ok = False
        platforms_valid[platform] = platform_ok

    if not RUNTIME_MANIFEST_ASSET.is_file():
        errors.append("AstroApp/assets/distribution/runtime_manifest.json missing")
    elif RUNTIME_MANIFEST_ASSET.is_file() and MANIFEST_PATH.is_file():
        runtime = load_json(RUNTIME_MANIFEST_ASSET)
        manifest = load_json(MANIFEST_PATH)
        if runtime.get("engine_contract_version") != manifest.get("engine_contract_version"):
            errors.append("runtime_manifest engine_contract_version mismatch")

    valid = len(errors) == 0 and all(platforms_valid.values())
    return {
        "distribution_valid": valid,
        "platforms_valid": platforms_valid,
        "errors": errors,
    }


def main() -> int:
    report = verify_distribution_integrity()
    print(json.dumps(report, indent=2))
    if not report["distribution_valid"]:
        print("\nDISTRIBUTION_INTEGRITY_FAILED", file=sys.stderr)
        return 1
    print("\nDISTRIBUTION_INTEGRITY_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
