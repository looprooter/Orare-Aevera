"""Phase 26D.2 / 26E.3 — offline seal orchestration for staged release artifacts."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

from release.artifact_scan import ScanResult, scan_tree
from release.installer_seal import DESKTOP_BIN_NAMES, verify_tree
from release.manifest_verify import ManifestVerifyResult, verify_release_tree_integrity
from release.release_tree import discover_release_version_roots, release_dist_root

# Re-export for backward compatibility.
__all__ = [
    "SealCheckResult",
    "discover_release_version_roots",
    "release_dist_root",
    "verify_all_release_trees",
    "verify_offline_seal",
    "verify_platform_assets",
]


@dataclass
class SealCheckResult:
    ok: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    platforms_present: list[str] = field(default_factory=list)
    forbidden_hits: list[str] = field(default_factory=list)
    manifest_verified: bool = False
    signature_verified: bool = False

    def merge(self, other: SealCheckResult) -> None:
        self.errors.extend(other.errors)
        self.warnings.extend(other.warnings)
        self.platforms_present.extend(other.platforms_present)
        self.forbidden_hits.extend(other.forbidden_hits)
        self.manifest_verified = self.manifest_verified or other.manifest_verified
        self.signature_verified = self.signature_verified or other.signature_verified
        if not other.ok:
            self.ok = False

    def merge_scan(self, scan: ScanResult) -> None:
        self.forbidden_hits.extend(scan.forbidden_hits)
        self.errors.extend(scan.errors)
        if not scan.ok:
            self.ok = False

    def merge_manifest(self, manifest: ManifestVerifyResult) -> None:
        self.errors.extend(manifest.errors)
        self.warnings.extend(manifest.warnings)
        self.manifest_verified = self.manifest_verified or manifest.manifest_verified
        self.signature_verified = self.signature_verified or manifest.signature_verified
        if not manifest.ok:
            self.ok = False


def _find_file(root: Path, name: str) -> Path | None:
    direct = root / name
    if direct.is_file():
        return direct
    matches = sorted(root.rglob(name))
    return matches[0] if matches else None


def _find_wasm(root: Path) -> Path | None:
    for candidate in (
        root / "wasm" / "engine.wasm",
        root / "engine.wasm",
        root / "assets" / "engine.wasm",
        root / "release" / "wasm" / "engine.wasm",
    ):
        if candidate.is_file():
            return candidate
    return _find_file(root, "engine.wasm")


def _find_wasm_manifest(root: Path) -> Path | None:
    for candidate in (
        root / "wasmManifest.json",
        root / "assets" / "wasmManifest.json",
        root / "release" / "wasmManifest.json",
    ):
        if candidate.is_file():
            return candidate
    return _find_file(root, "wasmManifest.json")


def _find_offline_flag(root: Path) -> Path | None:
    for candidate in (root / "OFFLINE_ONLY.flag", root / "release" / "OFFLINE_ONLY.flag"):
        if candidate.is_file():
            return candidate
    return _find_file(root, "OFFLINE_ONLY.flag")


def _find_tauri_binary(root: Path) -> Path | None:
    for name in DESKTOP_BIN_NAMES:
        candidate = root / "tauri" / name
        if candidate.is_file():
            return candidate
    for name in DESKTOP_BIN_NAMES:
        found = _find_file(root / "tauri", name) if (root / "tauri").is_dir() else None
        if found is not None:
            return found
    return None


def verify_platform_assets(release_root: Path) -> SealCheckResult:
    """Verify required files per platform present under a versioned release tree."""
    from release.installer_assets import MANIFEST_FILENAME, SIGNATURE_FILENAME

    result = SealCheckResult(ok=True)

    manifest = release_root / "manifest.json"
    signature = release_root / "signature.txt"
    if not manifest.is_file():
        result.errors.append(f"missing release root manifest.json: {release_root}")
    if not signature.is_file():
        result.errors.append(f"missing release root signature.txt: {release_root}")

    wasm_root = release_root / "wasm" / "engine.wasm"
    if not wasm_root.is_file():
        result.errors.append(f"missing wasm/engine.wasm under {release_root.name}")

    desktop = release_root / "desktop-tauri"
    if desktop.is_dir():
        result.platforms_present.append("desktop-tauri")
        result.errors.extend(verify_tree(desktop, label="desktop-tauri"))
        if not _find_wasm(desktop):
            result.errors.append("desktop-tauri: missing engine.wasm")
        if not _find_wasm_manifest(desktop):
            result.warnings.append("desktop-tauri: wasmManifest.json not found")
        if not (desktop / "frontend" / "dist" / "index.html").is_file():
            result.errors.append("desktop-tauri: missing frontend/dist/index.html")
        if _find_tauri_binary(desktop) is None:
            result.errors.append("desktop-tauri: missing embedded Tauri executable")
        if _find_offline_flag(desktop) is None:
            result.errors.append("desktop-tauri: missing OFFLINE_ONLY.flag")

    android = release_root / "android"
    if android.is_dir() and any(android.iterdir()):
        result.platforms_present.append("android")
        if not _find_wasm(android):
            result.errors.append("android: missing engine.wasm")
        if not _find_wasm_manifest(android):
            result.errors.append("android: missing wasmManifest.json")

    linux = release_root / "linux"
    if linux.is_dir() and any(linux.iterdir()):
        result.platforms_present.append("linux")
        has_bundle = any(
            item.suffix in (".AppImage", ".flatpak") or "AppImage" in item.name
            for item in linux.iterdir()
            if item.is_file()
        )
        if not has_bundle:
            result.warnings.append("linux: no AppImage/Flatpak bundle detected (metadata-only?)")
        if not _find_wasm(linux) and not wasm_root.is_file():
            result.warnings.append("linux: engine.wasm not colocated (using release wasm/)")
        for meta_name in (MANIFEST_FILENAME, SIGNATURE_FILENAME):
            if not (linux / meta_name).is_file():
                result.warnings.append(f"linux: missing {meta_name}")

    windows = release_root / "windows"
    if windows.is_dir() and any(windows.iterdir()):
        result.platforms_present.append("windows")
        for meta_name in (MANIFEST_FILENAME, SIGNATURE_FILENAME):
            if not (windows / meta_name).is_file():
                result.warnings.append(f"windows: missing {meta_name}")

    if not result.platforms_present:
        result.warnings.append(f"{release_root.name}: no platform bundles detected")

    result.ok = not result.errors
    return result


def verify_offline_seal(
    release_root: Path | None = None,
    *,
    extra_scan_roots: Iterable[Path] | None = None,
) -> SealCheckResult:
    """Run full offline seal verification for one or all versioned release trees."""
    roots = [release_root] if release_root else discover_release_version_roots()
    if not roots:
        return SealCheckResult(ok=False, errors=["no versioned release tree under dist/release/"])

    combined = SealCheckResult(ok=True)
    for tree in roots:
        platform = verify_platform_assets(tree)
        leakage = scan_tree(tree, extra_roots=extra_scan_roots)
        integrity = verify_release_tree_integrity(tree)

        combined.merge(platform)
        combined.merge_scan(leakage)
        combined.merge_manifest(integrity)

    combined.ok = not combined.errors
    return combined


def verify_all_release_trees(
    *,
    extra_scan_roots: Iterable[Path] | None = None,
) -> SealCheckResult:
    """Verify every release tree under dist/release/."""
    return verify_offline_seal(extra_scan_roots=extra_scan_roots)
