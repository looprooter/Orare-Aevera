"""REL packaging capability query (Phase E).

Answers: can this Release Snapshot be packaged for platform P?

Never invents artifacts. Never falls back across platforms.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from releng.common.paths import resolve_repo_path
from releng.common.snapshot import (
    SnapshotView,
    resolve_android_application_package,
    resolve_ios_application_package,
    resolve_linux_desktop_shell_ref,
    resolve_macos_application_bundle,
    resolve_windows_desktop_shell,
)
from releng.linux.capability import is_linux_runnable_binary


def packaging_capabilities(snapshot: SnapshotView) -> dict[str, dict[str, Any]]:
    """
    Per-platform packaging capability derived from snapshot pins.

    available=True means the required role exists and on-disk format matches.
    """
    return {
        "windows": _windows_cap(snapshot),
        "linux": _linux_cap(snapshot),
        "macos": _macos_cap(snapshot),
        "android": _android_cap(snapshot),
        "ios": _ios_cap(snapshot),
    }


def can_package(snapshot: SnapshotView, platform: str) -> bool:
    caps = packaging_capabilities(snapshot)
    entry = caps.get(str(platform).lower())
    return bool(entry and entry.get("available"))


def _windows_cap(snapshot: SnapshotView) -> dict[str, Any]:
    ref = resolve_windows_desktop_shell(snapshot)
    if ref is None:
        return {
            "available": False,
            "role": "windows.desktop_shell",
            "reason": "missing platform_artifacts.windows.desktop_shell",
        }
    path = resolve_repo_path(ref.path)
    if not path.is_file():
        return {
            "available": False,
            "role": "windows.desktop_shell",
            "reason": f"path missing: {path}",
        }
    return {
        "available": True,
        "role": "windows.desktop_shell",
        "path": ref.path,
        "reason": "windows.desktop_shell present",
    }


def _linux_cap(snapshot: SnapshotView) -> dict[str, Any]:
    ref = resolve_linux_desktop_shell_ref(snapshot)
    if ref is None:
        return {
            "available": False,
            "role": "linux.desktop_shell",
            "reason": "missing platform_artifacts.linux.desktop_shell",
        }
    path = resolve_repo_path(ref.path)
    if not path.is_file():
        return {
            "available": False,
            "role": "linux.desktop_shell",
            "reason": f"path missing: {path}",
        }
    if not is_linux_runnable_binary(path):
        return {
            "available": False,
            "role": "linux.desktop_shell",
            "reason": f"not Linux-runnable (refusing PE/non-ELF): {path}",
        }
    return {
        "available": True,
        "role": "linux.desktop_shell",
        "path": ref.path,
        "reason": "linux.desktop_shell present and Linux-runnable",
    }


def _macos_cap(snapshot: SnapshotView) -> dict[str, Any]:
    ref = resolve_macos_application_bundle(snapshot)
    if ref is None:
        return {
            "available": False,
            "role": "macos.application_bundle",
            "reason": "missing platform_artifacts.macos.application_bundle",
        }
    path = resolve_repo_path(ref.path)
    if not path.exists():
        return {
            "available": False,
            "role": "macos.application_bundle",
            "reason": f"path missing: {path}",
        }
    return {
        "available": True,
        "role": "macos.application_bundle",
        "path": ref.path,
        "reason": "macos.application_bundle present",
    }


def _android_cap(snapshot: SnapshotView) -> dict[str, Any]:
    ref = resolve_android_application_package(snapshot)
    if ref is None:
        return {
            "available": False,
            "role": "android.application_package",
            "reason": "missing platform_artifacts.android.application_package",
        }
    return {
        "available": True,
        "role": "android.application_package",
        "path": ref.path,
        "reason": "android.application_package present",
    }


def _ios_cap(snapshot: SnapshotView) -> dict[str, Any]:
    ref = resolve_ios_application_package(snapshot)
    if ref is None:
        return {
            "available": False,
            "role": "ios.application_package",
            "reason": "missing platform_artifacts.ios.application_package",
        }
    return {
        "available": True,
        "role": "ios.application_package",
        "path": ref.path,
        "reason": "ios.application_package present",
    }


__all__ = ["can_package", "packaging_capabilities"]
