"""iOS Artifact Capability Gate (REL-3D)."""

from __future__ import annotations

from pathlib import Path

from releng.common.artifact_gate import (
    ArtifactCapabilityError,
    require_platform_artifact,
)
from releng.common.snapshot import ArtifactRef, SnapshotView


class IosCapabilityError(ArtifactCapabilityError):
    """Valid snapshot cannot produce an iOS package."""


def _ios_format_check(ref: ArtifactRef, path: Path) -> None:
    if not path.is_dir():
        raise IosCapabilityError(
            f"ios.application_package path must be a directory: {path}"
        )
    nested = ref.nested_artifacts or {}
    has_app = (path / "OraeAevara.app").is_dir() or "app" in nested
    has_ipa = (path / "OraeAevara.ipa").is_file() or "ipa" in nested
    if not (has_app or has_ipa):
        raise IosCapabilityError(
            "Artifact Capability Gate: ios.application_package has no .app/IPA.\n"
            f"{path}"
        )


def require_ios_application_package(snapshot: SnapshotView) -> ArtifactRef:
    try:
        return require_platform_artifact(
            snapshot,
            "ios",
            "application_package",
            format_check=_ios_format_check,
        )
    except ArtifactCapabilityError as exc:
        if isinstance(exc, IosCapabilityError):
            raise
        raise IosCapabilityError(str(exc)) from exc


__all__ = [
    "IosCapabilityError",
    "require_ios_application_package",
]
