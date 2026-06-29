"""Phase 27C — published release bundle contract validation."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import shutil

from release.artifact_scan import scan_tree
from release.constants import ROOT, product_release_version, read_engine_version_constants, release_tree_root
from release.hash_utils import sha256_file
from release.manifest_builder import build_manifest
from release.manifest_verify import verify_release_tree_integrity
from release.reproducibility_verify import verify_manifest_rebuild_stable

CI_GATE_VERSION = "27D-sealed"
BUILD_MODE = "sealed"

FORBIDDEN_PATH_FRAGMENTS = (
    "embedded_python",
    "legacy/",
    "legacy\\",
    "/api/",
    "\\api\\",
    "packaging/runtime_manifest.json",
    "packaging\\runtime_manifest.json",
)

REQUIRED_PATHS = (
    "manifest.json",
    "signature.txt",
    "wasm/engine.wasm",
    "installer_config.json",
)

SEALED_REQUIRED_PATHS = REQUIRED_PATHS + (
    "installers/installer_seal.json",
    "reproducibility_lock.json",
)


@dataclass
class ArtifactContractResult:
    ok: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    platforms_present: list[str] = field(default_factory=list)


def validate_release_bundle(
    release_root: Path | None = None,
    *,
    sealed: bool = False,
) -> ArtifactContractResult:
    """Validate dist/release/v<version>/ against the 27C/27D publication contract."""
    root = release_root or release_tree_root()
    result = ArtifactContractResult(ok=True)

    if not root.is_dir():
        result.errors.append(f"release bundle missing: {root.relative_to(ROOT)}")
        result.ok = False
        return result

    required = SEALED_REQUIRED_PATHS if sealed else REQUIRED_PATHS
    for rel in required:
        if not (root / rel).is_file():
            result.errors.append(f"missing required artifact: {rel}")
            result.ok = False

    for platform in ("desktop-tauri", "windows", "linux", "android", "ios"):
        plat_dir = root / platform
        if plat_dir.is_dir() and any(plat_dir.iterdir()):
            result.platforms_present.append(platform)
        else:
            result.warnings.append(f"platform bundle absent or empty: {platform}/")

    for path in root.rglob("*"):
        rel = path.relative_to(root).as_posix().lower()
        for forbidden in FORBIDDEN_PATH_FRAGMENTS:
            if forbidden.replace("\\", "/") in rel:
                result.errors.append(f"forbidden publish path: {rel}")
                result.ok = False

    scan = scan_tree(root)
    if scan.forbidden_hits:
        result.errors.extend(f"artifact scan: {hit}" for hit in scan.forbidden_hits)
        result.ok = False

    integrity = verify_release_tree_integrity(root)
    if not integrity.ok:
        result.errors.extend(integrity.errors)
        result.ok = False

    staged_manifest = root / "manifest.json"
    if staged_manifest.is_file():
        try:
            staged = json.loads(staged_manifest.read_text(encoding="utf-8"))
            canonical = build_manifest(output=ROOT / ".dry_run_manifest_check.json")
            (ROOT / ".dry_run_manifest_check.json").unlink(missing_ok=True)
            for key in (
                "product_release_version",
                "engine_contract_version",
                "wasm_engine_version",
                "calendar_artifact_id",
            ):
                if staged.get(key) != canonical.get(key):
                    result.errors.append(
                        f"manifest.json {key} mismatch vs release/manifest_builder.py"
                    )
                    result.ok = False
        except OSError as exc:
            result.errors.append(f"manifest authority check failed: {exc}")
            result.ok = False

    legacy_runtime_manifest = ROOT / "packaging" / "runtime_manifest.json"
    if legacy_runtime_manifest.is_file():
        result.errors.append("packaging/runtime_manifest.json must not exist in publish context")
        result.ok = False

    if sealed:
        seal_path = root / "installers" / "installer_seal.json"
        if seal_path.is_file():
            try:
                seal = json.loads(seal_path.read_text(encoding="utf-8"))
                if not seal.get("sealed"):
                    result.errors.append("installers/installer_seal.json sealed != true")
                    result.ok = False
            except json.JSONDecodeError as exc:
                result.errors.append(f"installer_seal.json invalid: {exc}")
                result.ok = False

    return result


def build_reproducibility_lock_snapshot() -> dict[str, Any]:
    constants = read_engine_version_constants()
    stable = verify_manifest_rebuild_stable()
    return {
        "artifact_version": constants["product_release_version"] or product_release_version(),
        "engine_contract": constants["engine_contract_version"],
        "wasm_engine": constants["wasm_engine_version"],
        "calendar_artifact": constants["calendar_artifact_id"],
        "release_frozen": constants["release_frozen"],
        "manifest_rebuild_stable": stable.ok,
        "manifest_rebuild_errors": stable.errors,
    }


def build_publication_metadata(
    *,
    certification_record: dict[str, Any],
    release_root: Path | None = None,
) -> dict[str, Any]:
    root = release_root or release_tree_root()
    cert_hash = certification_record.get("certification_hash", "")
    wasm_path = root / "wasm" / "engine.wasm"
    return {
        "artifact_version": certification_record.get("version"),
        "engine_contract": certification_record.get("engine_contract"),
        "wasm_engine": certification_record.get("wasm_engine"),
        "calendar_artifact": certification_record.get("calendar_artifact"),
        "build_mode": BUILD_MODE,
        "ci_gate_version": CI_GATE_VERSION,
        "certification_hash": cert_hash,
        "git_commit": certification_record.get("git_commit"),
        "wasm_binary_sha256": sha256_file(wasm_path) if wasm_path.is_file() else None,
        "dry_run": certification_record.get("dry_run", False),
        "certified": certification_record.get("certified", False),
        "publish_status": certification_record.get(
            "publish_status", "pending_external_auth_setup"
        ),
    }


def assemble_publication_artifacts(
    *,
    certification_record: dict[str, Any],
    release_root: Path | None = None,
    sealed: bool = False,
) -> Path:
    """Write metadata + lock snapshot into the versioned release bundle."""
    root = release_root or release_tree_root()
    root.mkdir(parents=True, exist_ok=True)

    wasm_src = root / "wasm" / "engine.wasm"
    if wasm_src.is_file():
        shutil.copy2(wasm_src, root / "engine.wasm")

    metadata_dir = root / "metadata"
    metadata_dir.mkdir(parents=True, exist_ok=True)

    lock_path = root / "reproducibility_lock.json"
    lock_path.write_text(
        json.dumps(build_reproducibility_lock_snapshot(), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    meta = build_publication_metadata(
        certification_record=certification_record,
        release_root=root,
    )
    (metadata_dir / "release_artifact.json").write_text(
        json.dumps(meta, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    cert_copy = root / "release_certification.json"
    cert_copy.write_text(
        json.dumps(certification_record, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return root
