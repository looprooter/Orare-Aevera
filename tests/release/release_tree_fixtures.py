"""Shared minimal release-tree staging for offline seal tests."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def stage_minimal_release_tree(base: Path) -> Path:
    """Create a minimal passing release tree for verifier tests."""
    from release.artifact_signer import sign_manifest
    from release.manifest_builder import build_manifest

    release_root = base / "v1.0.1"
    release_root.mkdir(parents=True)

    manifest = build_manifest()
    (release_root / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    signature = sign_manifest(manifest)
    (release_root / "signature.txt").write_text(signature + "\n", encoding="utf-8")
    (release_root / "installer_config.json").write_text(
        json.dumps(
            {
                "version": manifest["product_release_version"],
                "engine_contract_version": manifest["engine_contract_version"],
                "calendar_artifact_id": manifest["calendar_artifact_id"],
            },
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )

    wasm_dir = release_root / "wasm"
    wasm_dir.mkdir()
    wasm_src = ROOT / "dist" / "wasm" / "engine.wasm"
    if wasm_src.is_file():
        (wasm_dir / "engine.wasm").write_bytes(wasm_src.read_bytes())
    else:
        (wasm_dir / "engine.wasm").write_bytes(b"\x00asm")

    desktop = release_root / "desktop-tauri"
    (desktop / "tauri").mkdir(parents=True)
    (desktop / "tauri" / "OraeAevara.exe").write_bytes(b"MZ-fake")
    frontend = desktop / "frontend" / "dist"
    wasm_assets = frontend / "assets" / "wasm"
    wasm_assets.mkdir(parents=True)
    (frontend / "index.html").write_text("<html></html>", encoding="utf-8")
    (wasm_assets / "engine.wasm").write_bytes((wasm_dir / "engine.wasm").read_bytes())
    (desktop / "assets").mkdir()
    (desktop / "assets" / "engine.wasm").write_bytes((wasm_dir / "engine.wasm").read_bytes())
    (desktop / "assets" / "wasmManifest.json").write_text("{}", encoding="utf-8")
    release = desktop / "release"
    (release / "wasm").mkdir(parents=True)
    (release / "wasm" / "engine.wasm").write_bytes((wasm_dir / "engine.wasm").read_bytes())
    (release / "release_manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    (release / "signature.txt").write_text(signature + "\n", encoding="utf-8")
    (desktop / "OFFLINE_ONLY.flag").write_text("offline_only=1\n", encoding="utf-8")
    (release / "OFFLINE_ONLY.flag").write_text("offline_only=1\n", encoding="utf-8")

    android = release_root / "android"
    android.mkdir()
    (android / "engine.wasm").write_bytes((wasm_dir / "engine.wasm").read_bytes())
    (android / "wasmManifest.json").write_text("{}", encoding="utf-8")

    return release_root
