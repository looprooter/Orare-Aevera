"""Shared desktop staging for REL portable trees (REL-3A).

Extracted from windows.portable so Linux/macOS do not import Windows packaging.
Staging is not an artifact authority — wraps snapshot refs only.
"""

from __future__ import annotations

import hashlib
import shutil
from pathlib import Path

from releng.common.hashing import sha256_file
from releng.common.paths import resolve_repo_path
from releng.common.snapshot import ArtifactRef, SnapshotView, resolve_windows_desktop_shell
from releng.common.validation import PackagingGateError


class DesktopStagingError(PackagingGateError):
    """Fail-closed desktop staging error."""


def stage_portable_tree(
    snapshot: SnapshotView,
    staging_root: Path,
    *,
    desktop_shell: ArtifactRef | None = None,
    readme_title: str = "Orae Aevara — portable package",
    unsigned_note: str = "This build is unsigned. Not an official signed release.",
) -> Path:
    """
    Build disposable OraeAevara/ tree from snapshot artifact references.

    desktop_shell: explicit launcher/bundle file ref. Default = Windows shell.
    """
    app_root = staging_root / "OraeAevara"
    app_root.mkdir(parents=True, exist_ok=True)

    artifacts = snapshot.artifacts
    shell_ref = (
        desktop_shell
        if desktop_shell is not None
        else resolve_windows_desktop_shell(snapshot)
    )
    if shell_ref is None:
        raise DesktopStagingError(
            "Portable staging requires a desktop shell artifact reference.\n"
            "Pass platform_artifacts.<platform>.<kind> explicitly, or ensure "
            "windows.desktop_shell / legacy desktop_shell is present."
        )

    _stage_desktop_shell(shell_ref, app_root)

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
        fpr = resolve_repo_path(artifacts["frontend_provenance_file"].path)
        _verify_file_hash(
            fpr, artifacts["frontend_provenance_file"].sha256, "frontend_provenance_file"
        )
        frontend_root = fpr.parent
        if frontend_root.is_dir():
            _copy_tree(frontend_root, app_root / "frontend")

    lock = snapshot.witnesses.get("release_lock")
    if lock and lock.path:
        lock_src = resolve_repo_path(lock.path)
        if lock_src.is_file():
            _verify_optional_witness_hash(lock_src, lock.sha256, "release_lock")
            shutil.copy2(lock_src, app_root / "release.lock.json")

    _write_snapshot_readme(
        snapshot,
        app_root / "SNAPSHOT.txt",
        title=readme_title,
        unsigned_note=unsigned_note,
    )
    return app_root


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


def _stage_desktop_shell(ref: ArtifactRef, app_root: Path) -> None:
    exe = resolve_repo_path(ref.path)
    if exe.is_dir():
        # macOS .app path may be a directory — copy as OraeAevara.app
        dest = app_root / exe.name
        _copy_tree(exe, dest)
        return
    _verify_file_hash(exe, ref.sha256, "desktop_shell")
    parent = exe.parent
    if not parent.is_dir():
        raise DesktopStagingError(f"Desktop shell directory missing: {parent}")
    for path in parent.iterdir():
        dest = app_root / path.name
        if path.is_file():
            shutil.copy2(path, dest)
        elif path.is_dir():
            _copy_tree(path, dest)
    staged_exe = app_root / exe.name
    if not staged_exe.is_file():
        raise DesktopStagingError(
            f"Desktop shell binary not present after staging: {staged_exe}"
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
        raise DesktopStagingError(f"{label} path is not a directory: {src}")
    if ref.manifest_path and ref.manifest_sha256:
        man = resolve_repo_path(ref.manifest_path)
        _verify_file_hash(man, ref.manifest_sha256, f"{label}.manifest")
    _copy_tree(src, dest)
    if ref.manifest_path and ref.manifest_sha256:
        man_name = Path(ref.manifest_path).name
        staged_man = dest / man_name
        if staged_man.is_file():
            _verify_file_hash(staged_man, ref.manifest_sha256, f"{label}.manifest(staged)")


def _verify_file_hash(path: Path, expected: str | None, label: str) -> None:
    if not path.is_file():
        raise DesktopStagingError(f"{label} missing: {path}")
    if expected is None:
        return
    actual = sha256_file(path)
    if actual != expected.lower():
        raise DesktopStagingError(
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
        raise DesktopStagingError(
            f"Witness digest mismatch for {label}\n"
            f"path:     {path}\n"
            f"expected: {expected}\n"
            f"actual:   {actual}"
        )


def _copy_tree(src: Path, dest: Path) -> None:
    if dest.exists():
        raise DesktopStagingError(f"Staging collision: {dest}")
    shutil.copytree(src, dest)


def _write_snapshot_readme(
    snapshot: SnapshotView,
    path: Path,
    *,
    title: str,
    unsigned_note: str,
) -> None:
    path.write_text(
        (
            f"{title}\n"
            f"{'=' * len(title)}\n\n"
            f"Product: {snapshot.product_name} {snapshot.product_version}\n"
            f"Snapshot ID: {snapshot.snapshot_id}\n"
            f"Architecture: Runtime {snapshot.architecture_runtime}, "
            f"Calendar {snapshot.architecture_calendar}, "
            f"Cosmology {snapshot.architecture_cosmology}\n\n"
            "This package wraps certified artifacts from a Release Snapshot.\n"
            "It does not rebuild science.\n"
            f"{unsigned_note}\n"
        ),
        encoding="utf-8",
    )


__all__ = [
    "DesktopStagingError",
    "stage_portable_tree",
    "tree_fingerprint",
]
