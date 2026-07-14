"""Windows portable ZIP packaging from a Release Snapshot (REL-2B.1).

Wraps frozen desktop / runtime / science artifact references.
Never rebuilds science or invokes BUILD_GRAPH.
"""

from __future__ import annotations

import tempfile
import zipfile
from pathlib import Path

from releng.common.lifecycle import PackagingResult, run_packaging
from releng.common.paths import packages_dir
from releng.common.snapshot import SnapshotView
from releng.common.validation import PackagingGateError
from releng.desktop.staging import (
    DesktopStagingError,
    stage_portable_tree,
    tree_fingerprint,
)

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
    release_scope: str | None = None,
) -> PackagingResult:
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
        release_scope=release_scope,
    )


def create_portable_zip(
    snapshot: SnapshotView,
    *,
    output_dir: Path | None = None,
    force: bool = False,
) -> Path:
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
        try:
            app_root = stage_portable_tree(
                snapshot,
                staging,
                readme_title="Orae Aevara — Windows portable package",
                unsigned_note=(
                    "This build is unsigned (REL-2B.1). Not an official signed release."
                ),
            )
        except DesktopStagingError as exc:
            raise WindowsPortableError(str(exc)) from exc
        _zip_directory(app_root, zip_path)

    if not zip_path.is_file():
        raise WindowsPortableError(f"Failed to create package: {zip_path}")
    return zip_path


def _zip_directory(app_root: Path, zip_path: Path) -> None:
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for file_path in sorted(app_root.rglob("*")):
            if not file_path.is_file():
                continue
            arcname = file_path.relative_to(app_root.parent).as_posix()
            zf.write(file_path, arcname)


__all__ = [
    "BUILDER_IDENTITY",
    "WindowsPortableError",
    "build_windows_portable",
    "create_portable_zip",
    "package_filename",
    "stage_portable_tree",
    "tree_fingerprint",
]
