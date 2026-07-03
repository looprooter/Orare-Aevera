"""Phase CLEAN-11 — install manifest writer (single authority record at install root)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from release.canonical_install import (
    CANONICAL_INSTALL_ROOT,
    INSTALL_MANIFEST_FILENAME,
    canonical_wasm_path,
    is_canonical_install_root,
)
from release.frontend_provenance import read_fpr
from release.hash_utils import sha256_file
from release.installer_assets import assert_certified_wasm_matches_freeze_lock, copy_certified_wasm
from release.runtime_identity import MOBILE_RUNTIME_IDENTITY

INSTALL_MANIFEST_SCHEMA = "orae-install-manifest/v1"


def build_install_manifest_record(
    *,
    package_root: Path,
    install_root: Path | None = None,
) -> dict[str, Any]:
    dist_dir = package_root / "frontend" / "dist"
    if not dist_dir.is_dir():
        raise FileNotFoundError(f"missing staged frontend/dist: {dist_dir}")

    fpr = read_fpr(dist_dir=dist_dir)
    wasm_sha = assert_certified_wasm_matches_freeze_lock()
    root = install_root or CANONICAL_INSTALL_ROOT

    identity_build_id = ""
    if MOBILE_RUNTIME_IDENTITY.is_file():
        identity = json.loads(MOBILE_RUNTIME_IDENTITY.read_text(encoding="utf-8"))
        identity_build_id = identity.get("build_id", "")

    launcher = package_root / "OraeAevara.exe"
    tauri = package_root / "tauri" / "OraeAevara.exe"

    return {
        "schema": INSTALL_MANIFEST_SCHEMA,
        "entry": fpr["entry_bundle"],
        "wasm_sha256": wasm_sha,
        "dist_tree_sha256": fpr["dist_tree_sha256"],
        "entry_bundle_sha256": fpr["entry_bundle_sha256"],
        "install_root": str(root),
        "build_id": identity_build_id or fpr["dist_tree_sha256"][:16],
        "timestamp": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "launcher_exe": str(launcher) if launcher.is_file() else None,
        "tauri_exe": str(tauri) if tauri.is_file() else None,
        "fpr_source": str(dist_dir / ".orae-frontend-provenance.json"),
    }


def write_embedded_install_manifest(dist_dir: Path) -> Path:
    """Write install_manifest.json into frontend/dist for Tauri embed + runtime fetch."""
    fpr = read_fpr(dist_dir=dist_dir)
    wasm_sha = assert_certified_wasm_matches_freeze_lock()
    identity_build_id = ""
    if MOBILE_RUNTIME_IDENTITY.is_file():
        identity = json.loads(MOBILE_RUNTIME_IDENTITY.read_text(encoding="utf-8"))
        identity_build_id = identity.get("build_id", "")

    record = {
        "schema": INSTALL_MANIFEST_SCHEMA,
        "entry": fpr["entry_bundle"],
        "wasm_sha256": wasm_sha,
        "dist_tree_sha256": fpr["dist_tree_sha256"],
        "entry_bundle_sha256": fpr["entry_bundle_sha256"],
        "install_root": str(CANONICAL_INSTALL_ROOT),
        "build_id": identity_build_id or fpr["dist_tree_sha256"][:16],
        "timestamp": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "fpr_source": str(dist_dir / ".orae-frontend-provenance.json"),
    }
    payload = json.dumps(record, indent=2, sort_keys=True) + "\n"
    path = dist_dir / INSTALL_MANIFEST_FILENAME
    path.write_text(payload, encoding="utf-8")
    return path


def write_install_manifest(
    package_root: Path,
    *,
    install_root: Path | None = None,
    mirror_to_frontend_dist: bool = True,
) -> Path:
    record = build_install_manifest_record(
        package_root=package_root,
        install_root=install_root,
    )
    payload = json.dumps(record, indent=2, sort_keys=True) + "\n"

    root_manifest = package_root / INSTALL_MANIFEST_FILENAME
    root_manifest.write_text(payload, encoding="utf-8")

    if mirror_to_frontend_dist:
        dist_manifest = package_root / "frontend" / "dist" / INSTALL_MANIFEST_FILENAME
        dist_manifest.parent.mkdir(parents=True, exist_ok=True)
        dist_manifest.write_text(payload, encoding="utf-8")

    return root_manifest


def materialize_canonical_wasm_copy(package_root: Path) -> Path:
    """Copy certified engine.wasm to {package}/wasm/engine.wasm for canonical runtime path."""
    dest = package_root / "wasm" / "engine.wasm"
    copy_certified_wasm(dest)
    return dest


def validate_staged_installation(package_root: Path) -> list[str]:
    """Return validation errors for staged install tree (pre/post Inno)."""
    from release.canonical_install import is_canonical_install_root
    from release.frontend_bundle_hygiene import assert_single_entry_bundle

    errors: list[str] = []
    manifest_path = package_root / INSTALL_MANIFEST_FILENAME
    if not manifest_path.is_file():
        errors.append(f"missing {INSTALL_MANIFEST_FILENAME}")
        return errors

    record = json.loads(manifest_path.read_text(encoding="utf-8"))
    install_root = record.get("install_root", "")
    if not is_canonical_install_root(install_root):
        errors.append(f"install_root is not canonical: {install_root}")

    dist_dir = package_root / "frontend" / "dist"
    if not dist_dir.is_dir():
        errors.append("missing frontend/dist")
        return errors

    try:
        only_entry = assert_single_entry_bundle(dist_dir)
        if only_entry != record.get("entry"):
            errors.append(f"single entry {only_entry} != manifest entry {record.get('entry')}")
    except Exception as exc:  # noqa: BLE001
        errors.append(str(exc))

    fpr = read_fpr(dist_dir=dist_dir)
    if fpr.get("entry_bundle") != record.get("entry"):
        errors.append("FPR entry_bundle != install manifest entry")
    if fpr.get("dist_tree_sha256") != record.get("dist_tree_sha256"):
        errors.append("FPR dist_tree_sha256 != install manifest dist_tree_sha256")

    wasm_path = package_root / "wasm" / "engine.wasm"
    if not wasm_path.is_file():
        errors.append(f"missing canonical wasm path: {wasm_path}")
    else:
        live = sha256_file(wasm_path)
        if live != record.get("wasm_sha256"):
            errors.append("wasm/engine.wasm SHA256 != install manifest wasm_sha256")

    return errors