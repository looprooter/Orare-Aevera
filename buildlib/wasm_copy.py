"""Canonical WASM copy helpers for the minimal production build chain (Phase CLEAN-16).

Copies engine.wasm from dist/artifacts/wasm/ and verifies against contract freeze lock.
No installer embedding, provenance, or package mutation.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from buildlib.constants import ROOT
from buildlib.dist_layout import ARTIFACT_WASM_ENGINE
from buildlib.hash_utils import sha256_file

WASM_SRC = ARTIFACT_WASM_ENGINE
FREEZE_LOCK_PATH = ROOT / "contract" / "freeze" / "contract.freeze.lock.json"


def canonical_wasm_path() -> Path:
    return WASM_SRC


def wasm_sha256_from_source() -> str:
    path = canonical_wasm_path()
    if not path.is_file():
        raise FileNotFoundError(
            f"missing canonical WASM: {path.relative_to(ROOT)} — run scripts/build_wasm_engine.py"
        )
    return sha256_file(path)


def assert_wasm_matches_freeze_lock() -> str:
    wasm_hash = wasm_sha256_from_source()
    if not FREEZE_LOCK_PATH.is_file():
        raise FileNotFoundError(f"missing freeze lock: {FREEZE_LOCK_PATH.relative_to(ROOT)}")
    lock = json.loads(FREEZE_LOCK_PATH.read_text(encoding="utf-8"))
    expected = lock.get("wasm_artifact_sha256")
    if not expected:
        raise RuntimeError("freeze lock missing wasm_artifact_sha256")
    if wasm_hash != expected:
        raise RuntimeError(
            f"WASM hash mismatch: {WASM_SRC.relative_to(ROOT)}={wasm_hash} "
            f"!= freeze lock expected {expected}"
        )
    return wasm_hash


def copy_canonical_wasm(dest: Path) -> Path:
    assert_wasm_matches_freeze_lock()
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(canonical_wasm_path(), dest)
    return dest


def synchronize_wasm_copies_under(root: Path) -> list[Path]:
    assert_wasm_matches_freeze_lock()
    updated: list[Path] = []
    for path in sorted(root.rglob("*.wasm")):
        if path.name.startswith("engine"):
            copy_canonical_wasm(path)
            updated.append(path)
    return updated


def assert_wasm_tree_matches_freeze_lock(root: Path) -> None:
    expected = assert_wasm_matches_freeze_lock()
    for path in root.rglob("engine*.wasm"):
        if path.is_file():
            actual = sha256_file(path)
            if actual != expected:
                raise RuntimeError(
                    f"WASM mismatch under {root.relative_to(ROOT)}: "
                    f"{path.relative_to(ROOT)}={actual} != expected {expected}"
                )
