"""Deterministic artifact signing (Phase 25.C6)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from release.constants import SIGNATURE_PREFIX
from release.hash_utils import sha256_bytes, sha256_file

SIGNATURE_FILENAME = "signature.txt"
SIDECAR_FILENAME = ".orae-signature"


def canonical_manifest_bytes(manifest: dict[str, Any]) -> bytes:
    return json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode("utf-8")


def sign_manifest(manifest: dict[str, Any]) -> str:
    """Return ``ORAE-AEVARA-SIGNATURE-V1:<sha256>`` for canonical manifest JSON."""
    digest = sha256_bytes(canonical_manifest_bytes(manifest))
    return f"{SIGNATURE_PREFIX}{digest}"


def verify_signature(manifest: dict[str, Any], signature: str) -> bool:
    expected = sign_manifest(manifest)
    return signature.strip() == expected


def write_signature_file(path: Path, signature: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(signature + "\n", encoding="utf-8")


def embed_signature_targets(
    manifest: dict[str, Any],
    *,
    release_root: Path,
) -> str:
    """
    Write signature.txt at release root and sidecars for present platform bundles.
    """
    signature = sign_manifest(manifest)
    write_signature_file(release_root / SIGNATURE_FILENAME, signature)

    sidecar_dirs = [
        release_root / "windows",
        release_root / "linux",
        release_root / "android",
        release_root / "desktop-tauri",
        release_root / "wasm",
    ]
    for directory in sidecar_dirs:
        if directory.is_dir():
            write_signature_file(directory / SIDECAR_FILENAME, signature)

    manifest_copy = release_root / "manifest.json"
    if manifest_copy.is_file():
        write_signature_file(manifest_copy.parent / f"{SIGNATURE_FILENAME}", signature)

    return signature


def sign_file(path: Path) -> str:
    """Auxiliary file signature (single artifact)."""
    return f"{SIGNATURE_PREFIX}{sha256_file(path)}"


def parse_signature(raw: str) -> str | None:
    text = raw.strip()
    if not text.startswith(SIGNATURE_PREFIX):
        return None
    return text[len(SIGNATURE_PREFIX) :]
