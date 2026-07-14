"""Canonical dist/ layout (Phase CLEAN-18).

Authoritative build outputs live under dist/artifacts/.
dist/packages/ is reserved for finished distributables (V2).
Compatibility junctions/symlinks are managed by dist_compat.py.
"""

from __future__ import annotations

from pathlib import Path

from buildlib.constants import ROOT

DIST = ROOT / "dist"
ARTIFACTS = DIST / "artifacts"
ARTIFACT_WASM = ARTIFACTS / "wasm"
ARTIFACT_WASM_ENGINE = ARTIFACT_WASM / "engine.wasm"
ARTIFACT_PYODIDE = ARTIFACTS / "pyodide"
ARTIFACT_COSMOLOGY_BUNDLE = ARTIFACT_PYODIDE / "cosmology_bundle.zip"
ARTIFACT_UNIFIED = ARTIFACTS / "unified"
ARTIFACT_FRONTEND = ARTIFACTS / "frontend"
ARTIFACT_DESKTOP = ARTIFACTS / "desktop"

# Platform Artifact Layer (BUILD_GRAPH Phase B) — certified launch adapters.
# Science planes (wasm/pyodide/unified/frontend/runtime_bundle) stay unchanged.
ARTIFACT_PLATFORMS = ARTIFACTS / "platforms"
ARTIFACT_PLATFORM_WINDOWS = ARTIFACT_PLATFORMS / "windows"
ARTIFACT_PLATFORM_LINUX = ARTIFACT_PLATFORMS / "linux"
ARTIFACT_PLATFORM_MACOS = ARTIFACT_PLATFORMS / "macos"
ARTIFACT_PLATFORM_ANDROID = ARTIFACT_PLATFORMS / "android"
ARTIFACT_PLATFORM_IOS = ARTIFACT_PLATFORMS / "ios"
ARTIFACT_WINDOWS_DESKTOP_SHELL = ARTIFACT_PLATFORM_WINDOWS / "desktop_shell"
ARTIFACT_LINUX_DESKTOP_SHELL = ARTIFACT_PLATFORM_LINUX / "desktop_shell"
ARTIFACT_MACOS_APP_BUNDLE = ARTIFACT_PLATFORM_MACOS / "application_bundle"
ARTIFACT_ANDROID_APPLICATION_PACKAGE = (
    ARTIFACT_PLATFORM_ANDROID / "application_package"
)
ARTIFACT_IOS_APPLICATION_PACKAGE = ARTIFACT_PLATFORM_IOS / "application_package"

# Executable Runtime Bundle (OBS-3C) — canonical assembled distribution unit.
RUNTIME_BUNDLE = DIST / "runtime_bundle"
EXPO_RUNTIME_BUNDLE = ROOT / "AstroApp" / "assets" / "runtime_bundle"
FRONTEND_RUNTIME_BUNDLE = ARTIFACT_FRONTEND / "assets" / "runtime_bundle"
DESKTOP_RUNTIME_BUNDLE = ARTIFACT_DESKTOP / "assets" / "runtime_bundle"

PACKAGES = DIST / "packages"
PACKAGES_INSTALLER = PACKAGES / "installer"
PACKAGES_PORTABLE = PACKAGES / "portable"

CI = DIST / "ci"
CI_CURRENT = CI / "current"
CI_ARCHIVE = CI / "archive"

DIST_ARCHIVE = DIST / "archive"

# Legacy compatibility views (junction/symlink only — not authoritative).
COMPAT_WASM = DIST / "wasm"
COMPAT_FRONTEND_DIST = ROOT / "frontend" / "dist"
COMPAT_DESKTOP = DIST / "desktop-tauri"


def ensure_dist_skeleton() -> None:
    for path in (
        ARTIFACT_WASM,
        ARTIFACT_PYODIDE,
        ARTIFACT_UNIFIED,
        ARTIFACT_FRONTEND,
        ARTIFACT_DESKTOP,
        ARTIFACT_PLATFORMS,
        ARTIFACT_WINDOWS_DESKTOP_SHELL,
        ARTIFACT_LINUX_DESKTOP_SHELL,
        ARTIFACT_MACOS_APP_BUNDLE,
        ARTIFACT_ANDROID_APPLICATION_PACKAGE,
        ARTIFACT_IOS_APPLICATION_PACKAGE,
        RUNTIME_BUNDLE,
        PACKAGES_INSTALLER,
        PACKAGES_PORTABLE,
        CI_CURRENT,
        CI_ARCHIVE,
        DIST_ARCHIVE,
    ):
        path.mkdir(parents=True, exist_ok=True)
    for path in (PACKAGES_INSTALLER, PACKAGES_PORTABLE, CI_ARCHIVE, DIST_ARCHIVE):
        keep = path / ".gitkeep"
        if not keep.is_file():
            keep.write_text("", encoding="utf-8")
