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
ARTIFACT_UNIFIED = ARTIFACTS / "unified"
ARTIFACT_FRONTEND = ARTIFACTS / "frontend"
ARTIFACT_DESKTOP = ARTIFACTS / "desktop"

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
        ARTIFACT_UNIFIED,
        ARTIFACT_FRONTEND,
        ARTIFACT_DESKTOP,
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
