"""Phase 26E.3 — authoritative release manifest and signature verification."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from release.artifact_signer import sign_manifest, verify_signature
from release.constants import ROOT, read_engine_version_constants
from release.hash_utils import sha256_file
from release.aevara_state import INSTALLER_STATE_FILENAME, verify_aevara_state
from release.installer_assets import (
    MANIFEST_FILENAME,
    OFFLINE_FLAG_FILENAME,
    RELEASE_SUBDIR,
    SIGNATURE_FILENAME,
    WASM_MANIFEST_FILENAME,
    WASM_SUBDIR,
)
from release.manifest_builder import build_manifest

METADATA_SUFFIXES = frozenset({".json", ".txt", ".flag"})


@dataclass
class ManifestVerifyResult:
    ok: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    manifest_verified: bool = False
    signature_verified: bool = False

    def merge(self, other: ManifestVerifyResult) -> None:
        self.errors.extend(other.errors)
        self.warnings.extend(other.warnings)
        self.manifest_verified = self.manifest_verified or other.manifest_verified
        self.signature_verified = self.signature_verified or other.signature_verified
        if not other.ok:
            self.ok = False


def _find_file(root: Path, name: str) -> Path | None:
    direct = root / name
    if direct.is_file():
        return direct
    matches = sorted(root.rglob(name))
    return matches[0] if matches else None


def _find_wasm_manifest(root: Path) -> Path | None:
    for candidate in (
        root / "wasmManifest.json",
        root / "assets" / "wasmManifest.json",
        root / "release" / "wasmManifest.json",
    ):
        if candidate.is_file():
            return candidate
    return _find_file(root, "wasmManifest.json")


def verify_signature_for_paths(manifest_path: Path, signature_path: Path) -> ManifestVerifyResult:
    result = ManifestVerifyResult(ok=True)
    if not manifest_path.is_file():
        result.errors.append(f"missing manifest: {manifest_path}")
        result.ok = False
        return result
    result.manifest_verified = True

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not signature_path.is_file():
        result.errors.append(f"missing signature: {signature_path}")
        result.ok = False
        return result

    signature = signature_path.read_text(encoding="utf-8").strip()
    if not verify_signature(manifest, signature):
        result.errors.append("manifest signature mismatch vs signature.txt")
        result.ok = False
        return result

    result.signature_verified = True
    result.ok = True
    return result


def verify_version(manifest: dict[str, Any]) -> ManifestVerifyResult:
    """Cross-check manifest version fields against engine_version.py."""
    result = ManifestVerifyResult(ok=True, manifest_verified=True)
    constants = read_engine_version_constants()
    expected_fields = {
        "product_release_version": constants["product_release_version"],
        "engine_contract_version": constants["engine_contract_version"],
        "wasm_engine_version": constants["wasm_engine_version"],
        "calendar_artifact_id": constants["calendar_artifact_id"],
    }
    for key, expected in expected_fields.items():
        actual = manifest.get(key)
        if actual != expected:
            result.errors.append(
                f"manifest {key}={actual!r} != engine_version.py {expected!r}"
            )
    result.ok = not result.errors
    return result


def verify_engine_version(manifest: dict[str, Any]) -> ManifestVerifyResult:
    """Alias for contract/engine identity fields (subset of verify_version)."""
    return verify_version(manifest)


def verify_hashes(manifest: dict[str, Any], release_root: Path) -> ManifestVerifyResult:
    result = ManifestVerifyResult(ok=True, manifest_verified=True)
    hashes = manifest.get("hashes") or {}

    wasm_hash = hashes.get("wasm_binary_sha256")
    wasm_path = release_root / "wasm" / "engine.wasm"
    if wasm_hash and wasm_path.is_file():
        actual = sha256_file(wasm_path)
        if actual != wasm_hash:
            result.errors.append("wasm/engine.wasm hash != manifest hashes.wasm_binary_sha256")

    mobile_manifest_hash = hashes.get("mobile_wasm_manifest_sha256")
    mobile_manifest = ROOT / "AstroApp" / "assets" / "wasmManifest.json"
    if mobile_manifest_hash and mobile_manifest.is_file():
        actual = sha256_file(mobile_manifest)
        if actual != mobile_manifest_hash:
            result.errors.append("wasmManifest.json hash != manifest hashes.mobile_wasm_manifest_sha256")

    result.ok = not result.errors
    return result


def verify_manifest(manifest_path: Path) -> ManifestVerifyResult:
    """Load and validate a release manifest file."""
    result = ManifestVerifyResult(ok=True)
    if not manifest_path.is_file():
        result.errors.append(f"missing manifest: {manifest_path}")
        result.ok = False
        return result

    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        result.errors.append(f"invalid manifest JSON: {exc}")
        result.ok = False
        return result

    result.manifest_verified = True
    version = verify_version(manifest)
    result.merge(version)
    return result


def verify_embedded_release_assets(package_root: Path) -> ManifestVerifyResult:
    """Verify embedded release/ manifest, signature, wasm, and offline flag in a package tree."""
    result = ManifestVerifyResult(ok=True)
    release_dir = package_root / RELEASE_SUBDIR

    wasm_path = release_dir / WASM_SUBDIR / "engine.wasm"
    manifest_path = release_dir / MANIFEST_FILENAME
    signature_path = release_dir / SIGNATURE_FILENAME
    offline_flag = release_dir / OFFLINE_FLAG_FILENAME
    aevara_state_path = release_dir / INSTALLER_STATE_FILENAME

    for path, label in (
        (wasm_path, "WASM engine"),
        (manifest_path, "release manifest"),
        (signature_path, "signature"),
        (offline_flag, "offline flag"),
        (aevara_state_path, "aevara state"),
    ):
        if not path.is_file():
            result.errors.append(
                f"missing {label}: {path.relative_to(ROOT) if path.is_relative_to(ROOT) else path}"
            )

    if manifest_path.is_file() and signature_path.is_file():
        sig_result = verify_signature_for_paths(manifest_path, signature_path)
        result.merge(sig_result)

    if aevara_state_path.is_file():
        try:
            state = json.loads(aevara_state_path.read_text(encoding="utf-8"))
            state_errors = verify_aevara_state(state)
            for err in state_errors:
                result.errors.append(f"aevara_state: {err}")
            wasm_hash = sha256_file(wasm_path) if wasm_path.is_file() else None
            if wasm_hash and state.get("wasm_sha256") and wasm_hash != state["wasm_sha256"]:
                result.errors.append("aevara_state wasm_sha256 != embedded engine.wasm")
        except json.JSONDecodeError as exc:
            result.errors.append(f"invalid aevara_state.json: {exc}")

    result.ok = not result.errors
    return result


def verify_staged_rebuild_match(release_root: Path) -> ManifestVerifyResult:
    """Staged manifest.json must match rebuild of current artifacts and signature."""
    result = ManifestVerifyResult(ok=True)
    staged_path = release_root / "manifest.json"
    if not staged_path.is_file():
        result.warnings.append(f"{release_root.name}: no staged manifest.json — skip rebuild compare")
        return result

    staged = json.loads(staged_path.read_text(encoding="utf-8"))
    rebuilt = build_manifest()
    if staged != rebuilt:
        result.errors.append(
            f"{release_root.name}: staged manifest.json differs from rebuild of current artifacts"
        )

    staged_sig = (release_root / "signature.txt").read_text(encoding="utf-8").strip()
    expected_sig = sign_manifest(staged)
    if staged_sig != expected_sig:
        result.errors.append(f"{release_root.name}: staged signature.txt does not match staged manifest")

    result.manifest_verified = True
    result.signature_verified = staged_sig == expected_sig
    result.ok = not result.errors
    return result


def verify_release_tree_integrity(release_root: Path) -> ManifestVerifyResult:
    """Cross-check versioned release tree manifest, signature, installer config, and wasm hashes."""
    combined = ManifestVerifyResult(ok=True)
    manifest_path = release_root / "manifest.json"
    signature_path = release_root / "signature.txt"
    installer_config_path = release_root / "installer_config.json"

    if not manifest_path.is_file():
        combined.errors.append("missing manifest.json for integrity verification")
        combined.ok = False
        return combined

    sig_result = verify_signature_for_paths(manifest_path, signature_path)
    combined.merge(sig_result)

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    combined.merge(verify_version(manifest))
    combined.merge(verify_hashes(manifest, release_root))

    if installer_config_path.is_file():
        installer = json.loads(installer_config_path.read_text(encoding="utf-8"))
        if installer.get("version") != manifest.get("product_release_version"):
            combined.errors.append("installer_config.json version != manifest product_release_version")
        if installer.get("engine_contract_version") != manifest.get("engine_contract_version"):
            combined.errors.append("installer_config.json engine_contract_version mismatch")
        if installer.get("calendar_artifact_id") != manifest.get("calendar_artifact_id"):
            combined.errors.append("installer_config.json calendar_artifact_id mismatch")

    nested_manifest = _find_file(release_root, MANIFEST_FILENAME)
    if nested_manifest and nested_manifest != manifest_path:
        nested = json.loads(nested_manifest.read_text(encoding="utf-8"))
        nested_sig_path = nested_manifest.parent / SIGNATURE_FILENAME
        if nested_sig_path.is_file():
            nested_sig = nested_sig_path.read_text(encoding="utf-8").strip()
            if not verify_signature(nested, nested_sig):
                combined.errors.append(
                    f"nested release manifest signature mismatch: {nested_manifest.relative_to(release_root)}"
                )
                combined.signature_verified = False

    wasm_manifest_path = _find_wasm_manifest(release_root)
    if wasm_manifest_path and wasm_manifest_path.is_file():
        try:
            json.loads(wasm_manifest_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            combined.errors.append(f"invalid wasmManifest.json: {exc}")

    combined.ok = not combined.errors
    return combined
