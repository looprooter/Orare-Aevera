#!/usr/bin/env python3
"""Phase 25.C6 / C7 — assemble unified release tree."""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from release.artifact_signer import embed_signature_targets
from release.constants import DIST_MANIFEST, product_release_version, release_tree_root
from release.installer_config import (
    android_output_dir,
    desktop_tauri_output_dir,
    ios_output_dir,
    linux_output_dir,
    load_installer_config,
    windows_output_dir,
)
from release.manifest_builder import build_manifest

PRODUCT_VERSION = product_release_version()


def _copy_if_exists(src: Path, dest: Path) -> bool:
    if not src.exists():
        return False
    dest.parent.mkdir(parents=True, exist_ok=True)
    if src.is_dir():
        if dest.exists():
            shutil.rmtree(dest)
        shutil.copytree(src, dest)
    else:
        shutil.copy2(src, dest)
    return True


def stage_release_tree(*, version: str | None = None) -> Path:
    ver = version or PRODUCT_VERSION
    config = load_installer_config()
    root = release_tree_root(ver)
    if root.exists():
        shutil.rmtree(root)
    root.mkdir(parents=True)

    manifest = build_manifest()
    manifest_path = root / "manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    wasm_dir = root / "wasm"
    wasm_dir.mkdir(parents=True, exist_ok=True)
    _copy_if_exists(ROOT / "dist" / "wasm" / "engine.wasm", wasm_dir / "engine.wasm")

    android_dir = root / "android"
    android_dir.mkdir(parents=True, exist_ok=True)
    _copy_if_exists(
        ROOT / "AstroApp" / "assets" / "wasm" / "engine.wasm",
        android_dir / "engine.wasm",
    )
    _copy_if_exists(
        ROOT / "AstroApp" / "assets" / "wasmManifest.json",
        android_dir / "wasmManifest.json",
    )
    android_release = android_output_dir()
    if android_release.is_dir():
        for item in android_release.iterdir():
            _copy_if_exists(item, android_dir / item.name)

    ios_dir = root / "ios"
    ios_dir.mkdir(parents=True, exist_ok=True)
    ios_release = ios_output_dir()
    if ios_release.is_dir():
        for item in ios_release.iterdir():
            _copy_if_exists(item, ios_dir / item.name)

    desktop_dir = root / "desktop-tauri"
    desktop_src = desktop_tauri_output_dir()
    if desktop_src.is_dir():
        _copy_if_exists(desktop_src, desktop_dir)
    else:
        desktop_dir.mkdir(parents=True, exist_ok=True)
        _copy_if_exists(ROOT / "frontend" / "dist", desktop_dir / "frontend" / "dist")
        _copy_if_exists(ROOT / "dist" / "wasm" / "engine.wasm", desktop_dir / "engine.wasm")

    windows_dir = root / "windows"
    windows_src = windows_output_dir()
    if windows_src.is_dir():
        _copy_if_exists(windows_src, windows_dir)
    else:
        legacy = ROOT / "dist" / f"OraeAevara_v{ver}"
        if legacy.is_dir():
            _copy_if_exists(legacy, windows_dir)

    linux_dir = root / "linux"
    linux_dir.mkdir(parents=True, exist_ok=True)
    linux_src = linux_output_dir()
    if linux_src.is_dir():
        for item in linux_src.iterdir():
            _copy_if_exists(item, linux_dir / item.name)
    else:
        legacy_linux = ROOT / "dist" / f"OraeAevara_v{ver}_linux"
        if legacy_linux.is_dir():
            for item in legacy_linux.iterdir():
                _copy_if_exists(item, linux_dir / item.name)

    installer_meta = root / "installer_config.json"
    installer_meta.write_text(
        json.dumps(config.as_dict(), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    signature = embed_signature_targets(manifest, release_root=root)
    (root / "signature.txt").write_text(signature + "\n", encoding="utf-8")

    build_manifest(output=DIST_MANIFEST)
    DIST_MANIFEST.with_name("release_signature.txt").write_text(signature + "\n", encoding="utf-8")

    print(f"Release tree -> {root.relative_to(ROOT)}")
    print(f"Signature -> {signature}")
    return root


def main() -> int:
    parser = argparse.ArgumentParser(description="Stage unified Orae Aevara release tree")
    parser.add_argument("--version", default=PRODUCT_VERSION)
    args = parser.parse_args()
    try:
        stage_release_tree(version=args.version)
    except Exception as exc:  # noqa: BLE001
        print(f"Stage release tree failed: {exc}", file=sys.stderr)
        return 1
    print("RELEASE_TREE_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
