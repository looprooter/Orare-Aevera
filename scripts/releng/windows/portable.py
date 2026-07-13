"""Windows portable ZIP packaging from a Release Snapshot (REL-2B.1).

Wraps frozen desktop / runtime / science artifact references.
Never rebuilds science or invokes BUILD_GRAPH.
"""

from __future__ import annotations

import hashlib
import shutil
import tempfile
import zipfile
from pathlib import Path
from typing import Any

from releng.common.hashing import sha256_file
from releng.common.lifecycle import PackagingResult, run_packaging
from releng.common.paths import packages_dir, resolve_repo_path, to_repo_relative
from releng.common.snapshot import ArtifactRef, SnapshotView
from releng.common.validation import PackagingGateError

BUILDER_IDENTITY: dict[str, str] = {
    "name": "build_windows_release.py",
    "module": "releng.windows.portable",
}

PLATFORM = "windows"


class WindowsPortableError(PackagingGateError):
    """Windows portable packaging failure."""


def package_filename(product_version: str) -> str:
    version = str(product_version).strip()
    if not version:
        raise WindowsPortableError("product version missing from snapshot")
    return f"OraeAevara-{version}-windows-portable.zip"


def build_windows_portable(
    snapshot_id: str,
    *,
    snapshot_manifest_path: Path | None = None,
    require_certified: bool = True,
    output_dir: Path | None = None,
    force: bool = False,
) -> PackagingResult:
    """
    Consume a Release Snapshot and emit a Windows portable ZIP + package manifest.

    Uses the shared REL-2A packaging lifecycle.
    """

    def _package(snapshot: SnapshotView) -> Path:
        return create_portable_zip(
            snapshot,
            output_dir=output_dir,
            force=force,
        )

    return run_packaging(
        snapshot_id,
        PLATFORM,
        _package,
        BUILDER_IDENTITY,
        require_certified=require_certified,
        snapshot_manifest_path=snapshot_manifest_path,
    )


def create_portable_zip(
    snapshot: SnapshotView,
    *,
    output_dir: Path | None = None,
    force: bool = False,
) -> Path:
    """Stage snapshot artifacts and write the portable ZIP. Returns package path."""
    out_dir = output_dir if output_dir is not None else packages_dir(PLATFORM)
    out_dir.mkdir(parents=True, exist_ok=True)

    zip_name = package_filename(snapshot.product_version)
    zip_path = out_dir / zip_name
    if zip_path.exists():
        if not force:
            raise WindowsPortableError(
                f"Package output already exists (refuse overwrite): {zip_path}\n"
                "Pass force=True / --force to replace explicitly."
            )
        zip_path.unlink()

    with tempfile.TemporaryDirectory(prefix="orae-windows-portable-") as tmp:
        staging = Path(tmp)
        app_root = stage_portable_tree(snapshot, staging)
        _zip_directory(app_root, zip_path)

    if not zip_path.is_file():
        raise WindowsPortableError(f"Failed to create package: {zip_path}")
    return zip_path


def stage_portable_tree(snapshot: SnapshotView, staging_root: Path) -> Path:
    """
    Build disposable OraeAevara/ tree from snapshot artifact references.

    Staging is not an artifact authority.
    """
    app_root = staging_root / "OraeAevara"
    app_root.mkdir(parents=True, exist_ok=True)

    artifacts = snapshot.artifacts
    if "desktop_shell" not in artifacts:
        raise WindowsPortableError(
            "Windows portable packaging requires core_artifacts.desktop_shell "
            "in the Release Snapshot."
        )

    _stage_desktop_shell(artifacts["desktop_shell"], app_root)

    if "runtime_bundle" in artifacts:
        _stage_directory_artifact(
            artifacts["runtime_bundle"],
            app_root / "runtime",
            label="runtime_bundle",
        )

    if "calendar_wasm" in artifacts:
        calendar_dir = app_root / "calendar"
        calendar_dir.mkdir(parents=True, exist_ok=True)
        _stage_file_artifact(
            artifacts["calendar_wasm"],
            calendar_dir / "engine.wasm",
            label="calendar_wasm",
        )

    if "cosmology_bundle" in artifacts:
        cos_dir = app_root / "cosmology"
        cos_dir.mkdir(parents=True, exist_ok=True)
        _stage_file_artifact(
            artifacts["cosmology_bundle"],
            cos_dir / "cosmology_bundle.zip",
            label="cosmology_bundle",
        )

    if "uaec" in artifacts:
        _stage_directory_artifact(
            artifacts["uaec"],
            app_root / "uaec",
            label="uaec",
        )

    if "frontend" in artifacts:
        front_dir = app_root / "frontend"
        front_dir.mkdir(parents=True, exist_ok=True)
        src = resolve_repo_path(artifacts["frontend"].path)
        _stage_file_artifact(
            artifacts["frontend"],
            front_dir / src.name,
            label="frontend",
        )
    elif "frontend_provenance_file" in artifacts:
        # Stage the frontend tree that owns the FPR when entry bundle was not pinned.
        fpr = resolve_repo_path(artifacts["frontend_provenance_file"].path)
        _verify_file_hash(fpr, artifacts["frontend_provenance_file"].sha256, "frontend_provenance_file")
        frontend_root = fpr.parent
        if frontend_root.is_dir():
            _copy_tree(frontend_root, app_root / "frontend")

    lock = snapshot.witnesses.get("release_lock")
    if lock and lock.path:
        lock_src = resolve_repo_path(lock.path)
        if lock_src.is_file():
            _verify_optional_witness_hash(lock_src, lock.sha256, "release_lock")
            shutil.copy2(lock_src, app_root / "release.lock.json")

    _write_snapshot_readme(snapshot, app_root / "SNAPSHOT.txt")
    return app_root


def _stage_desktop_shell(ref: ArtifactRef, app_root: Path) -> None:
    exe = resolve_repo_path(ref.path)
    _verify_file_hash(exe, ref.sha256, "desktop_shell")
    parent = exe.parent
    if not parent.is_dir():
        raise WindowsPortableError(f"Desktop shell directory missing: {parent}")
    # Copy the Tauri output directory (exe + sidecar native files). Not science.
    for path in parent.iterdir():
        dest = app_root / path.name
        if path.is_file():
            shutil.copy2(path, dest)
        elif path.is_dir():
            _copy_tree(path, dest)
    staged_exe = app_root / exe.name
    if not staged_exe.is_file():
        raise WindowsPortableError(
            f"Desktop shell exe not present after staging: {staged_exe}"
        )
    _verify_file_hash(staged_exe, ref.sha256, "desktop_shell(staged)")


def _stage_file_artifact(ref: ArtifactRef, dest: Path, *, label: str) -> None:
    src = resolve_repo_path(ref.path)
    _verify_file_hash(src, ref.sha256, label)
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dest)
    _verify_file_hash(dest, ref.sha256, f"{label}(staged)")


def _stage_directory_artifact(ref: ArtifactRef, dest: Path, *, label: str) -> None:
    src = resolve_repo_path(ref.path)
    if not src.is_dir():
        raise WindowsPortableError(f"{label} path is not a directory: {src}")
    if ref.manifest_path and ref.manifest_sha256:
        man = resolve_repo_path(ref.manifest_path)
        _verify_file_hash(man, ref.manifest_sha256, f"{label}.manifest")
    _copy_tree(src, dest)
    if ref.manifest_path and ref.manifest_sha256:
        # Re-verify staged manifest when it lives inside the copied tree
        man_name = Path(ref.manifest_path).name
        staged_man = dest / man_name
        if staged_man.is_file():
            _verify_file_hash(staged_man, ref.manifest_sha256, f"{label}.manifest(staged)")


def _verify_file_hash(path: Path, expected: str | None, label: str) -> None:
    if not path.is_file():
        raise WindowsPortableError(f"{label} missing: {path}")
    if expected is None:
        return
    actual = sha256_file(path)
    if actual != expected.lower():
        raise WindowsPortableError(
            f"Artifact digest mismatch for {label}\n"
            f"path:     {path}\n"
            f"expected: {expected}\n"
            f"actual:   {actual}"
        )


def _verify_optional_witness_hash(path: Path, expected: str | None, label: str) -> None:
    if expected is None:
        return
    actual = sha256_file(path)
    if actual != expected.lower():
        raise WindowsPortableError(
            f"Witness digest mismatch for {label}\n"
            f"path:     {path}\n"
            f"expected: {expected}\n"
            f"actual:   {actual}"
        )


def _copy_tree(src: Path, dest: Path) -> None:
    if dest.exists():
        raise WindowsPortableError(f"Staging collision: {dest}")
    shutil.copytree(src, dest)


def _write_snapshot_readme(snapshot: SnapshotView, path: Path) -> None:
    path.write_text(
        (
            "Orae Aevara — Windows portable package\n"
            "=====================================\n\n"
            f"Product: {snapshot.product_name} {snapshot.product_version}\n"
            f"Snapshot ID: {snapshot.snapshot_id}\n"
            f"Architecture: Runtime {snapshot.architecture_runtime}, "
            f"Calendar {snapshot.architecture_calendar}, "
            f"Cosmology {snapshot.architecture_cosmology}\n\n"
            "This package wraps certified artifacts from a Release Snapshot.\n"
            "It does not rebuild science.\n"
            "This build is unsigned (REL-2B.1). Not an official signed release.\n"
        ),
        encoding="utf-8",
    )


def _zip_directory(app_root: Path, zip_path: Path) -> None:
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for file_path in sorted(app_root.rglob("*")):
            if not file_path.is_file():
                continue
            arcname = file_path.relative_to(app_root.parent).as_posix()
            zf.write(file_path, arcname)


def tree_fingerprint(root: Path) -> str:
    """Deterministic fingerprint of a directory tree (authority preservation tests)."""
    digest = hashlib.sha256()
    if not root.exists():
        return digest.hexdigest()
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        rel = path.relative_to(root).as_posix()
        digest.update(rel.encode("utf-8"))
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()
