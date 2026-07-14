"""Android Artifact Capability Gate (REL-3C)."""

from __future__ import annotations

from pathlib import Path

from releng.common.artifact_gate import (
    ArtifactCapabilityError,
    require_platform_artifact,
)
from releng.common.snapshot import ArtifactRef, SnapshotView


class AndroidCapabilityError(ArtifactCapabilityError):
    """Valid snapshot cannot produce an Android package."""


def _android_format_check(ref: ArtifactRef, path: Path) -> None:
    if not path.is_dir():
        raise AndroidCapabilityError(
            f"android.application_package path must be a directory: {path}"
        )
    nested = ref.nested_artifacts or {}
    has_apk = (path / "OraeAevara.apk").is_file() or "apk" in nested
    has_aab = (path / "OraeAevara.aab").is_file() or "aab" in nested
    if not (has_apk or has_aab):
        raise AndroidCapabilityError(
            "Artifact Capability Gate: android.application_package has no APK/AAB.\n"
            f"{path}"
        )


def require_android_application_package(snapshot: SnapshotView) -> ArtifactRef:
    try:
        return require_platform_artifact(
            snapshot,
            "android",
            "application_package",
            format_check=_android_format_check,
        )
    except ArtifactCapabilityError as exc:
        if isinstance(exc, AndroidCapabilityError):
            raise
        raise AndroidCapabilityError(str(exc)) from exc


__all__ = [
    "AndroidCapabilityError",
    "require_android_application_package",
]
