"""Pyodide interpreter staging + provenance (OBS-3C / OBS-3G2 Phase 5)."""

from __future__ import annotations

import json
import shutil
import urllib.request
from pathlib import Path
from typing import Any

from buildlib.constants import ROOT
from buildlib.hash_utils import sha256_file
from buildlib.runtime_bundle_contract import (
    PYODIDE_FORBIDDEN_DIRS,
    PYODIDE_FORBIDDEN_FILES,
    PYODIDE_INDEX_REQUIRED,
    PYODIDE_PROVENANCE_FILENAME,
)

PYODIDE_VERSION = "0.27.7"
PYODIDE_INDEX_URL = f"https://cdn.jsdelivr.net/pyodide/v{PYODIDE_VERSION}/full/"
PYODIDE_NPM_ROOT = ROOT / "AstroApp" / "node_modules" / "pyodide"

PROVENANCE_SCHEMA = "orae-pyodide-runtime/v1"
PROVENANCE_FILENAME = PYODIDE_PROVENANCE_FILENAME

# Re-export — single source of truth is runtime_bundle_contract.
INDEX_CORE_FILES = PYODIDE_INDEX_REQUIRED


class PyodideRuntimeError(RuntimeError):
    """Hard failure — Pyodide runtime staging or provenance invalid."""


def _npm_package_dir() -> Path:
    pkg = PYODIDE_NPM_ROOT
    if not (pkg / "package.json").is_file():
        raise PyodideRuntimeError(
            f"missing npm pyodide package at {pkg} — run: cd AstroApp && npm install"
        )
    version = json.loads((pkg / "package.json").read_text(encoding="utf-8")).get("version")
    if version != PYODIDE_VERSION:
        raise PyodideRuntimeError(
            f"pyodide npm version {version!r} != pinned {PYODIDE_VERSION!r}"
        )
    return pkg


def _download(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(url, timeout=120) as response:
        dest.write_bytes(response.read())


def _record(dest_root: Path, rel: str) -> dict[str, str]:
    path = dest_root / rel
    if not path.is_file():
        raise PyodideRuntimeError(f"missing staged pyodide file: {path}")
    return {"name": rel, "sha256": sha256_file(path)}


def _stage_index_from_npm(dest_root: Path) -> list[dict[str, str]]:
    """Stage official Pyodide indexURL members from the pinned npm package."""
    npm_dir = _npm_package_dir()
    records: list[dict[str, str]] = []
    for name in INDEX_CORE_FILES:
        src = npm_dir / name
        if not src.is_file():
            raise PyodideRuntimeError(f"missing npm pyodide file: {src}")
        shutil.copy2(src, dest_root / name)
        records.append(_record(dest_root, name))
    return records


def _stage_index_from_cdn(dest_root: Path) -> list[dict[str, str]]:
    """CDN fallback — same official filenames as npm (build-time only)."""
    records: list[dict[str, str]] = []
    for name in INDEX_CORE_FILES:
        _download(f"{PYODIDE_INDEX_URL}{name}", dest_root / name)
        records.append(_record(dest_root, name))
    return records


def stage_pyodide_runtime(
    dest_root: Path,
    *,
    prefer_npm: bool = True,
) -> dict[str, Any]:
    """
    Stage pinned Pyodide runtime into dest_root and emit provenance witness.

    OBS-3G2 Phase 5: official browser indexURL layout only — no compatibility
    aliases, no extracted stdlib/, no wheels/ lock mirror.

    Build-time only — certified shells consume staged files, not CDN.
    """
    if dest_root.exists():
        shutil.rmtree(dest_root)
    dest_root.mkdir(parents=True)

    file_records: list[dict[str, str]] = []
    try:
        if prefer_npm:
            file_records.extend(_stage_index_from_npm(dest_root))
        else:
            file_records.extend(_stage_index_from_cdn(dest_root))
    except PyodideRuntimeError:
        if prefer_npm:
            file_records.extend(_stage_index_from_cdn(dest_root))
        else:
            raise

    record = {
        "schema": PROVENANCE_SCHEMA,
        "version": PYODIDE_VERSION,
        "index_url_build_only": PYODIDE_INDEX_URL,
        "files": sorted(file_records, key=lambda item: item["name"]),
    }
    provenance_path = dest_root / PROVENANCE_FILENAME
    provenance_path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    assert_pyodide_tree_matches_provenance(dest_root, record)
    for name in PYODIDE_FORBIDDEN_FILES:
        if (dest_root / name).exists():
            raise PyodideRuntimeError(f"retired compatibility artifact staged: {name}")
    for name in PYODIDE_FORBIDDEN_DIRS:
        if (dest_root / name).exists():
            raise PyodideRuntimeError(f"retired compatibility directory staged: {name}")
    return record


def read_pyodide_runtime_provenance(pyodide_root: Path) -> dict[str, Any]:
    path = pyodide_root / PROVENANCE_FILENAME
    if not path.is_file():
        raise PyodideRuntimeError(f"missing pyodide runtime provenance: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def assert_pyodide_tree_matches_provenance(pyodide_root: Path, record: dict[str, Any]) -> None:
    """
    OBS-3G2-B.6.2 — URL inventory reconstructs from provenance; the on-disk tree
    must not contain untracked files or FS walk ≠ URL listFiles.
    """
    expected = {PROVENANCE_FILENAME}
    for entry in record.get("files", []):
        name = entry.get("name")
        if name:
            expected.add(name)
    actual: set[str] = set()
    for path in pyodide_root.rglob("*"):
        if path.is_file():
            actual.add(path.relative_to(pyodide_root).as_posix())
    extra = sorted(actual - expected)
    if extra:
        raise PyodideRuntimeError(
            "untracked pyodide files break URL inventory equivalence: " + ", ".join(extra)
        )


def assert_pyodide_runtime_provenance(pyodide_root: Path) -> dict[str, Any]:
    record = read_pyodide_runtime_provenance(pyodide_root)
    if record.get("schema") != PROVENANCE_SCHEMA:
        raise PyodideRuntimeError(f"invalid pyodide provenance schema: {record.get('schema')!r}")
    if record.get("version") != PYODIDE_VERSION:
        raise PyodideRuntimeError(
            f"pyodide version mismatch: provenance={record.get('version')!r} "
            f"expected={PYODIDE_VERSION!r}"
        )
    for entry in record.get("files", []):
        name = entry.get("name")
        expected = entry.get("sha256")
        if not name or not expected:
            raise PyodideRuntimeError("pyodide provenance entry missing name or sha256")
        path = pyodide_root / name
        if not path.is_file():
            raise PyodideRuntimeError(f"pyodide staged file missing: {path}")
        live = sha256_file(path)
        if live != expected:
            raise PyodideRuntimeError(
                f"pyodide SHA mismatch for {name}: provenance={expected} live={live}"
            )
    for name in INDEX_CORE_FILES:
        if not (pyodide_root / name).is_file():
            raise PyodideRuntimeError(f"pyodide index contract missing: {name}")
    for name in PYODIDE_FORBIDDEN_FILES:
        if (pyodide_root / name).exists():
            raise PyodideRuntimeError(f"retired compatibility artifact present: {name}")
    for name in PYODIDE_FORBIDDEN_DIRS:
        if (pyodide_root / name).exists():
            raise PyodideRuntimeError(f"retired compatibility directory present: {name}")
    assert_pyodide_tree_matches_provenance(pyodide_root, record)
    return record
