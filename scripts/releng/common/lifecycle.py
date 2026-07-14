"""Shared packaging lifecycle orchestration (REL-2A).

Platform builders supply only the packaging callback.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Mapping

from releng.common.hashing import sha256_file
from releng.common.manifests import write_platform_package_manifest
from releng.common.paths import platform_manifest_path, to_repo_relative
from releng.common.release_scope import ReleaseScope, parse_release_scope
from releng.common.snapshot import SnapshotView
from releng.common.validation import PackagingGateError, postflight, preflight

PackageCallback = Callable[[SnapshotView], Path]


@dataclass(frozen=True)
class PackagingResult:
    snapshot: SnapshotView
    package_path: Path
    package_sha256: str
    manifest_path: Path


def run_packaging(
    snapshot_id: str,
    platform: str,
    package_callback: PackageCallback,
    builder_identity: Mapping[str, Any] | str,
    *,
    require_certified: bool = True,
    snapshot_manifest_path: Path | None = None,
    release_scope: str | ReleaseScope | None = None,
) -> PackagingResult:
    """
    load → validate → package → hash → emit manifest → postflight.

    The callback must wrap existing snapshot artifacts only.
    It must not rebuild science or invoke BUILD_GRAPH.

    ``release_scope`` narrows platform Artifact Gate checks (science always gated).
    """
    scope = parse_release_scope(release_scope)
    # Packaging a platform implies that platform is in-scope.
    if not scope.includes_platform(platform):
        raise PackagingGateError(
            f"Platform {platform!r} is excluded by release scope {scope.name!r}"
        )
    snapshot = preflight(
        snapshot_id,
        require_certified=require_certified,
        manifest_path=snapshot_manifest_path,
        release_scope=scope,
    )

    package_path = package_callback(snapshot)
    if not isinstance(package_path, Path):
        package_path = Path(package_path)
    if not package_path.is_file():
        raise PackagingGateError(
            f"Packaging callback did not produce a package file: {package_path}"
        )

    digest = sha256_file(package_path)
    manifest_path = write_platform_package_manifest(
        platform=platform,
        package_path=package_path,
        package_sha256=digest,
        snapshot=snapshot,
        builder_identity=builder_identity,
    )

    # Ensure writer target matches platform convention
    expected_manifest = platform_manifest_path(platform)
    if manifest_path.resolve() != expected_manifest.resolve():
        raise PackagingGateError(
            f"Manifest path drift: wrote {manifest_path}, expected {expected_manifest}"
        )

    postflight(
        snapshot,
        package_path,
        manifest_path,
        expected_package_sha256=digest,
    )

    return PackagingResult(
        snapshot=snapshot,
        package_path=package_path.resolve(),
        package_sha256=digest,
        manifest_path=manifest_path.resolve(),
    )


def describe_package_path(package_path: Path) -> str:
    """Helper for builders: repo-relative package path string."""
    return to_repo_relative(package_path)
