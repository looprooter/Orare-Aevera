"""Runtime bundle assembly, witness, and shell parity tests (OBS-3C)."""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from buildlib.dist_layout import ARTIFACT_COSMOLOGY_BUNDLE, ARTIFACT_UNIFIED, ARTIFACT_WASM_ENGINE
from buildlib.pyodide_bundle import build_cosmology_bundle
from buildlib.runtime_bundle import (
    BUNDLE_MANIFEST_NAME,
    RUNTIME_BUNDLE_SCHEMA,
    RuntimeBundleBuilder,
    RuntimeBundleError,
    ShellTarget,
    assert_shell_bundle_parity,
    bundle_content_tree_hash,
)
from buildlib.uaec import assemble_unified_bundle


@pytest.fixture
def uaec_ready() -> None:
    build_cosmology_bundle()
    required = [
        ARTIFACT_WASM_ENGINE,
        ARTIFACT_COSMOLOGY_BUNDLE,
        ROOT / "AstroApp" / "assets" / "wasmManifest.json",
        ROOT / "AstroApp" / "assets" / "aevara_state.json",
        ROOT / "wasm" / "calendar" / "artifact_pack.json",
    ]
    missing = [p for p in required if not p.is_file()]
    if missing:
        pytest.skip(f"runtime bundle sources missing: {missing}")
    assemble_unified_bundle()


def test_bundle_completeness(uaec_ready: None, tmp_path: Path) -> None:
    builder = RuntimeBundleBuilder(bundle_root=tmp_path / "runtime_bundle")
    builder.assemble_bundle()
    builder.verify_completeness()

    assert (builder.bundle_root / BUNDLE_MANIFEST_NAME).is_file()
    assert (builder._pyodide_dir() / "pyodide.js").is_file()
    assert (builder._pyodide_dir() / "pyodide.asm.js").is_file()
    assert (builder._pyodide_dir() / "pyodide.asm.wasm").is_file()
    assert (builder._pyodide_dir() / "python_stdlib.zip").is_file()
    assert (builder._pyodide_dir() / "pyodide-lock.json").is_file()
    assert not (builder._pyodide_dir() / "pyodide.wasm").exists()
    assert not (builder._pyodide_dir() / "stdlib").exists()
    assert not (builder._pyodide_dir() / "wheels").exists()
    assert (builder._cosmology_dir() / "cosmology_bundle.zip").is_file()
    assert (builder._witnesses_dir() / "bundle_manifest.sha256").is_file()


def test_bundle_manifest_schema(uaec_ready: None, tmp_path: Path) -> None:
    builder = RuntimeBundleBuilder(bundle_root=tmp_path / "runtime_bundle")
    manifest = builder.assemble_bundle()
    builder.bind_witnesses()

    assert manifest["schema"] == RUNTIME_BUNDLE_SCHEMA
    assert manifest["bundle_version"] == "1.0"
    assert "calendar" in manifest["engines"]
    assert "cosmology" in manifest["engines"]
    assert manifest["substrates"]["wasm"]["engine"] == "calendar"
    assert manifest["substrates"]["pyodide"]["engine"] == "cosmology"


def test_bundle_determinism(uaec_ready: None, tmp_path: Path) -> None:
    root_a = tmp_path / "bundle_a"
    root_b = tmp_path / "bundle_b"

    RuntimeBundleBuilder(bundle_root=root_a).assemble_bundle()
    RuntimeBundleBuilder(bundle_root=root_b).assemble_bundle()

    # Normalize non-semantic manifest fields before tree comparison
    for root in (root_a, root_b):
        manifest_path = root / BUNDLE_MANIFEST_NAME
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
        data.pop("timestamp", None)
        data.pop("bundle_id", None)
        manifest_path.write_text(json.dumps(data, sort_keys=True) + "\n", encoding="utf-8")
        witness = root / "witnesses" / "bundle_manifest.sha256"
        witness.unlink(missing_ok=True)

    assert bundle_content_tree_hash(root_a) == bundle_content_tree_hash(root_b)


def test_provenance_chain(uaec_ready: None, tmp_path: Path) -> None:
    builder = RuntimeBundleBuilder(bundle_root=tmp_path / "runtime_bundle")
    manifest = builder.assemble_bundle()

    wasm_manifest_sha = manifest["engines"]["calendar"]["file_shas"]["wasmManifest.json"]
    live = json.loads(
        (builder._calendar_dir() / "wasmManifest.json").read_text(encoding="utf-8")
    )
    assert wasm_manifest_sha

    cos_sha = manifest["engines"]["cosmology"]["scientific_package"]["sha256"]
    unified_cos_sha = json.loads(
        (ARTIFACT_UNIFIED / "uaec_manifest.json").read_text(encoding="utf-8")
    )["files"]["cosmology_bundle.zip"]
    assert cos_sha == unified_cos_sha


def test_shell_staging_parity(uaec_ready: None, tmp_path: Path) -> None:
    canonical = tmp_path / "canonical"
    expo = tmp_path / "expo"
    web = tmp_path / "web"

    builder = RuntimeBundleBuilder(bundle_root=canonical)
    builder.assemble_bundle()

    for dest, shell in ((expo, ShellTarget.EXPO), (web, ShellTarget.WEB)):
        staged = RuntimeBundleBuilder(bundle_root=canonical)
        staged.bundle_root = canonical
        # Patch destination for test isolation
        from buildlib import runtime_bundle as rb_mod

        original = rb_mod.SHELL_DESTINATIONS.copy()
        rb_mod.SHELL_DESTINATIONS[shell] = dest
        try:
            staged.stage_shell_bundle(shell)
            assert bundle_content_tree_hash(dest) == bundle_content_tree_hash(canonical)
        finally:
            rb_mod.SHELL_DESTINATIONS.update(original)


def test_completeness_fails_without_pyodide(uaec_ready: None, tmp_path: Path) -> None:
    builder = RuntimeBundleBuilder(bundle_root=tmp_path / "runtime_bundle")
    builder.assemble_bundle()
    (builder._pyodide_dir() / "pyodide.js").unlink()
    with pytest.raises(RuntimeBundleError, match="pyodide.js"):
        builder.verify_completeness()


def test_resolve_bundle_descriptor(uaec_ready: None, tmp_path: Path) -> None:
    builder = RuntimeBundleBuilder(bundle_root=tmp_path / "runtime_bundle")
    builder.assemble_bundle()

    from buildlib import runtime_bundle as rb_mod

    original = rb_mod.SHELL_DESTINATIONS[ShellTarget.CANONICAL]
    rb_mod.SHELL_DESTINATIONS[ShellTarget.CANONICAL] = builder.bundle_root
    try:
        resolved = builder.resolve_bundle(ShellTarget.CANONICAL)
    finally:
        rb_mod.SHELL_DESTINATIONS[ShellTarget.CANONICAL] = original

    assert resolved["schema"] == "orae-resolved-runtime-bundle/v1"
    assert Path(resolved["engines"]["calendar"]["wasm"]).is_file()
    assert Path(resolved["engines"]["cosmology"]["pyodide_js"]).is_file()
    assert Path(resolved["engines"]["cosmology"]["cosmology_bundle"]).is_file()
