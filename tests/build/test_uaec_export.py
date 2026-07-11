"""Tests for UAEC unified artifact export (Phase 03)."""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from buildlib.dist_layout import ARTIFACT_COSMOLOGY_BUNDLE, ARTIFACT_UNIFIED, ARTIFACT_WASM_ENGINE
from buildlib.hash_utils import sha256_file
from buildlib.pyodide_bundle import build_cosmology_bundle
from buildlib.uaec import (
    AEAVARA_STATE,
    ARTIFACT_PACK,
    COSMOLOGY_BUNDLE,
    ENGINE_WASM,
    UAEC_MANIFEST,
    WASM_MANIFEST,
    assemble_unified_bundle,
    expected_mirror_paths,
    mirror_unified_to_expo,
)
from buildlib.validate_uaec_export import validate_uaec_export


@pytest.fixture
def uaec_sources_present() -> None:
    build_cosmology_bundle()
    required = [
        ARTIFACT_WASM_ENGINE,
        ARTIFACT_COSMOLOGY_BUNDLE,
        ROOT / "AstroApp" / "assets" / WASM_MANIFEST,
        ROOT / "AstroApp" / "assets" / AEAVARA_STATE,
        ROOT / "wasm" / "calendar" / ARTIFACT_PACK,
    ]
    missing = [p for p in required if not p.is_file()]
    if missing:
        pytest.skip(f"UAEC source artifacts missing: {missing}")


def test_assemble_unified_bundle_creates_manifest(uaec_sources_present: None) -> None:
    unified = assemble_unified_bundle()
    assert unified.is_dir()
    for name in (ENGINE_WASM, WASM_MANIFEST, AEAVARA_STATE, ARTIFACT_PACK, COSMOLOGY_BUNDLE, UAEC_MANIFEST):
        assert (unified / name).is_file(), name
    manifest = json.loads((unified / UAEC_MANIFEST).read_text(encoding="utf-8"))
    assert manifest["schema"] == "orae-uaec/v1"
    assert manifest["version"] == "3.0-crystallized"
    assert set(manifest["files"]) == {
        ENGINE_WASM,
        WASM_MANIFEST,
        AEAVARA_STATE,
        ARTIFACT_PACK,
        COSMOLOGY_BUNDLE,
    }


def test_mirror_expo_matches_unified(uaec_sources_present: None) -> None:
    assemble_unified_bundle()
    mirror_unified_to_expo()
    unified_sha = sha256_file(ARTIFACT_UNIFIED / ENGINE_WASM)
    expo_sha = sha256_file(ROOT / "AstroApp" / "assets" / "wasm" / ENGINE_WASM)
    assert unified_sha == expo_sha


def test_validate_uaec_expo_and_unified(uaec_sources_present: None) -> None:
    assemble_unified_bundle()
    mirror_unified_to_expo()
    report = validate_uaec_export()
    assert report["passed"] is True
    assert not report["errors"]


def test_expected_mirror_paths_include_unified() -> None:
    paths = expected_mirror_paths()
    assert "unified" in paths
    assert "expo" in paths
    assert len(paths["unified"]) == 6
