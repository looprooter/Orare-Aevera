"""OBS-3G2 Phase 3 — Runtime Bundle contract + regression tests."""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from buildlib.dist_layout import ARTIFACT_COSMOLOGY_BUNDLE, ARTIFACT_UNIFIED, ARTIFACT_WASM_ENGINE
from buildlib.pyodide_bundle import build_cosmology_bundle
from buildlib.runtime_bundle import RuntimeBundleBuilder, RuntimeBundleError
from buildlib.runtime_bundle_contract import (
    PYODIDE_DIR,
    PYODIDE_INDEX_REQUIRED,
    pyodide_manifest_core_files,
    runtime_bundle_contract,
)
from buildlib.runtime_bundle_validator import (
    RuntimeBundleContractError,
    validate_runtime_bundle_contract,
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


@pytest.fixture
def assembled_bundle(uaec_ready: None, tmp_path: Path) -> Path:
    root = tmp_path / "runtime_bundle"
    RuntimeBundleBuilder(bundle_root=root).assemble_bundle()
    return root


def test_contract_is_single_source_for_pyodide_index() -> None:
    contract = runtime_bundle_contract()
    assert contract.pyodide_index_required == PYODIDE_INDEX_REQUIRED
    assert "pyodide.asm.js" in contract.pyodide_index_required
    assert "python_stdlib.zip" in contract.pyodide_index_required
    assert contract.pyodide_forbidden_files == ("pyodide.wasm", "wheels/pyodide-lock.json")
    assert "stdlib" in contract.pyodide_forbidden_dirs
    core = pyodide_manifest_core_files()
    assert core == list(PYODIDE_INDEX_REQUIRED)
    assert "pyodide.wasm" not in core
    assert "wheels/pyodide-lock.json" not in core


def test_contract_validation_passes(assembled_bundle: Path) -> None:
    validate_runtime_bundle_contract(assembled_bundle, require_witness=True)


def test_missing_pyodide_asm_js(assembled_bundle: Path) -> None:
    target = assembled_bundle / PYODIDE_DIR / "pyodide.asm.js"
    target.unlink()
    with pytest.raises(RuntimeBundleContractError, match="pyodide.asm.js"):
        validate_runtime_bundle_contract(assembled_bundle, require_witness=True)


def test_missing_python_stdlib_zip(assembled_bundle: Path) -> None:
    target = assembled_bundle / PYODIDE_DIR / "python_stdlib.zip"
    target.unlink()
    with pytest.raises(RuntimeBundleContractError, match="python_stdlib.zip"):
        validate_runtime_bundle_contract(assembled_bundle, require_witness=True)


def test_missing_pyodide_lock(assembled_bundle: Path) -> None:
    target = assembled_bundle / PYODIDE_DIR / "pyodide-lock.json"
    target.unlink()
    with pytest.raises(RuntimeBundleContractError, match="pyodide-lock.json"):
        validate_runtime_bundle_contract(assembled_bundle, require_witness=True)


def test_missing_pyodide_asm_wasm(assembled_bundle: Path) -> None:
    target = assembled_bundle / PYODIDE_DIR / "pyodide.asm.wasm"
    target.unlink()
    with pytest.raises(RuntimeBundleContractError, match="pyodide.asm.wasm"):
        validate_runtime_bundle_contract(assembled_bundle, require_witness=True)


def test_retired_compat_artifact_rejected(assembled_bundle: Path) -> None:
    alias = assembled_bundle / PYODIDE_DIR / "pyodide.wasm"
    alias.write_bytes((assembled_bundle / PYODIDE_DIR / "pyodide.asm.wasm").read_bytes())
    with pytest.raises(RuntimeBundleContractError, match="retired Pyodide compatibility artifact"):
        validate_runtime_bundle_contract(assembled_bundle, require_witness=True)


def test_retired_stdlib_dir_rejected(assembled_bundle: Path) -> None:
    stdlib = assembled_bundle / PYODIDE_DIR / "stdlib"
    stdlib.mkdir()
    (stdlib / "marker.py").write_text("# retired\n", encoding="utf-8")
    with pytest.raises(RuntimeBundleContractError, match="retired Pyodide compatibility directory"):
        validate_runtime_bundle_contract(assembled_bundle, require_witness=True)


def test_malformed_manifest(assembled_bundle: Path) -> None:
    (assembled_bundle / "manifest.json").write_text("{not-json", encoding="utf-8")
    with pytest.raises(RuntimeBundleContractError, match="manifest.json unreadable"):
        validate_runtime_bundle_contract(assembled_bundle, require_witness=True)


def test_incorrect_layout_missing_calendar_dir(assembled_bundle: Path) -> None:
    shutil.rmtree(assembled_bundle / "engines" / "calendar")
    with pytest.raises(RuntimeBundleContractError, match="engines/calendar"):
        validate_runtime_bundle_contract(assembled_bundle, require_witness=True)


def test_bind_refuses_when_contract_fails(assembled_bundle: Path) -> None:
    (assembled_bundle / PYODIDE_DIR / "pyodide.asm.js").unlink()
    builder = RuntimeBundleBuilder(bundle_root=assembled_bundle)
    with pytest.raises(RuntimeBundleError, match="refusing bind|Contract Validation FAIL"):
        builder.bind_witnesses()


def test_pre_bind_allows_missing_witness(uaec_ready: None, tmp_path: Path) -> None:
    root = tmp_path / "runtime_bundle"
    builder = RuntimeBundleBuilder(bundle_root=root)
    # Manual partial assemble up to manifest without bind.
    builder.assemble_bundle()
    # After assemble, witness exists. Remove it and validate pre-bind.
    witness = root / "witnesses" / "bundle_manifest.sha256"
    witness.unlink()
    validate_runtime_bundle_contract(root, require_witness=False)
    with pytest.raises(RuntimeBundleContractError, match="witnesses/bundle_manifest.sha256"):
        validate_runtime_bundle_contract(root, require_witness=True)
