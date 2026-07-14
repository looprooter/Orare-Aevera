"""macOS Artifact Capability Gate (REL-3B)."""

from __future__ import annotations

from pathlib import Path

from releng.common.artifact_gate import (
    ArtifactCapabilityError,
    require_platform_artifact,
)
from releng.common.snapshot import ArtifactRef, SnapshotView


class MacOSCapabilityError(ArtifactCapabilityError):
    """Valid snapshot cannot produce a macOS package."""


def _macos_format_check(_ref: ArtifactRef, path: Path) -> None:
    if path.is_dir() and path.name.endswith(".app"):
        return
    # Allow directory path ending with / recorded as .app/
    if path.is_dir() and (path / "Contents").is_dir():
        return
    raise MacOSCapabilityError(
        "Artifact Capability Gate: macos.application_bundle is not a .app bundle:\n"
        f"{path}\n"
        "Refusing to package non-bundle artifacts as DMG payload."
    )


def require_macos_application_bundle(snapshot: SnapshotView) -> ArtifactRef:
    try:
        return require_platform_artifact(
            snapshot,
            "macos",
            "application_bundle",
            format_check=_macos_format_check,
        )
    except ArtifactCapabilityError as exc:
        if isinstance(exc, MacOSCapabilityError):
            raise
        raise MacOSCapabilityError(str(exc)) from exc


__all__ = [
    "MacOSCapabilityError",
    "require_macos_application_bundle",
]
