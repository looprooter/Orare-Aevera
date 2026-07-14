"""BUILD_GRAPH host capability matrix (Phase E).

Answers: which certified platform artifacts can this host emit?

Never rebuilds science. Never packages releases.
Silent cross-platform fallback is forbidden.
"""

from __future__ import annotations

import os
import shutil
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping

from buildlib.constants import ROOT
from buildlib.platform_artifacts import (
    ROLE_LINUX_DESKTOP_SHELL,
    ROLE_MACOS_APPLICATION_BUNDLE,
    ROLE_WINDOWS_DESKTOP_SHELL,
    legacy_windows_desktop_shell,
    resolve_linux_shell_source,
    resolve_macos_binary_source,
    runtime_bundle_digest,
    windows_desktop_shell_path,
)
from buildlib.platform_mobile import (
    ROLE_ANDROID_APPLICATION_PACKAGE,
    ROLE_IOS_APPLICATION_PACKAGE,
    host_may_emit_android,
    host_may_emit_ios,
)

PLATFORM_MATRIX_SCHEMA = "orae.platform_capability_matrix/v1"

ALL_ROLES: tuple[str, ...] = (
    ROLE_WINDOWS_DESKTOP_SHELL,
    ROLE_LINUX_DESKTOP_SHELL,
    ROLE_MACOS_APPLICATION_BUNDLE,
    ROLE_ANDROID_APPLICATION_PACKAGE,
    ROLE_IOS_APPLICATION_PACKAGE,
)


@dataclass(frozen=True)
class PlatformCapability:
    role: str
    platform: str
    kind: str
    available: bool
    reason: str
    source_hint: str | None = None
    toolchain: tuple[str, ...] = ()


@dataclass(frozen=True)
class PlatformCapabilityMatrix:
    """Host-local emit capability report."""

    schema: str = PLATFORM_MATRIX_SCHEMA
    host_os: str = ""
    host_architecture: str = ""
    runtime_bundle_sha256: str | None = None
    capabilities: Mapping[str, PlatformCapability] = field(default_factory=dict)

    def available_roles(self) -> list[str]:
        return [role for role, cap in self.capabilities.items() if cap.available]

    def unavailable_roles(self) -> list[str]:
        return [role for role, cap in self.capabilities.items() if not cap.available]

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema": self.schema,
            "host_os": self.host_os,
            "host_architecture": self.host_architecture,
            "runtime_bundle_sha256": self.runtime_bundle_sha256,
            "available": self.available_roles(),
            "unavailable": self.unavailable_roles(),
            "capabilities": {
                role: {
                    "role": cap.role,
                    "platform": cap.platform,
                    "kind": cap.kind,
                    "available": cap.available,
                    "reason": cap.reason,
                    "source_hint": cap.source_hint,
                    "toolchain": list(cap.toolchain),
                }
                for role, cap in self.capabilities.items()
            },
        }


def inspect_host_capabilities(*, root: Path | None = None) -> PlatformCapabilityMatrix:
    """
    Declare what this host can emit right now.

    Available means a concrete source or native toolchain path exists —
    not that REL packaging tools are installed.
    """
    from buildlib.platform_artifacts import host_architecture

    base = (root if root is not None else ROOT).resolve()
    caps: dict[str, PlatformCapability] = {}

    # Windows
    win_src = None
    legacy = legacy_windows_desktop_shell(root=base)
    platform_win = windows_desktop_shell_path(root=base)
    if platform_win.is_file():
        win_src = platform_win
    elif legacy.is_file():
        win_src = legacy
    env_win = os.environ.get("ORAE_WINDOWS_DESKTOP_SHELL", "").strip()
    if env_win and Path(env_win).is_file():
        win_src = Path(env_win)
    caps[ROLE_WINDOWS_DESKTOP_SHELL] = PlatformCapability(
        role=ROLE_WINDOWS_DESKTOP_SHELL,
        platform="windows",
        kind="desktop_shell",
        available=win_src is not None,
        reason=(
            f"Windows PE source present: {win_src}"
            if win_src is not None
            else "No OraeAevara.exe under platforms/windows or desktop/tauri"
        ),
        source_hint=str(win_src) if win_src else None,
        toolchain=("Tauri", "Rust", "WebView2"),
    )

    # Linux
    linux_src = resolve_linux_shell_source(root=base)
    env_linux = os.environ.get("ORAE_LINUX_DESKTOP_SHELL", "").strip()
    if env_linux and Path(env_linux).is_file():
        linux_src = Path(env_linux)
    caps[ROLE_LINUX_DESKTOP_SHELL] = PlatformCapability(
        role=ROLE_LINUX_DESKTOP_SHELL,
        platform="linux",
        kind="desktop_shell",
        available=linux_src is not None,
        reason=(
            f"Linux ELF/shebang source present: {linux_src}"
            if linux_src is not None
            else (
                "No Linux ELF source (native Tauri Linux build or "
                "ORAE_LINUX_DESKTOP_SHELL required)"
            )
        ),
        source_hint=str(linux_src) if linux_src else None,
        toolchain=("Tauri", "Rust", "GTK/WebKit"),
    )

    # macOS
    macos_src = resolve_macos_binary_source(root=base)
    env_mac = os.environ.get("ORAE_MACOS_DESKTOP_SHELL", "").strip()
    if env_mac and Path(env_mac).exists():
        macos_src = Path(env_mac)
    caps[ROLE_MACOS_APPLICATION_BUNDLE] = PlatformCapability(
        role=ROLE_MACOS_APPLICATION_BUNDLE,
        platform="macos",
        kind="application_bundle",
        available=macos_src is not None,
        reason=(
            f"macOS app/binary source present: {macos_src}"
            if macos_src is not None
            else (
                "No macOS .app/binary source (native Tauri macOS build or "
                "ORAE_MACOS_DESKTOP_SHELL required)"
            )
        ),
        source_hint=str(macos_src) if macos_src else None,
        toolchain=("Tauri", "Rust", "Xcode"),
    )

    # Android — SDK optional; env sources enable emission without local compile
    apk = os.environ.get("ORAE_ANDROID_APK", "").strip()
    aab = os.environ.get("ORAE_ANDROID_AAB", "").strip()
    apk_path = Path(apk) if apk else None
    aab_path = Path(aab) if aab else None
    android_src = bool(
        (apk_path and apk_path.is_file()) or (aab_path and aab_path.is_file())
    )
    sdk = bool(os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT"))
    caps[ROLE_ANDROID_APPLICATION_PACKAGE] = PlatformCapability(
        role=ROLE_ANDROID_APPLICATION_PACKAGE,
        platform="android",
        kind="application_package",
        available=android_src,
        reason=(
            "Android APK/AAB source via ORAE_ANDROID_APK/AAB"
            if android_src
            else (
                "No Android APK/AAB source for BUILD_GRAPH registration "
                f"(SDK={'yes' if sdk and host_may_emit_android() else 'no'}; "
                "compile remains Expo/EAS out-of-band, then register)"
            )
        ),
        source_hint=str(apk_path or aab_path) if android_src else None,
        toolchain=("Expo/EAS", "Android SDK"),
    )

    # iOS
    ios_app = os.environ.get("ORAE_IOS_APP", "").strip()
    ios_ipa = os.environ.get("ORAE_IOS_IPA", "").strip()
    ios_app_path = Path(ios_app) if ios_app else None
    ios_ipa_path = Path(ios_ipa) if ios_ipa else None
    ios_src = bool(
        (ios_app_path and ios_app_path.exists())
        or (ios_ipa_path and ios_ipa_path.is_file())
    )
    caps[ROLE_IOS_APPLICATION_PACKAGE] = PlatformCapability(
        role=ROLE_IOS_APPLICATION_PACKAGE,
        platform="ios",
        kind="application_package",
        available=ios_src,
        reason=(
            "iOS .app/IPA source via ORAE_IOS_APP/IPA"
            if ios_src
            else (
                "No iOS .app/IPA source for BUILD_GRAPH registration "
                f"(xcodebuild={'yes' if host_may_emit_ios() and shutil.which('xcodebuild') else 'no'}; "
                "compile remains Expo/EAS/Xcode out-of-band, then register)"
            )
        ),
        source_hint=str(ios_app_path or ios_ipa_path) if ios_src else None,
        toolchain=("Expo/EAS", "Xcode"),
    )

    return PlatformCapabilityMatrix(
        host_os=sys.platform,
        host_architecture=host_architecture(),
        runtime_bundle_sha256=runtime_bundle_digest(root=base),
        capabilities=caps,
    )


def write_capability_matrix(
    matrix: PlatformCapabilityMatrix, *, root: Path | None = None
) -> Path:
    """Persist matrix next to platform artifact index (evidence only)."""
    import json

    base = root if root is not None else ROOT
    path = (
        base
        / "dist"
        / "artifacts"
        / "platforms"
        / "platform_capability_matrix.json"
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(matrix.to_dict(), indent=2, sort_keys=False) + "\n",
        encoding="utf-8",
    )
    return path


__all__ = [
    "ALL_ROLES",
    "PLATFORM_MATRIX_SCHEMA",
    "PlatformCapability",
    "PlatformCapabilityMatrix",
    "inspect_host_capabilities",
    "write_capability_matrix",
]
