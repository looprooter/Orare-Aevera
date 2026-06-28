"""Embed release manifest, WASM, and signatures into installer payloads (Phase 25.C7)."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

from release.artifact_signer import sign_manifest, verify_signature
from release.constants import ROOT
from release.manifest_builder import build_manifest

WASM_SRC = ROOT / "dist" / "wasm" / "engine.wasm"
WASM_MANIFEST_SRC = ROOT / "AstroApp" / "assets" / "wasmManifest.json"

RELEASE_SUBDIR = "release"
WASM_SUBDIR = "wasm"
MANIFEST_FILENAME = "release_manifest.json"
SIGNATURE_FILENAME = "signature.txt"
WASM_MANIFEST_FILENAME = "wasmManifest.json"
OFFLINE_FLAG_FILENAME = "OFFLINE_ONLY.flag"


def embed_installer_assets(
    package_root: Path,
    *,
    manifest: dict[str, Any] | None = None,
) -> Path:
    """
    Copy WASM engine, wasmManifest, signed release manifest, and offline flag
    into ``package_root/release/``.
    """
    release_dir = package_root / RELEASE_SUBDIR
    wasm_dir = release_dir / WASM_SUBDIR
    wasm_dir.mkdir(parents=True, exist_ok=True)

    if not WASM_SRC.is_file():
        raise FileNotFoundError(
            f"missing {WASM_SRC.relative_to(ROOT)} — run scripts/build_wasm_engine.py"
        )
    shutil.copy2(WASM_SRC, wasm_dir / "engine.wasm")

    if WASM_MANIFEST_SRC.is_file():
        shutil.copy2(WASM_MANIFEST_SRC, release_dir / WASM_MANIFEST_FILENAME)

    if manifest is None:
        manifest = build_manifest()

    manifest_path = release_dir / MANIFEST_FILENAME
    manifest_path.write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    signature = sign_manifest(manifest)
    (release_dir / SIGNATURE_FILENAME).write_text(signature + "\n", encoding="utf-8")
    (release_dir / OFFLINE_FLAG_FILENAME).write_text(
        "offline_only=1\nengine_contract=v1\n",
        encoding="utf-8",
    )

    return release_dir


def verify_embedded_assets(package_root: Path) -> list[str]:
    """Return validation errors for embedded release assets."""
    from release.manifest_verify import verify_embedded_release_assets

    return verify_embedded_release_assets(package_root).errors


def copy_release_metadata_to(output_dir: Path, *, manifest: dict[str, Any] | None = None) -> None:
    """Write manifest + signature directly into a platform output directory."""
    output_dir.mkdir(parents=True, exist_ok=True)
    if manifest is None:
        manifest = build_manifest()
    (output_dir / MANIFEST_FILENAME).write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    signature = sign_manifest(manifest)
    (output_dir / SIGNATURE_FILENAME).write_text(signature + "\n", encoding="utf-8")
