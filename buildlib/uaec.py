"""Unified Artifact Export Contract (UAEC) — Phase 03 build assembly and mirroring."""

from __future__ import annotations

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from buildlib.constants import ROOT
from buildlib.dist_layout import (
    ARTIFACT_DESKTOP,
    ARTIFACT_FRONTEND,
    ARTIFACT_UNIFIED,
    ARTIFACT_WASM_ENGINE,
)
from buildlib.hash_utils import sha256_file

UAEC_SCHEMA = "orae-uaec/v1"
UAEC_VERSION = "3.0-crystallized"

ENGINE_WASM = "engine.wasm"
WASM_MANIFEST = "wasmManifest.json"
AEAVARA_STATE = "aevara_state.json"
ARTIFACT_PACK = "artifact_pack.json"
UAEC_MANIFEST = "uaec_manifest.json"

REQUIRED_ARTIFACTS = (ENGINE_WASM, WASM_MANIFEST, AEAVARA_STATE, ARTIFACT_PACK)

EXPO_ASSETS = ROOT / "AstroApp" / "assets"
ARTIFACT_PACK_SOURCE = ROOT / "wasm" / "calendar" / "artifact_pack.json"


def source_paths() -> dict[str, Path]:
    return {
        ENGINE_WASM: ARTIFACT_WASM_ENGINE,
        WASM_MANIFEST: EXPO_ASSETS / WASM_MANIFEST,
        AEAVARA_STATE: EXPO_ASSETS / AEAVARA_STATE,
        ARTIFACT_PACK: ARTIFACT_PACK_SOURCE,
    }


def build_uaec_manifest(*, file_shas: dict[str, str]) -> dict[str, Any]:
    return {
        "schema": UAEC_SCHEMA,
        "version": UAEC_VERSION,
        "timestamp": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "mode": "RELAXED",
        "artifacts": {
            "engine_wasm": "required",
            "wasm_manifest": "required",
            "aevara_state": "required",
            "artifact_pack": "required",
        },
        "files": file_shas,
        "integrity": {
            "sha_policy": "warn_only",
            "cross_env_enforcement": False,
        },
        "environments": {
            "expo": True,
            "web": True,
            "tauri": True,
            "static": True,
        },
    }


def assemble_unified_bundle() -> Path:
    """Assemble dist/artifacts/unified/ — single source of truth for all shells."""
    dest_root = ARTIFACT_UNIFIED
    if dest_root.exists():
        shutil.rmtree(dest_root)
    dest_root.mkdir(parents=True)

    file_shas: dict[str, str] = {}
    for name in REQUIRED_ARTIFACTS:
        src = source_paths()[name]
        if not src.is_file():
            raise FileNotFoundError(f"UAEC source missing: {src.relative_to(ROOT)}")
        dest = dest_root / name
        shutil.copy2(src, dest)
        file_shas[name] = sha256_file(dest)

    manifest = build_uaec_manifest(file_shas=file_shas)
    (dest_root / UAEC_MANIFEST).write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(f"UAEC unified bundle -> {dest_root.relative_to(ROOT)}")
    return dest_root


def _copy_unified_file(unified: Path, name: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(unified / name, dest)


def mirror_unified_to_expo() -> None:
    unified = ARTIFACT_UNIFIED
    if not (unified / ENGINE_WASM).is_file():
        raise FileNotFoundError("UAEC unified bundle missing — run assemble_unified_bundle()")

    _copy_unified_file(unified, ENGINE_WASM, EXPO_ASSETS / "wasm" / ENGINE_WASM)
    for name in (WASM_MANIFEST, AEAVARA_STATE, ARTIFACT_PACK):
        _copy_unified_file(unified, name, EXPO_ASSETS / name)
    print(f"UAEC mirrored -> {EXPO_ASSETS.relative_to(ROOT)}")


def mirror_unified_to_frontend_assets(frontend_root: Path) -> None:
    """Mirror UAEC contract files into a static web export assets tree."""
    unified = ARTIFACT_UNIFIED
    if not (unified / ENGINE_WASM).is_file():
        raise FileNotFoundError("UAEC unified bundle missing — run assemble_unified_bundle()")

    assets = frontend_root / "assets"
    _copy_unified_file(unified, ENGINE_WASM, assets / "wasm" / ENGINE_WASM)
    for name in (WASM_MANIFEST, AEAVARA_STATE, ARTIFACT_PACK, UAEC_MANIFEST):
        _copy_unified_file(unified, name, assets / name)
    print(f"UAEC mirrored -> {(assets).relative_to(ROOT)}")


def mirror_unified_to_desktop(desktop_root: Path | None = None) -> None:
    """Mirror UAEC into desktop staging tree (embedded frontend + top-level assets)."""
    unified = ARTIFACT_UNIFIED
    if not (unified / ENGINE_WASM).is_file():
        raise FileNotFoundError("UAEC unified bundle missing — run assemble_unified_bundle()")

    out = desktop_root or ARTIFACT_DESKTOP
    frontend_dist = out / "frontend" / "dist"
    if frontend_dist.is_dir():
        mirror_unified_to_frontend_assets(frontend_dist)

    assets = out / "assets"
    _copy_unified_file(unified, ENGINE_WASM, assets / ENGINE_WASM)
    for name in (WASM_MANIFEST, AEAVARA_STATE, ARTIFACT_PACK, UAEC_MANIFEST):
        _copy_unified_file(unified, name, assets / name)
    print(f"UAEC mirrored -> {out.relative_to(ROOT)}/assets")


def load_uaec_manifest() -> dict[str, Any]:
    path = ARTIFACT_UNIFIED / UAEC_MANIFEST
    if not path.is_file():
        raise FileNotFoundError(f"missing {path.relative_to(ROOT)}")
    return json.loads(path.read_text(encoding="utf-8"))


def expected_mirror_paths() -> dict[str, list[Path]]:
    """Return canonical mirror locations for validation."""
    frontend_assets = ARTIFACT_FRONTEND / "assets"
    desktop_frontend_assets = ARTIFACT_DESKTOP / "frontend" / "dist" / "assets"
    return {
        "expo": [
            EXPO_ASSETS / "wasm" / ENGINE_WASM,
            EXPO_ASSETS / WASM_MANIFEST,
            EXPO_ASSETS / AEAVARA_STATE,
            EXPO_ASSETS / ARTIFACT_PACK,
        ],
        "web": [
            frontend_assets / "wasm" / ENGINE_WASM,
            frontend_assets / WASM_MANIFEST,
            frontend_assets / AEAVARA_STATE,
            frontend_assets / ARTIFACT_PACK,
        ],
        "tauri": [
            desktop_frontend_assets / "wasm" / ENGINE_WASM,
            desktop_frontend_assets / WASM_MANIFEST,
            desktop_frontend_assets / AEAVARA_STATE,
            desktop_frontend_assets / ARTIFACT_PACK,
        ],
        "unified": [ARTIFACT_UNIFIED / name for name in (*REQUIRED_ARTIFACTS, UAEC_MANIFEST)],
    }
