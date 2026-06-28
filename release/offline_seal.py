"""Phase 26D.2 — offline seal verification for staged release artifacts."""

from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

from release.artifact_signer import verify_signature
from release.constants import ROOT, read_engine_version_constants, release_tree_root
from release.hash_utils import sha256_file
from release.installer_assets import MANIFEST_FILENAME, SIGNATURE_FILENAME, WASM_MANIFEST_FILENAME

TEXT_SCAN_SUFFIXES = frozenset(
    {
        ".js",
        ".html",
        ".htm",
        ".json",
        ".txt",
        ".bat",
        ".cmd",
        ".sh",
        ".flag",
        ".desktop",
        ".xml",
        ".ts",
        ".tsx",
        ".css",
        ".iss",
    }
)
BINARY_SKIP_SUFFIXES = frozenset(
    {
        ".wasm",
        ".exe",
        ".dll",
        ".so",
        ".dylib",
        ".zip",
        ".apk",
        ".aab",
        ".ipa",
        ".AppImage",
        ".ico",
        ".png",
        ".jpg",
        ".jpeg",
        ".gif",
        ".webp",
        ".bin",
        ".dat",
    }
)
DOC_SKIP_SUFFIXES = frozenset({".md", ".rst"})

FORBIDDEN_RUNTIME_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("http_url", re.compile(r"https?://", re.I)),
    ("loopback_ip", re.compile(r"127\.0\.0\.1", re.I)),
    ("localhost", re.compile(r"\blocalhost\b", re.I)),
    ("uvicorn", re.compile(r"\buvicorn\b", re.I)),
    ("fastapi", re.compile(r"\bFastAPI\b")),
    ("api_server", re.compile(r"api\.server", re.I)),
    ("engine_query_cli", re.compile(r"python\s+-m\s+engine\.query", re.I)),
    ("process_builder", re.compile(r"ProcessBuilder\s*\(", re.I)),
    ("npm_install", re.compile(r"npm\s+install", re.I)),
    ("cargo_build", re.compile(r"cargo\s+build", re.I)),
)

DESKTOP_BIN_NAMES = ("OraeAevara.exe", "OraeAevara", "orae-aevara.exe", "orae-aevara")


@dataclass
class SealCheckResult:
    ok: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    platforms_present: list[str] = field(default_factory=list)
    forbidden_hits: list[str] = field(default_factory=list)

    def merge(self, other: SealCheckResult) -> None:
        self.errors.extend(other.errors)
        self.warnings.extend(other.warnings)
        self.platforms_present.extend(other.platforms_present)
        self.forbidden_hits.extend(other.forbidden_hits)
        if not other.ok:
            self.ok = False


def release_dist_root() -> Path:
    return ROOT / "dist" / "release"


def discover_release_version_roots(base: Path | None = None) -> list[Path]:
    """Return versioned release trees under dist/release (e.g. v1.0.1/)."""
    root = base or release_dist_root()
    if not root.is_dir():
        return []

    versioned = sorted(
        path
        for path in root.iterdir()
        if path.is_dir() and path.name.startswith("v") and (path / "manifest.json").is_file()
    )
    if versioned:
        return versioned

    if (root / "manifest.json").is_file():
        return [root]
    return []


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


def _verify_desktop_tree_seal(tree: Path, *, label: str) -> list[str]:
    sys.path.insert(0, str(ROOT / "scripts"))
    from tauri_bundle import verify_desktop_tree, verify_installer_seal

    errors = verify_installer_seal(tree) if (tree / "tauri").is_dir() else verify_desktop_tree(tree)
    return [f"{label}: {err}" for err in errors]


def verify_platform_assets(release_root: Path) -> SealCheckResult:
    """Verify required files per platform present under a versioned release tree."""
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
        result.errors.extend(_verify_desktop_tree_seal(desktop, label="desktop-tauri"))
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


def _should_scan_file(path: Path) -> bool:
    if not path.is_file():
        return False
    suffix = path.suffix
    if suffix in BINARY_SKIP_SUFFIXES or suffix in DOC_SKIP_SUFFIXES:
        return False
    if suffix in TEXT_SCAN_SUFFIXES:
        return True
    return suffix == "" and path.name in ("AppRun", "OraeAevara")


def scan_forbidden_runtime_leakage(
    release_root: Path,
    *,
    extra_roots: Iterable[Path] | None = None,
) -> SealCheckResult:
    """Recursively scan staged production assets for forbidden runtime dependency strings."""
    result = SealCheckResult(ok=True)
    scan_roots = [release_root, *(extra_roots or ())]

    for scan_root in scan_roots:
        if not scan_root.is_dir():
            continue
        for path in sorted(scan_root.rglob("*")):
            if not _should_scan_file(path):
                continue
            try:
                text = path.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            rel = path.relative_to(release_root) if path.is_relative_to(release_root) else path
            for label, pattern in FORBIDDEN_RUNTIME_PATTERNS:
                if pattern.search(text):
                    hit = f"{rel}: forbidden {label}"
                    result.forbidden_hits.append(hit)
                    result.errors.append(hit)

    result.ok = not result.errors
    return result


def verify_manifest_integrity(release_root: Path) -> SealCheckResult:
    """Cross-check manifest, signature, installer config, and wasm manifest consistency."""
    result = SealCheckResult(ok=True)
    constants = read_engine_version_constants()

    manifest_path = release_root / "manifest.json"
    signature_path = release_root / "signature.txt"
    installer_config_path = release_root / "installer_config.json"

    if not manifest_path.is_file():
        result.errors.append("missing manifest.json for integrity verification")
        result.ok = False
        return result

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if signature_path.is_file():
        signature = signature_path.read_text(encoding="utf-8").strip()
        if not verify_signature(manifest, signature):
            result.errors.append("manifest.json signature mismatch vs signature.txt")
    else:
        result.errors.append("missing signature.txt for manifest verification")

    expected_fields = {
        "product_release_version": constants["product_release_version"],
        "engine_contract_version": constants["engine_contract_version"],
        "wasm_engine_version": constants["wasm_engine_version"],
        "calendar_artifact_id": constants["calendar_artifact_id"],
    }
    for key, expected in expected_fields.items():
        actual = manifest.get(key)
        if actual != expected:
            result.errors.append(
                f"manifest {key}={actual!r} != engine_version.py {expected!r}"
            )

    if installer_config_path.is_file():
        installer = json.loads(installer_config_path.read_text(encoding="utf-8"))
        if installer.get("version") != manifest.get("product_release_version"):
            result.errors.append("installer_config.json version != manifest product_release_version")
        if installer.get("engine_contract_version") != manifest.get("engine_contract_version"):
            result.errors.append("installer_config.json engine_contract_version mismatch")
        if installer.get("calendar_artifact_id") != manifest.get("calendar_artifact_id"):
            result.errors.append("installer_config.json calendar_artifact_id mismatch")

    hashes = manifest.get("hashes") or {}
    wasm_hash = hashes.get("wasm_binary_sha256")
    wasm_path = release_root / "wasm" / "engine.wasm"
    if wasm_hash and wasm_path.is_file():
        actual = sha256_file(wasm_path)
        if actual != wasm_hash:
            result.errors.append("wasm/engine.wasm hash != manifest hashes.wasm_binary_sha256")

    mobile_manifest_hash = hashes.get("mobile_wasm_manifest_sha256")
    mobile_manifest = ROOT / "AstroApp" / "assets" / "wasmManifest.json"
    if mobile_manifest_hash and mobile_manifest.is_file():
        actual = sha256_file(mobile_manifest)
        if actual != mobile_manifest_hash:
            result.errors.append("wasmManifest.json hash != manifest hashes.mobile_wasm_manifest_sha256")

    nested_manifest = _find_file(release_root, MANIFEST_FILENAME)
    if nested_manifest and nested_manifest != manifest_path:
        nested = json.loads(nested_manifest.read_text(encoding="utf-8"))
        nested_sig_path = nested_manifest.parent / SIGNATURE_FILENAME
        if nested_sig_path.is_file():
            nested_sig = nested_sig_path.read_text(encoding="utf-8").strip()
            if not verify_signature(nested, nested_sig):
                result.errors.append(
                    f"nested release manifest signature mismatch: {nested_manifest.relative_to(release_root)}"
                )

    wasm_manifest_path = _find_wasm_manifest(release_root)
    if wasm_manifest_path and wasm_manifest_path.is_file():
        try:
            json.loads(wasm_manifest_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            result.errors.append(f"invalid wasmManifest.json: {exc}")

    result.ok = not result.errors
    return result


def verify_offline_seal(
    release_root: Path | None = None,
    *,
    extra_scan_roots: Iterable[Path] | None = None,
) -> SealCheckResult:
    """Run full offline seal verification for one versioned release tree."""
    roots = [release_root] if release_root else discover_release_version_roots()
    if not roots:
        result = SealCheckResult(ok=False, errors=["no versioned release tree under dist/release/"])
        return result

    combined = SealCheckResult(ok=True)
    for tree in roots:
        platform = verify_platform_assets(tree)
        leakage = scan_forbidden_runtime_leakage(tree, extra_roots=extra_scan_roots)
        integrity = verify_manifest_integrity(tree)
        combined.merge(platform)
        combined.merge(leakage)
        combined.merge(integrity)

    combined.ok = not combined.errors
    return combined


def verify_all_release_trees(
    *,
    extra_scan_roots: Iterable[Path] | None = None,
) -> SealCheckResult:
    """Verify every release tree under dist/release/."""
    return verify_offline_seal(extra_scan_roots=extra_scan_roots)
