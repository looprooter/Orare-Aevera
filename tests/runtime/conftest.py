"""Pytest fixtures for tests/runtime/offline_core.py."""

from __future__ import annotations

import shutil
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests" / "release"))

from offline_helpers import ReleaseTreeProbe
from release_tree_fixtures import stage_minimal_release_tree


@pytest.fixture(scope="module")
def release_tree() -> ReleaseTreeProbe:
    wasm = ROOT / "dist" / "wasm" / "engine.wasm"
    if not wasm.is_file():
        pytest.skip("WASM engine not built — run build_wasm_engine.py")
    tmp = Path(tempfile.mkdtemp())
    root = stage_minimal_release_tree(tmp)
    probe = ReleaseTreeProbe(root=root)
    yield probe
    shutil.rmtree(tmp, ignore_errors=True)
