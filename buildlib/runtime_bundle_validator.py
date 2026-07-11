"""
OBS-3G2 Phase 5 — Runtime Bundle structural contract validator.

Validates canonical layout / required members only.
Does not compute witness hashes. Must run before bind_witnesses().
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from buildlib.runtime_bundle_contract import (
    BUNDLE_MANIFEST_NAME,
    BUNDLE_WITNESS_REL,
    CALENDAR_DIR,
    COSMOLOGY_DIR,
    COSMOLOGY_BUNDLE_FILENAME,
    PYODIDE_DIR,
    PYODIDE_PROVENANCE_FILENAME,
    required_files_post_bind,
    required_files_pre_bind,
    runtime_bundle_contract,
)


class RuntimeBundleContractError(RuntimeError):
    """Structural Runtime Bundle contract violation (specific reason)."""


def _fail(reason: str) -> None:
    raise RuntimeBundleContractError(reason)


def validate_runtime_bundle_contract(
    bundle_root: Path,
    *,
    require_witness: bool = False,
) -> None:
    """
    Validate Runtime Bundle structure against the canonical contract.

    Args:
        bundle_root: Absolute or relative path to a Runtime Bundle root.
        require_witness: When True, require witnesses/bundle_manifest.sha256
            (post-bind). When False, missing witness is OK; other required files
            must exist.
    """
    root = bundle_root.resolve()
    if not root.is_dir():
        _fail(f"Runtime Bundle root missing: {root}")

    contract = runtime_bundle_contract()
    required = required_files_post_bind() if require_witness else required_files_pre_bind()

    for rel in required:
        path = root / rel
        if not path.is_file():
            _fail(f"required Runtime Bundle member missing: {rel}")

    for rel in contract.required_dirs:
        path = root / rel
        if not path.is_dir():
            _fail(f"required Runtime Bundle directory missing: {rel}")

    pyodide = root / PYODIDE_DIR
    for name in contract.pyodide_index_required:
        if not (pyodide / name).is_file():
            _fail(f"Pyodide index contract missing: {name}")

    for name in contract.pyodide_forbidden_files:
        if (pyodide / name).exists():
            _fail(f"retired Pyodide compatibility artifact present: {name}")

    for name in contract.pyodide_forbidden_dirs:
        if (pyodide / name).exists():
            _fail(f"retired Pyodide compatibility directory present: {name}")

    # Manifest consistency (structure only — no hash recompute).
    manifest_path = root / BUNDLE_MANIFEST_NAME
    try:
        manifest: dict[str, Any] = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        _fail(f"manifest.json unreadable: {exc}")

    if not isinstance(manifest.get("engines"), dict):
        _fail("manifest.json missing engines object")
    engines = manifest["engines"]
    if "calendar" not in engines:
        _fail("manifest.json missing engines.calendar")
    if "cosmology" not in engines:
        _fail("manifest.json missing engines.cosmology")

    cosmology = engines["cosmology"]
    interpreter = cosmology.get("interpreter") if isinstance(cosmology, dict) else None
    if not isinstance(interpreter, dict):
        _fail("manifest.json missing engines.cosmology.interpreter")
    core_files = interpreter.get("core_files")
    if not isinstance(core_files, list):
        _fail("manifest.json missing engines.cosmology.interpreter.core_files")
    expected_core = list(contract.pyodide_index_required)
    if core_files != expected_core:
        _fail(
            "manifest core_files must equal official Pyodide index members exactly: "
            f"expected={expected_core!r} got={core_files!r}"
        )

    sci = cosmology.get("scientific_package") if isinstance(cosmology, dict) else None
    if not isinstance(sci, dict) or sci.get("name") != COSMOLOGY_BUNDLE_FILENAME:
        _fail(f"manifest cosmology scientific_package.name must be {COSMOLOGY_BUNDLE_FILENAME}")

    if not (pyodide / PYODIDE_PROVENANCE_FILENAME).is_file():
        _fail(f"Pyodide provenance missing: {PYODIDE_PROVENANCE_FILENAME}")

    if require_witness and not (root / BUNDLE_WITNESS_REL).is_file():
        _fail(f"bundle witness missing: {BUNDLE_WITNESS_REL}")

    _ = CALENDAR_DIR, COSMOLOGY_DIR
