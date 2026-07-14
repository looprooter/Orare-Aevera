"""Android APK/AAB packaging from a Release Snapshot (REL-3C).

Copies certified BUILD_GRAPH application_package outputs into dist/packages.
Never rebuilds science, never signs for Play Store.
"""

from __future__ import annotations

import shutil
from pathlib import Path

from releng.android.capability import (
    AndroidCapabilityError,
    require_android_application_package,
)
from releng.common.hashing import sha256_file
from releng.common.lifecycle import PackagingResult, run_packaging
from releng.common.paths import packages_dir, resolve_repo_path
from releng.common.snapshot import SnapshotView
from releng.common.validation import PackagingGateError

PLATFORM = "android"


class AndroidPackageError(PackagingGateError):
    """Android packaging failure."""


def apk_filename(product_version: str) -> str:
    return f"OraeAevara-{str(product_version).strip()}.apk"


def aab_filename(product_version: str) -> str:
    return f"OraeAevara-{str(product_version).strip()}.aab"


def build_android_apk(
    snapshot_id: str,
    *,
    snapshot_manifest_path: Path | None = None,
    require_certified: bool = True,
    output_dir: Path | None = None,
    force: bool = False,
) -> PackagingResult:
    return run_packaging(
        snapshot_id,
        PLATFORM,
        lambda snap: _emit_android_file(
            snap, fmt="apk", output_dir=output_dir, force=force
        ),
        {
            "name": "package_android_release.py",
            "module": "releng.android.apk",
            "package_format": "apk",
        },
        require_certified=require_certified,
        snapshot_manifest_path=snapshot_manifest_path,
    )


def build_android_aab(
    snapshot_id: str,
    *,
    snapshot_manifest_path: Path | None = None,
    require_certified: bool = True,
    output_dir: Path | None = None,
    force: bool = False,
) -> PackagingResult:
    return run_packaging(
        snapshot_id,
        PLATFORM,
        lambda snap: _emit_android_file(
            snap, fmt="aab", output_dir=output_dir, force=force
        ),
        {
            "name": "package_android_release.py",
            "module": "releng.android.aab",
            "package_format": "aab",
        },
        require_certified=require_certified,
        snapshot_manifest_path=snapshot_manifest_path,
    )


def _emit_android_file(
    snapshot: SnapshotView,
    *,
    fmt: str,
    output_dir: Path | None,
    force: bool,
) -> Path:
    ref = require_android_application_package(snapshot)
    pkg_dir = resolve_repo_path(ref.path)
    if ref.manifest_path and ref.manifest_sha256:
        man = resolve_repo_path(ref.manifest_path)
        actual = sha256_file(man)
        if actual != ref.manifest_sha256.lower():
            raise AndroidPackageError(
                f"android bundle_manifest digest mismatch\n"
                f"expected: {ref.manifest_sha256}\nactual: {actual}"
            )

    src_name = "OraeAevara.apk" if fmt == "apk" else "OraeAevara.aab"
    src = pkg_dir / src_name
    nested = (ref.nested_artifacts or {}).get(fmt)
    if not src.is_file() and nested and nested.get("path"):
        src = resolve_repo_path(str(nested["path"]))
    if not src.is_file():
        raise AndroidPackageError(f"Android {fmt} missing under package dir: {src}")

    expected = None
    if nested and nested.get("sha256"):
        expected = str(nested["sha256"]).lower()
        actual = sha256_file(src)
        if actual != expected:
            raise AndroidPackageError(
                f"Android {fmt} digest mismatch\nexpected: {expected}\nactual: {actual}"
            )

    out_dir = output_dir if output_dir is not None else packages_dir(PLATFORM)
    out_dir.mkdir(parents=True, exist_ok=True)
    dest_name = (
        apk_filename(snapshot.product_version)
        if fmt == "apk"
        else aab_filename(snapshot.product_version)
    )
    dest = out_dir / dest_name
    if dest.exists():
        if not force:
            raise AndroidPackageError(
                f"Package output already exists (refuse overwrite): {dest}"
            )
        dest.unlink()
    shutil.copy2(src, dest)
    if expected is not None:
        if sha256_file(dest) != expected:
            raise AndroidPackageError(f"Staged {fmt} digest drift: {dest}")
    return dest


__all__ = [
    "AndroidCapabilityError",
    "AndroidPackageError",
    "aab_filename",
    "apk_filename",
    "build_android_aab",
    "build_android_apk",
    "require_android_application_package",
]
