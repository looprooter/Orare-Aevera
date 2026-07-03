"""Phase 10.9O — runtime identity lock (build-time certified fingerprints)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from release.aevara_state import LOCK_PATH, load_aevara_state_lock
from release.constants import ROOT

try:
    from engine.engine_version import ENGINE_IMPLEMENTATION_VERSION
except ImportError:
    ENGINE_IMPLEMENTATION_VERSION = "unknown"
from release.frontend_provenance import (
    ProvenanceError,
    read_fpr,
    read_ter,
    sha256_dist_tree,
    staging_ter_path,
    ter_path,
)
from release.hash_utils import sha256_file

RUNTIME_IDENTITY_SCHEMA = "orae-runtime-identity/v1"
RUNTIME_IDENTITY_FILENAME = "runtime_identity.json"
MOBILE_RUNTIME_IDENTITY = ROOT / "AstroApp" / "assets" / "runtime_identity.json"

DISTRIBUTION_LOCK = ROOT / "contract" / "release" / "distribution.lock.json"
RELEASE_CERTIFICATE = ROOT / "contract" / "release" / "aevaran_release_certificate.json"


def _read_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise FileNotFoundError(f"missing {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def _sha256_json_file(path: Path) -> str:
    return sha256_file(path)


def build_runtime_identity_record(
    *,
    dist_dir: Path,
    tauri_exe: Path | None = None,
    ter_file: Path | None = None,
) -> dict[str, Any]:
    fpr = read_fpr(dist_dir=dist_dir)
    aevara = load_aevara_state_lock()
    dist_lock = _read_json(DISTRIBUTION_LOCK)
    release_cert = _read_json(RELEASE_CERTIFICATE)

    ter: dict[str, Any] | None = None
    if ter_file and ter_file.is_file():
        ter = read_ter(ter_file)
    elif tauri_exe and tauri_exe.is_file():
        try:
            ter = read_ter(ter_path(tauri_exe.parent))
        except ProvenanceError:
            ter = None

    record: dict[str, Any] = {
        "schema": RUNTIME_IDENTITY_SCHEMA,
        "build_id": fpr["dist_tree_sha256"][:16],
        "frontend_bundle": fpr["entry_bundle"],
        "frontend_bundle_sha256": fpr["entry_bundle_sha256"],
        "frontend_dist_tree_sha256": fpr["dist_tree_sha256"],
        "engine_wasm_sha256": aevara["wasm_sha256"],
        "artifact_pack_version": aevara["artifact_pack_version"],
        "aevara_state_sha256": _sha256_json_file(LOCK_PATH),
        "distribution_lock_sha256": _sha256_json_file(DISTRIBUTION_LOCK),
        "release_certificate_sha256": _sha256_json_file(RELEASE_CERTIFICATE),
        "calendar_version": aevara["calendar_model_id"],
        "cosmology_version": aevara["cosmology_version"],
        "engine_version": ENGINE_IMPLEMENTATION_VERSION,
        "engine_contract_version": aevara["engine_contract_version"],
        "distribution_release_version": dist_lock.get("release_version"),
        "release_certificate_version": release_cert.get("release_version"),
    }

    if ter is not None:
        record["tauri_binary_sha256"] = ter.get("cargo_binary_sha256")
        record["embedded_entry_bundle"] = ter.get("embedded_entry_bundle")
        record["embedded_frontend_dist_tree_sha256"] = ter.get(
            "frontend_provenance_dist_tree_sha256"
        )

    if tauri_exe and tauri_exe.is_file():
        record["tauri_binary_sha256"] = sha256_file(tauri_exe)

    return record


def write_runtime_identity(
    *,
    dist_dir: Path,
    tauri_exe: Path | None = None,
    ter_file: Path | None = None,
    package_tree: Path | None = None,
) -> Path:
    frontend_record = build_runtime_identity_record(dist_dir=dist_dir)
    MOBILE_RUNTIME_IDENTITY.parent.mkdir(parents=True, exist_ok=True)
    MOBILE_RUNTIME_IDENTITY.write_text(
        json.dumps(frontend_record, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    dist_identity = dist_dir / RUNTIME_IDENTITY_FILENAME
    dist_identity.write_text(
        json.dumps(frontend_record, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    if package_tree is not None and (tauri_exe is not None or ter_file is not None):
        release_record = build_runtime_identity_record(
            dist_dir=dist_dir,
            tauri_exe=tauri_exe,
            ter_file=ter_file,
        )
        release_dir = package_tree / "release"
        release_dir.mkdir(parents=True, exist_ok=True)
        (release_dir / RUNTIME_IDENTITY_FILENAME).write_text(
            json.dumps(release_record, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )

    return MOBILE_RUNTIME_IDENTITY


def assert_runtime_identity_parity(
    *,
    dist_dir: Path,
    tauri_exe: Path,
    package_tree: Path | None = None,
) -> None:
    """Build-time gate: TER embed must match FPR and runtime identity lock."""
    fpr = read_fpr(dist_dir=dist_dir)
    ter_path_resolved = (
        staging_ter_path(package_tree)
        if package_tree is not None and staging_ter_path(package_tree).is_file()
        else ter_path(tauri_exe.parent)
    )
    ter = read_ter(ter_path_resolved)
    errors: list[str] = []
    if ter.get("embedded_entry_bundle") != fpr.get("entry_bundle"):
        errors.append(
            "TER embedded_entry_bundle != FPR entry_bundle "
            f"({ter.get('embedded_entry_bundle')} != {fpr.get('entry_bundle')})"
        )
    if ter.get("frontend_provenance_dist_tree_sha256") != fpr.get("dist_tree_sha256"):
        errors.append("TER dist tree hash != FPR dist tree hash")
    if ter.get("cargo_binary_sha256") != sha256_file(tauri_exe):
        errors.append("TER cargo_binary_sha256 != staged tauri binary")
    if errors:
        raise ProvenanceError("runtime identity parity failed:\n  " + "\n  ".join(errors))


def assert_staged_frontend_byte_parity(*, source_dist: Path, package_tree: Path) -> None:
    """Installer tree frontend/dist must be byte-identical to the certified export."""
    staged = package_tree / "frontend" / "dist"
    if not staged.is_dir():
        raise ProvenanceError(f"missing staged frontend/dist: {staged}")
    src_hash = sha256_dist_tree(source_dist)
    staged_hash = sha256_dist_tree(staged)
    if src_hash != staged_hash:
        raise ProvenanceError(
            "staged frontend/dist tree != certified frontend/dist "
            f"({staged_hash} != {src_hash})"
        )
