"""Unified release manifest builder (Phase 25.C6)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from release.constants import (
    DIST_MANIFEST,
    product_release_version,
    read_engine_version_constants,
)
from release.hash_utils import sha256_file, sha256_tree

ROOT = Path(__file__).resolve().parents[1]

WASM_DIST = ROOT / "dist" / "wasm" / "engine.wasm"
MOBILE_WASM = ROOT / "AstroApp" / "assets" / "wasm" / "engine.wasm"
MOBILE_MANIFEST = ROOT / "AstroApp" / "assets" / "wasmManifest.json"
DESKTOP_FRONTEND = ROOT / "frontend" / "dist"
COSMOLOGY_ROOT = ROOT / "COSMOLOGY"
CALENDAR_ROOT = ROOT / "CALENDAR"


def _optional_hash(path: Path) -> str | None:
    return sha256_file(path) if path.is_file() else None


def _optional_tree_hash(path: Path) -> str | None:
    return sha256_tree(path) if path.is_dir() else None


def build_manifest(*, output: Path | None = None) -> dict[str, Any]:
    """Build and write ``dist/release_manifest.json``."""
    constants = read_engine_version_constants()
    aevara_state_hash: str | None = None
    temporal_fingerprint: str | None = None
    aevara_lock = ROOT / "contract" / "temporal" / "aevara_state.lock.json"
    if aevara_lock.is_file():
        aevara_doc = json.loads(aevara_lock.read_text(encoding="utf-8"))
        aevara_state_hash = sha256_file(aevara_lock)
        temporal_fingerprint = aevara_doc.get("temporal_fingerprint_sha256")

    hashes: dict[str, Any] = {
        "cosmology_tree_sha256": _optional_tree_hash(COSMOLOGY_ROOT),
        "calendar_tree_sha256": _optional_tree_hash(CALENDAR_ROOT),
        "wasm_binary_sha256": _optional_hash(WASM_DIST),
        "mobile_wasm_sha256": _optional_hash(MOBILE_WASM),
        "mobile_wasm_manifest_sha256": _optional_hash(MOBILE_MANIFEST),
        "desktop_bundle_sha256": _optional_tree_hash(DESKTOP_FRONTEND),
    }
    if aevara_state_hash:
        hashes["aevara_state_sha256"] = aevara_state_hash
    if temporal_fingerprint:
        hashes["temporal_fingerprint_sha256"] = temporal_fingerprint

    manifest: dict[str, Any] = {
        "manifest_version": "c6-v1",
        "product_release_version": constants["product_release_version"]
        or product_release_version(),
        "engine_contract_version": constants["engine_contract_version"],
        "engine_implementation_version": constants["engine_implementation_version"],
        "wasm_engine_version": constants["wasm_engine_version"],
        "calendar_artifact_id": constants["calendar_artifact_id"],
        "release_frozen": constants["release_frozen"],
        "hashes": hashes,
        "artifacts": {
            "wasm_dist": str(WASM_DIST.relative_to(ROOT)),
            "mobile_wasm": str(MOBILE_WASM.relative_to(ROOT)),
            "desktop_frontend": str(DESKTOP_FRONTEND.relative_to(ROOT)),
        },
    }

    wasm_hash = manifest["hashes"]["wasm_binary_sha256"]
    mobile_hash = manifest["hashes"]["mobile_wasm_sha256"]
    if wasm_hash and mobile_hash and wasm_hash != mobile_hash:
        raise RuntimeError(
            "mobile WASM hash mismatch vs dist/wasm — run scripts/stage_mobile_wasm.py"
        )

    registered = constants["wasm_engine_sha256_registered"]
    if registered and wasm_hash and registered != wasm_hash:
        raise RuntimeError(
            f"WASM hash drift: engine_version.py={registered} manifest={wasm_hash}"
        )

    out = output or DIST_MANIFEST
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return manifest


def load_manifest(path: Path | None = None) -> dict[str, Any]:
    target = path or DIST_MANIFEST
    return json.loads(target.read_text(encoding="utf-8"))
