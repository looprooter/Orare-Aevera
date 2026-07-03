"""Phase 26E.3 / 27D — authoritative installer seal verification."""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from release.aevara_state import INSTALLER_STATE_FILENAME
from release.constants import ROOT, read_engine_version_constants, release_tree_root
from release.hash_utils import sha256_file
from release.installer_config import desktop_tauri_output_dir, windows_staging_dir
from release.manifest_verify import verify_embedded_release_assets
from release.release_tree import discover_release_version_roots

WINDOWS_EXE_NAME = "OraeAevara.exe"
UNIX_BIN_NAME = "OraeAevara"
DESKTOP_BIN_NAMES = ("OraeAevara.exe", "OraeAevara", "orae-aevara.exe", "orae-aevara")

SEALED_REQUIRED_PLATFORMS = ("windows", "linux", "tauri")


@dataclass
class InstallerSealResult:
    ok: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    checked: bool = False
    sealed: bool = False
    platforms: list[str] = field(default_factory=list)
    seal_record_path: Path | None = None

    def merge_errors(self, label: str, errors: list[str]) -> None:
        for err in errors:
            self.errors.append(f"{label}: {err}" if label else err)
        if errors:
            self.ok = False


def _bin_name() -> str:
    return WINDOWS_EXE_NAME if sys.platform == "win32" else UNIX_BIN_NAME


def verify_desktop_tree(tree: Path) -> list[str]:
    """Return validation errors for desktop layout (Tauri binary, WASM, frontend, metadata files)."""
    errors: list[str] = []
    bin_name = _bin_name()
    binary = tree / "tauri" / bin_name
    if not binary.is_file():
        errors.append(f"missing bundled Tauri binary: tauri/{bin_name}")

    wasm_paths = (
        tree / "assets" / "engine.wasm",
        tree / "release" / "wasm" / "engine.wasm",
        tree / "frontend" / "dist" / "assets" / "wasm" / "engine.wasm",
    )
    if not any(p.is_file() for p in wasm_paths):
        errors.append("missing engine.wasm in package tree")

    frontend_index = tree / "frontend" / "dist" / "index.html"
    if not frontend_index.is_file():
        errors.append("missing frontend/dist/index.html")

    manifest = tree / "release" / "release_manifest.json"
    signature = tree / "release" / "signature.txt"
    aevara_state = tree / "release" / INSTALLER_STATE_FILENAME
    offline = tree / "OFFLINE_ONLY.flag"
    offline_release = tree / "release" / "OFFLINE_ONLY.flag"
    if not manifest.is_file():
        errors.append("missing release_manifest.json")
    if not signature.is_file():
        errors.append("missing signature.txt")
    if not aevara_state.is_file():
        errors.append("missing aevara_state.json (Phase 10.9G temporal lock)")
    if not offline.is_file() and not offline_release.is_file():
        errors.append("missing OFFLINE_ONLY.flag")

    api_dir = tree / "runtime" / "api"
    if api_dir.is_dir():
        errors.append("runtime/api must not ship in sealed desktop installers")

    return errors


def verify_installer_seal(tree: Path) -> list[str]:
    """
    Validate a sealed desktop installer or staging tree.

    Asserts embedded Tauri + WASM layout, release metadata, and forbids runtime leakage.
    """
    errors = list(verify_desktop_tree(tree))

    manifest_result = verify_embedded_release_assets(tree)
    errors.extend(manifest_result.errors)

    forbidden_paths = (
        tree / "runtime" / "api",
        tree / "api",
        tree / "launcher" / "orae_aevara_launcher.py",
        tree / "runtime" / "python",
        tree / "runtime" / "venv",
        tree / "embedded_python",
    )
    for path in forbidden_paths:
        if path.exists():
            rel = path.relative_to(tree) if path.is_relative_to(tree) else path
            errors.append(f"sealed installer must not ship: {rel}")

    npm_markers = (tree / "tauri" / "package.json", tree / "tauri" / "node_modules")
    for marker in npm_markers:
        if marker.exists():
            rel = marker.relative_to(tree)
            errors.append(f"sealed installer must not ship dev Tauri sources: {rel}")

    if (tree / "tauri").is_dir():
        from release.frontend_provenance import verify_tree_embed_parity

        errors.extend(verify_tree_embed_parity(tree))

    return errors


def verify_tree(tree: Path, *, label: str = "") -> list[str]:
    """Verify one installer tree; prefer full seal when tauri/ is present."""
    if (tree / "tauri").is_dir():
        errors = verify_installer_seal(tree)
    else:
        errors = verify_desktop_tree(tree)
    prefix = f"{label}: " if label else ""
    return [f"{prefix}{err}" if prefix else err for err in errors]


def _staging_ready_for_seal(path: Path) -> bool:
    """True when a staging directory looks like a sealed build worth verifying."""
    if not path.is_dir():
        return False
    if (path / "runtime" / "python").is_dir() and not (path / "tauri").is_dir():
        return False
    has_tauri_bin = any((path / "tauri" / name).is_file() for name in DESKTOP_BIN_NAMES)
    has_frontend = (path / "frontend" / "dist" / "index.html").is_file()
    return has_tauri_bin and has_frontend


def verify_staging_trees(*, skip_legacy_python: bool = True) -> InstallerSealResult:
    """
    Verify all known installer staging trees (desktop-tauri, windows-staging, release tree fallback).
    """
    result = InstallerSealResult(ok=True)
    legacy_only = True
    saw_staging_dir = False

    for label, path in (
        ("desktop-tauri", desktop_tauri_output_dir()),
        ("windows-staging", windows_staging_dir()),
    ):
        if not path.is_dir():
            continue
        saw_staging_dir = True
        if skip_legacy_python and (path / "runtime" / "python").is_dir() and not (path / "tauri").is_dir():
            continue
        if not _staging_ready_for_seal(path):
            continue
        legacy_only = False
        result.checked = True
        result.merge_errors(label, verify_installer_seal(path))

    if not result.checked:
        for tree in discover_release_version_roots():
            desktop = tree / "desktop-tauri"
            if desktop.is_dir() and _staging_ready_for_seal(desktop):
                legacy_only = False
                result.checked = True
                result.merge_errors("desktop-tauri", verify_installer_seal(desktop))

    if not result.checked:
        if legacy_only and saw_staging_dir:
            result.warnings.append("legacy staging only — rebuild sealed installer")
        elif saw_staging_dir:
            result.warnings.append("installer staging incomplete — rebuild sealed installer")
        else:
            result.warnings.append("installer seal: no staging trees present (skipped)")
        return result

    result.ok = not result.errors
    return result


def verify() -> InstallerSealResult:
    """Authoritative installer seal entrypoint for CI and certification."""
    return verify_staging_trees()


def _platform_dir_map(release_root: Path) -> dict[str, Path]:
    return {
        "tauri": release_root / "desktop-tauri",
        "windows": release_root / "windows",
        "linux": release_root / "linux",
    }


def _platform_has_artifacts(path: Path) -> bool:
    return path.is_dir() and any(path.iterdir())


def verify_sealed_release_tree(release_root: Path | None = None) -> InstallerSealResult:
    """27D — require windows, linux, and tauri bundles in the versioned release tree."""
    root = release_root or release_tree_root()
    result = InstallerSealResult(ok=True, checked=True)
    if not root.is_dir():
        result.errors.append(f"release tree missing: {root.relative_to(ROOT)}")
        result.ok = False
        return result

    for platform, path in _platform_dir_map(root).items():
        if not _platform_has_artifacts(path):
            result.errors.append(f"sealed release missing platform bundle: {platform}/")
            continue
        result.platforms.append(platform)
        if platform == "tauri":
            result.merge_errors(platform, verify_installer_seal(path))

    missing = set(SEALED_REQUIRED_PLATFORMS) - set(result.platforms)
    if missing:
        for platform in sorted(missing):
            result.errors.append(f"sealed release requires platform: {platform}")
    result.ok = not result.errors and len(result.platforms) == len(SEALED_REQUIRED_PLATFORMS)
    return result


def build_installer_seal_record(
    *,
    platforms: list[str],
    sealed: bool,
    release_root: Path | None = None,
) -> dict[str, Any]:
    root = release_root or release_tree_root()
    constants = read_engine_version_constants()
    wasm_path = root / "wasm" / "engine.wasm"
    seal_hash = sha256_file(wasm_path) if wasm_path.is_file() else ""
    return {
        "sealed": sealed,
        "platforms": sorted(platforms),
        "hash": f"sha256:{seal_hash}" if seal_hash else "",
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "engine_contract": constants["engine_contract_version"],
    }


def write_installer_seal_json(
    *,
    platforms: list[str],
    sealed: bool,
    release_root: Path | None = None,
) -> Path:
    """Write dist/release/v<version>/installers/installer_seal.json (27D)."""
    root = release_root or release_tree_root()
    installers_dir = root / "installers"
    installers_dir.mkdir(parents=True, exist_ok=True)
    record = build_installer_seal_record(platforms=platforms, sealed=sealed, release_root=root)
    path = installers_dir / "installer_seal.json"
    path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path


def seal_installers(*, release_root: Path | None = None) -> InstallerSealResult:
    """
    27D sealed mode — verify all required platforms and emit installer_seal.json.
    """
    root = release_root or release_tree_root()
    result = verify_sealed_release_tree(root)
    if result.ok:
        seal_path = write_installer_seal_json(
            platforms=result.platforms,
            sealed=True,
            release_root=root,
        )
        result.sealed = True
        result.seal_record_path = seal_path
    return result
