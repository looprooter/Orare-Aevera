"""Shared Linux Platform Capability Gate (REL-2C + REL-3A).

Valid snapshot ≠ buildable on this platform.
Never wraps Windows PE as a Linux package payload.
Never falls back to windows.desktop_shell.
"""

from __future__ import annotations

from pathlib import Path

from releng.common.artifact_gate import (
    ArtifactCapabilityError,
    require_platform_artifact,
)
from releng.common.snapshot import ArtifactRef, SnapshotView

_WINDOWS_SUFFIXES = frozenset({".exe", ".dll", ".msi", ".bat", ".cmd", ".ps1", ".com"})


class PlatformCapabilityError(ArtifactCapabilityError):
    """
    Valid snapshot cannot produce a Linux GUI package.

    Not snapshot corruption. Not BUILD_GRAPH failure.
    """


def is_linux_runnable_binary(path: Path) -> bool:
    """Return True if path looks like a Linux-runnable desktop shell."""
    if not path.is_file():
        return False
    suffix = path.suffix.lower()
    if suffix in _WINDOWS_SUFFIXES:
        return False
    with path.open("rb") as handle:
        magic = handle.read(4)
    if magic[:2] == b"MZ":
        return False
    if magic[:4] == b"\x7fELF":
        return True
    if magic[:2] == b"#!":
        return True
    return False


def _linux_format_check(_ref: ArtifactRef, path: Path) -> None:
    if not path.is_file():
        raise PlatformCapabilityError(
            "Platform Capability Gate: linux.desktop_shell path missing on disk:\n"
            f"{path}\n"
            "Snapshot may still be valid historically; this host cannot stage it."
        )
    if not is_linux_runnable_binary(path):
        raise PlatformCapabilityError(
            "Platform Capability Gate: this certified snapshot cannot currently "
            "produce a Linux GUI package.\n"
            f"linux.desktop_shell is not a Linux-runnable binary: {path}\n"
            "Refusing to wrap Windows PE / non-ELF shells as a Linux package.\n"
            "This is not snapshot corruption and not a BUILD_GRAPH failure."
        )


def require_linux_desktop_shell(snapshot: SnapshotView) -> ArtifactRef:
    """
    Artifact Capability Gate for Linux desktop_shell.

    Requires platform_artifacts.linux.desktop_shell (or flattened role).
    Never substitutes Windows PE.
    """
    try:
        return require_platform_artifact(
            snapshot,
            "linux",
            "desktop_shell",
            format_check=_linux_format_check,
        )
    except ArtifactCapabilityError as exc:
        if isinstance(exc, PlatformCapabilityError):
            raise
        # Preserve Linux gate wording for missing-role cases.
        msg = str(exc)
        if "Missing platform_artifacts.linux.desktop_shell" in msg:
            raise PlatformCapabilityError(
                "Platform Capability Gate: this certified snapshot cannot currently "
                "produce a Linux GUI package.\n"
                "Missing platform_artifacts.linux.desktop_shell (Linux-runnable).\n"
                "This is not snapshot corruption and not a BUILD_GRAPH failure.\n"
                "When BUILD_GRAPH emits a Linux desktop shell, re-run packaging "
                "against a new snapshot."
            ) from exc
        raise PlatformCapabilityError(msg) from exc


__all__ = [
    "PlatformCapabilityError",
    "is_linux_runnable_binary",
    "require_linux_desktop_shell",
]
