"""iOS IPA packaging from a Release Snapshot (REL-3D).

Copies certified BUILD_GRAPH application_package IPA into dist/packages.
Never rebuilds science, never App Store publishes.
"""

from __future__ import annotations

import shutil
from pathlib import Path

from releng.common.hashing import sha256_file
from releng.common.lifecycle import PackagingResult, run_packaging
from releng.common.paths import packages_dir, resolve_repo_path
from releng.common.snapshot import SnapshotView
from releng.common.validation import PackagingGateError
from releng.ios.capability import IosCapabilityError, require_ios_application_package

PLATFORM = "ios"


class IosPackageError(PackagingGateError):
    """iOS packaging failure."""


def ipa_filename(product_version: str) -> str:
    return f"OraeAevara-{str(product_version).strip()}.ipa"


def build_ios_ipa(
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
        lambda snap: create_ipa(
            snap, output_dir=output_dir, force=force
        ),
        {
            "name": "package_ios_release.py",
            "module": "releng.ios.ipa",
            "package_format": "ipa",
        },
        require_certified=require_certified,
        snapshot_manifest_path=snapshot_manifest_path,
    )


def create_ipa(
    snapshot: SnapshotView,
    *,
    output_dir: Path | None = None,
    force: bool = False,
) -> Path:
    ref = require_ios_application_package(snapshot)
    pkg_dir = resolve_repo_path(ref.path)
    if ref.manifest_path and ref.manifest_sha256:
        man = resolve_repo_path(ref.manifest_path)
        actual = sha256_file(man)
        if actual != ref.manifest_sha256.lower():
            raise IosPackageError(
                f"ios bundle_manifest digest mismatch\n"
                f"expected: {ref.manifest_sha256}\nactual: {actual}"
            )

    src = pkg_dir / "OraeAevara.ipa"
    nested = (ref.nested_artifacts or {}).get("ipa")
    if not src.is_file() and nested and nested.get("path"):
        src = resolve_repo_path(str(nested["path"]))
    if not src.is_file():
        # Development fallback: if only .app exists, refuse IPA emit (no silent zip)
        app = pkg_dir / "OraeAevara.app"
        if app.is_dir():
            raise IosPackageError(
                "ios.application_package has .app but no .ipa.\n"
                "BUILD_GRAPH must emit OraeAevara.ipa for REL IPA packaging."
            )
        raise IosPackageError(f"iOS IPA missing: {src}")

    expected = None
    if nested and nested.get("sha256"):
        expected = str(nested["sha256"]).lower()
        actual = sha256_file(src)
        if actual != expected:
            raise IosPackageError(
                f"iOS IPA digest mismatch\nexpected: {expected}\nactual: {actual}"
            )

    out_dir = output_dir if output_dir is not None else packages_dir(PLATFORM)
    out_dir.mkdir(parents=True, exist_ok=True)
    dest = out_dir / ipa_filename(snapshot.product_version)
    if dest.exists():
        if not force:
            raise IosPackageError(
                f"Package output already exists (refuse overwrite): {dest}"
            )
        dest.unlink()
    shutil.copy2(src, dest)
    if expected is not None and sha256_file(dest) != expected:
        raise IosPackageError(f"Staged IPA digest drift: {dest}")
    return dest


__all__ = [
    "IosCapabilityError",
    "IosPackageError",
    "build_ios_ipa",
    "create_ipa",
    "ipa_filename",
    "require_ios_application_package",
]
