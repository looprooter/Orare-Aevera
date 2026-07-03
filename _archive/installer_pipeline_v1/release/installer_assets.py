"""Embed release manifest, WASM, and signatures into installer payloads (Phase 25.C7)."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

from release.aevara_state import copy_aevara_state_to_release
from release.artifact_signer import sign_manifest, verify_signature
from release.constants import ROOT
from release.hash_utils import sha256_file
from release.manifest_builder import build_manifest

WASM_SRC = ROOT / "dist" / "wasm" / "engine.wasm"
FREEZE_LOCK_PATH = ROOT / "contract" / "freeze" / "contract.freeze.lock.json"
WASM_MANIFEST_SRC = ROOT / "AstroApp" / "assets" / "wasmManifest.json"
RUNTIME_IDENTITY_SRC = ROOT / "AstroApp" / "assets" / "runtime_identity.json"
DISTRIBUTION_LOCK_SRC = ROOT / "contract" / "release" / "distribution.lock.json"
RELEASE_CERTIFICATE_SRC = ROOT / "contract" / "release" / "aevaran_release_certificate.json"

RELEASE_SUBDIR = "release"
WASM_SUBDIR = "wasm"
MANIFEST_FILENAME = "release_manifest.json"
SIGNATURE_FILENAME = "signature.txt"
WASM_MANIFEST_FILENAME = "wasmManifest.json"
OFFLINE_FLAG_FILENAME = "OFFLINE_ONLY.flag"
TRACE_ENV = "ORAE_STATIC_FRONTEND_TRACE"


def _installer_trace(msg: str) -> None:
    import os

    if os.environ.get(TRACE_ENV) == "1":
        print(f"[build_static_frontend trace] {msg}", flush=True)


def certified_wasm_path() -> Path:
    """Single source of truth for installer WASM — dist/wasm/engine.wasm only."""
    return WASM_SRC


def certified_wasm_sha256() -> str:
    path = certified_wasm_path()
    if not path.is_file():
        raise FileNotFoundError(
            f"missing certified WASM: {path.relative_to(ROOT)} — run scripts/build_wasm_engine.py"
        )
    return sha256_file(path)


def assert_certified_wasm_matches_freeze_lock() -> str:
    """
    Assert dist/wasm/engine.wasm matches contract.freeze.lock.json wasm_artifact_sha256.
    Returns the certified SHA256. Fails build on mismatch — no fallback or rebuild.
    """
    wasm_hash = certified_wasm_sha256()
    if not FREEZE_LOCK_PATH.is_file():
        raise FileNotFoundError(f"missing freeze lock: {FREEZE_LOCK_PATH.relative_to(ROOT)}")
    lock = json.loads(FREEZE_LOCK_PATH.read_text(encoding="utf-8"))
    expected = lock.get("wasm_artifact_sha256")
    if not expected:
        raise RuntimeError("freeze lock missing wasm_artifact_sha256")
    if wasm_hash != expected:
        raise RuntimeError(
            f"certified WASM hash mismatch: dist/wasm/engine.wasm={wasm_hash} "
            f"!= freeze lock {expected}"
        )
    return wasm_hash


def copy_certified_wasm(dest: Path) -> Path:
    """Pure copy from dist/wasm/engine.wasm — no transforms."""
    _installer_trace(f"ENTER copy_certified_wasm dest={dest}")
    src = certified_wasm_path()
    assert_certified_wasm_matches_freeze_lock()
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dest)
    return dest


def synchronize_wasm_copies_under(root: Path) -> list[Path]:
    """
    Overwrite every engine*.wasm under ``root`` with certified dist/wasm/engine.wasm.

    Use ONLY on pre-embed trees (e.g. frontend/dist export root) **before** ``tauri build``.
    Never call on installer package trees after the Tauri binary is built — that mutates
    on-disk frontend/dist without updating the executable embed. Use
    :func:`synchronize_package_wasm_metadata` for post-embed installer metadata paths.
    """
    _installer_trace(f"ENTER synchronize_wasm_copies_under root={root}")
    assert_certified_wasm_matches_freeze_lock()
    updated: list[Path] = []

    for path in sorted(root.rglob("*.wasm")):
        if path.name.startswith("engine"):
            copy_certified_wasm(path)
            updated.append(path)

    wasm_target = root / "assets" / "wasm" / "engine.wasm"
    if not wasm_target.is_file():
        wasm_target.parent.mkdir(parents=True, exist_ok=True)
        copy_certified_wasm(wasm_target)
        updated.append(wasm_target)

    _installer_trace(f"EXIT synchronize_wasm_copies_under updated={len(updated)}")
    return updated


def synchronize_package_wasm_metadata(package_root: Path) -> list[Path]:
    """
    Sync certified WASM into installer metadata mirrors only.

    Does **not** touch ``frontend/dist`` — the WebView embed must already match
  certified bytes from the pre-embed frontend export + Tauri build.
    """
    assert_certified_wasm_matches_freeze_lock()
    updated: list[Path] = []
    for rel in (
        Path("release") / "wasm" / "engine.wasm",
        Path("assets") / "engine.wasm",
    ):
        dest = package_root / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        copy_certified_wasm(dest)
        updated.append(dest)
    return updated


def assert_wasm_tree_matches_certified(root: Path) -> None:
    """Verify every engine*.wasm under root is byte-identical to certified WASM."""
    cert_hash = assert_certified_wasm_matches_freeze_lock()
    errors: list[str] = []
    for path in sorted(root.rglob("*.wasm")):
        if not path.name.startswith("engine"):
            continue
        digest = sha256_file(path)
        if digest != cert_hash:
            try:
                rel = path.relative_to(root)
            except ValueError:
                rel = path
            errors.append(f"{rel}: {digest} != {cert_hash}")
    if errors:
        raise RuntimeError("installer WASM copy chain mismatch:\n  " + "\n  ".join(errors))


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

    assert_certified_wasm_matches_freeze_lock()
    copy_certified_wasm(wasm_dir / "engine.wasm")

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

    copy_aevara_state_to_release(release_dir)

    if RUNTIME_IDENTITY_SRC.is_file():
        shutil.copy2(RUNTIME_IDENTITY_SRC, release_dir / "runtime_identity.json")
    if DISTRIBUTION_LOCK_SRC.is_file():
        shutil.copy2(DISTRIBUTION_LOCK_SRC, release_dir / "distribution.lock.json")
    if RELEASE_CERTIFICATE_SRC.is_file():
        shutil.copy2(
            RELEASE_CERTIFICATE_SRC,
            release_dir / "aevaran_release_certificate.json",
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
