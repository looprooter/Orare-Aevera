"""Artifact Capability Gate (REL-3A).

Generalizes Platform Capability Gate without becoming a dumping ground.
Format-specific checks remain in platform modules via format_check callbacks.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from releng.common.hashing import sha256_file
from releng.common.paths import resolve_repo_path
from releng.common.snapshot import (
    ArtifactRef,
    SnapshotView,
    get_platform_artifact,
    resolve_android_application_package,
    resolve_ios_application_package,
    resolve_linux_desktop_shell_ref,
    resolve_macos_application_bundle,
    resolve_windows_desktop_shell,
)
from releng.common.validation import PackagingGateError

FormatCheck = Callable[[ArtifactRef, Path], None]


class ArtifactCapabilityError(PackagingGateError):
    """
    Valid snapshot cannot produce a package for the requested platform.

    Not snapshot corruption. Not BUILD_GRAPH failure.
    """


def require_platform_artifact(
    snapshot: SnapshotView,
    platform: str,
    kind: str,
    *,
    format_check: FormatCheck | None = None,
) -> ArtifactRef:
    """
    Artifact Capability Gate.

    Checks: role exists, platform/kind match, path exists, digest/manifest match,
    optional format_check. Never falls back to another platform.
    """
    platform = str(platform).strip().lower()
    kind = str(kind).strip().lower()
    ref = _resolve_role(snapshot, platform, kind)
    if ref is None:
        raise ArtifactCapabilityError(
            "Artifact Capability Gate: this certified snapshot cannot currently "
            f"produce a {platform} package.\n"
            f"Missing platform_artifacts.{platform}.{kind}.\n"
            "This is not snapshot corruption and not a BUILD_GRAPH failure."
        )

    if ref.platform and ref.platform != platform:
        raise ArtifactCapabilityError(
            f"Artifact Capability Gate: expected platform {platform!r}, "
            f"got {ref.platform!r} for {platform}.{kind}"
        )
    if ref.kind and ref.kind != kind:
        raise ArtifactCapabilityError(
            f"Artifact Capability Gate: expected kind {kind!r}, "
            f"got {ref.kind!r} for {platform}.{kind}"
        )

    path = resolve_repo_path(ref.path)
    if not path.exists():
        raise ArtifactCapabilityError(
            f"Artifact Capability Gate: {platform}.{kind} path missing on disk:\n{path}"
        )

    _verify_ref_digests(ref, path)

    if format_check is not None:
        format_check(ref, path)

    return ref


def _verify_ref_digests(ref: ArtifactRef, path: Path) -> None:
    if ref.sha256 is not None:
        if not path.is_file():
            raise ArtifactCapabilityError(
                f"Artifact Capability Gate: digest declared for non-file path:\n{path}"
            )
        actual = sha256_file(path)
        if actual != ref.sha256.lower():
            raise ArtifactCapabilityError(
                f"Artifact Capability Gate: digest mismatch for {ref.path}\n"
                f"expected: {ref.sha256}\n"
                f"actual:   {actual}"
            )
    if ref.manifest_path and ref.manifest_sha256:
        man = resolve_repo_path(ref.manifest_path)
        if not man.is_file():
            raise ArtifactCapabilityError(
                f"Artifact Capability Gate: bundle manifest missing:\n{man}"
            )
        actual_m = sha256_file(man)
        if actual_m != ref.manifest_sha256.lower():
            raise ArtifactCapabilityError(
                f"Artifact Capability Gate: manifest digest mismatch for "
                f"{ref.manifest_path}\n"
                f"expected: {ref.manifest_sha256}\n"
                f"actual:   {actual_m}"
            )


def _resolve_role(
    snapshot: SnapshotView, platform: str, kind: str
) -> ArtifactRef | None:
    nested = get_platform_artifact(snapshot, platform, kind)
    if nested is not None:
        return nested
    if platform == "windows" and kind == "desktop_shell":
        return resolve_windows_desktop_shell(snapshot)
    if platform == "linux" and kind == "desktop_shell":
        return resolve_linux_desktop_shell_ref(snapshot)
    if platform == "macos" and kind == "application_bundle":
        return resolve_macos_application_bundle(snapshot)
    if platform == "android" and kind == "application_package":
        return resolve_android_application_package(snapshot)
    if platform == "ios" and kind == "application_package":
        return resolve_ios_application_package(snapshot)
    return None


__all__ = [
    "ArtifactCapabilityError",
    "FormatCheck",
    "require_platform_artifact",
]
