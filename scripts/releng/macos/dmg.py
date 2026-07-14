"""macOS DMG packaging from a Release Snapshot (REL-3B).

Consumes platform_artifacts.macos.application_bundle.
Never rebuilds science or invokes BUILD_GRAPH.
Signing / notarization are out of scope (REL-3F hooks later).
"""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from collections.abc import Callable
from pathlib import Path

from releng.common.hashing import sha256_file
from releng.common.lifecycle import PackagingResult, run_packaging
from releng.common.paths import packages_dir, resolve_repo_path
from releng.common.snapshot import SnapshotView
from releng.common.validation import PackagingGateError
from releng.macos.capability import (
    MacOSCapabilityError,
    require_macos_application_bundle,
)

BUILDER_IDENTITY: dict[str, str] = {
    "name": "build_macos_release.py",
    "module": "releng.macos.dmg",
    "package_format": "dmg",
}

PLATFORM = "macos"
DmgBuildFn = Callable[[Path, Path], None]  # app_dir containing .app → output.dmg


class MacOSDmgError(PackagingGateError):
    """macOS DMG packaging failure."""


def package_filename(product_version: str, *, arch: str = "x86_64") -> str:
    version = str(product_version).strip()
    if not version:
        raise MacOSDmgError("product version missing from snapshot")
    return f"OraeAevara-{version}-{arch}.dmg"


def build_macos_dmg(
    snapshot_id: str,
    *,
    snapshot_manifest_path: Path | None = None,
    require_certified: bool = True,
    output_dir: Path | None = None,
    force: bool = False,
    arch: str = "x86_64",
    build_fn: DmgBuildFn | None = None,
) -> PackagingResult:
    def _package(snapshot: SnapshotView) -> Path:
        return create_dmg(
            snapshot,
            output_dir=output_dir,
            force=force,
            arch=arch,
            build_fn=build_fn,
        )

    return run_packaging(
        snapshot_id,
        PLATFORM,
        _package,
        BUILDER_IDENTITY,
        require_certified=require_certified,
        snapshot_manifest_path=snapshot_manifest_path,
    )


def create_dmg(
    snapshot: SnapshotView,
    *,
    output_dir: Path | None = None,
    force: bool = False,
    arch: str = "x86_64",
    build_fn: DmgBuildFn | None = None,
) -> Path:
    ref = require_macos_application_bundle(snapshot)

    out_dir = output_dir if output_dir is not None else packages_dir(PLATFORM)
    out_dir.mkdir(parents=True, exist_ok=True)
    dmg_path = out_dir / package_filename(snapshot.product_version, arch=arch)
    if dmg_path.exists():
        if not force:
            raise MacOSDmgError(
                f"Package output already exists (refuse overwrite): {dmg_path}\n"
                "Pass force=True / --force to replace explicitly."
            )
        dmg_path.unlink()

    builder = build_fn
    if builder is None:
        builder = _run_hdiutil

    app_src = resolve_repo_path(ref.path)
    if ref.manifest_path and ref.manifest_sha256:
        man = resolve_repo_path(ref.manifest_path)
        actual = sha256_file(man)
        if actual != ref.manifest_sha256.lower():
            raise MacOSDmgError(
                f"macos.application_bundle manifest digest mismatch\n"
                f"expected: {ref.manifest_sha256}\nactual: {actual}"
            )

    with tempfile.TemporaryDirectory(prefix="orae-macos-dmg-") as tmp:
        work = Path(tmp)
        staged = work / "payload"
        staged.mkdir()
        dest_app = staged / app_src.name
        if app_src.is_dir():
            shutil.copytree(app_src, dest_app)
        else:
            raise MacOSDmgError(f"Expected .app directory: {app_src}")
        meta = staged / "SNAPSHOT.txt"
        meta.write_text(
            (
                "Orae Aevara — macOS DMG package\n"
                f"Snapshot ID: {snapshot.snapshot_id}\n"
                "Unsigned development package (REL-3B).\n"
            ),
            encoding="utf-8",
        )
        builder(staged, dmg_path)

    if not dmg_path.is_file():
        raise MacOSDmgError(f"DMG tooling did not produce expected output: {dmg_path}")
    return dmg_path


def _run_hdiutil(payload_dir: Path, output: Path) -> None:
    hdiutil = shutil.which("hdiutil")
    if not hdiutil:
        raise MacOSDmgError(
            "hdiutil not found. macOS DMG packaging requires macOS host tooling,\n"
            "or inject build_fn for fixture/rehearsal builds."
        )
    vol = f"OraeAevara"
    try:
        completed = subprocess.run(
            [
                hdiutil,
                "create",
                "-volname",
                vol,
                "-srcfolder",
                str(payload_dir),
                "-ov",
                "-format",
                "UDZO",
                str(output),
            ],
            check=False,
            capture_output=True,
            text=True,
            env=os.environ.copy(),
        )
    except OSError as exc:
        raise MacOSDmgError(f"Failed to execute hdiutil: {exc}") from exc
    if completed.returncode != 0:
        raise MacOSDmgError(
            "hdiutil failed.\n"
            f"exit: {completed.returncode}\n"
            f"stdout:\n{completed.stdout}\n"
            f"stderr:\n{completed.stderr}"
        )


__all__ = [
    "BUILDER_IDENTITY",
    "MacOSCapabilityError",
    "MacOSDmgError",
    "build_macos_dmg",
    "create_dmg",
    "package_filename",
    "require_macos_application_bundle",
]
