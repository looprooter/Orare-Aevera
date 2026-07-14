"""Shared science-tree helpers for REL multi-platform packaging tests."""

from __future__ import annotations

import json
from pathlib import Path

from buildlib.hash_utils import sha256_file
from releng.snapshot.create import SnapshotterPaths


def science_tree(root: Path, *, windows_pe: bool = True) -> SnapshotterPaths:
    """Minimal certified artifact tree suitable for create_snapshot."""
    artifacts = root / "dist" / "artifacts"
    wasm = artifacts / "wasm"
    pyodide = artifacts / "pyodide"
    unified = artifacts / "unified"
    frontend = artifacts / "frontend"
    desktop = artifacts / "desktop" / "tauri"
    rb = root / "dist" / "runtime_bundle"
    cert_dir = root / "dist" / "runtime_certification"
    for d in (wasm, pyodide, unified, frontend, desktop, rb, cert_dir):
        d.mkdir(parents=True, exist_ok=True)
    (wasm / "engine.wasm").write_bytes(b"wasm-engine")
    (pyodide / "cosmology_bundle.zip").write_bytes(b"cosmo-zip")
    (pyodide / ".orae-cosmology-bundle-provenance.json").write_text(
        json.dumps({"schema": "orae-cosmology-bundle-provenance/v1", "lineage": "t"}),
        encoding="utf-8",
    )
    (unified / "uaec_manifest.json").write_text(
        json.dumps({"schema": "uaec/v1"}), encoding="utf-8"
    )
    (rb / "manifest.json").write_text(
        json.dumps({"schema": "orae-runtime-bundle/v1"}), encoding="utf-8"
    )
    (cert_dir / "runtime_certification.json").write_text(
        json.dumps({"status": "PASS", "runtime_version": "1.0"}), encoding="utf-8"
    )
    (frontend / ".orae-frontend-provenance.json").write_text(
        json.dumps({"schema": "orae-frontend-provenance/v1"}), encoding="utf-8"
    )
    if windows_pe:
        pe = desktop / "OraeAevara.exe"
        pe.write_bytes(b"MZ" + b"\x00" * 32)
        shell = pe
    else:
        shell = desktop / "OraeAevara"
        shell.write_bytes(b"\x7fELF" + b"\x00" * 60)
    (artifacts / "desktop" / "release.lock.json").write_text(
        json.dumps({"release_id": "x"}), encoding="utf-8"
    )
    return SnapshotterPaths(
        root=root,
        wasm_engine=wasm / "engine.wasm",
        cosmology_bundle=pyodide / "cosmology_bundle.zip",
        cosmology_provenance=pyodide / ".orae-cosmology-bundle-provenance.json",
        uaec_manifest=unified / "uaec_manifest.json",
        unified_dir=unified,
        runtime_bundle_manifest=rb / "manifest.json",
        runtime_bundle_dir=rb,
        frontend_dir=frontend,
        frontend_provenance=frontend / ".orae-frontend-provenance.json",
        desktop_dir=artifacts / "desktop",
        desktop_exe=shell,
        release_lock=artifacts / "desktop" / "release.lock.json",
        ter_path=root / "missing-ter.json",
        runtime_certification=cert_dir / "runtime_certification.json",
        snapshots_root=root / "dist" / "release" / "snapshots",
    )


def write_macos_app(root: Path) -> Path:
    app = (
        root
        / "dist"
        / "artifacts"
        / "platforms"
        / "macos"
        / "application_bundle"
        / "OraeAevara.app"
    )
    contents = app / "Contents"
    contents.mkdir(parents=True, exist_ok=True)
    (contents / "Info.plist").write_text("<plist></plist>", encoding="utf-8")
    (contents / "MacOS").mkdir(exist_ok=True)
    (contents / "MacOS" / "OraeAevara").write_bytes(b"\xcf\xfa\xed\xfe" + b"\x00" * 16)
    man = app.parent / "bundle_manifest.json"
    payload = {
        "schema": "orae.platform_bundle_manifest/v1",
        "platform": "macos",
        "kind": "application_bundle",
        "bundle": "OraeAevara.app",
    }
    man.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return app


def write_linux_elf(root: Path) -> Path:
    dest = (
        root / "dist" / "artifacts" / "platforms" / "linux" / "desktop_shell" / "OraeAevara"
    )
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(b"\x7fELF" + b"\x00" * 60)
    return dest


def authority_fingerprints(paths: SnapshotterPaths) -> dict[str, str]:
    return {
        "runtime": sha256_file(paths.runtime_bundle_manifest),
        "calendar": sha256_file(paths.wasm_engine),
        "cosmology": sha256_file(paths.cosmology_bundle),
        "uaec": sha256_file(paths.uaec_manifest),
    }
