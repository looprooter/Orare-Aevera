"""
OBS-3G2 Phase 5 — Canonical Runtime Bundle Contract (single source of truth).

Declares required members and directory layout for Runtime 1.0.
No compatibility aliases. No extracted stdlib mirror. No wheels lock duplicate.

Structural completeness only — does not compute witness hashes.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

# ---------------------------------------------------------------------------
# Directory layout (relative to Runtime Bundle root)
# ---------------------------------------------------------------------------

BUNDLE_MANIFEST_NAME: Final = "manifest.json"
BUNDLE_WITNESS_NAME: Final = "bundle_manifest.sha256"
WITNESSES_DIR: Final = "witnesses"
BUNDLE_WITNESS_REL: Final = f"{WITNESSES_DIR}/{BUNDLE_WITNESS_NAME}"

CALENDAR_ENGINE: Final = "calendar"
COSMOLOGY_ENGINE: Final = "cosmology"

CALENDAR_DIR: Final = f"engines/{CALENDAR_ENGINE}"
COSMOLOGY_DIR: Final = f"engines/{COSMOLOGY_ENGINE}"
PYODIDE_DIR: Final = f"{COSMOLOGY_DIR}/pyodide"
CALENDAR_WITNESSES_DIR: Final = f"{CALENDAR_DIR}/witnesses"

ENGINE_WASM: Final = "engine.wasm"
WASM_MANIFEST: Final = "wasmManifest.json"
AEAVARA_STATE: Final = "aevara_state.json"
ARTIFACT_PACK: Final = "artifact_pack.json"
FREEZE_LOCK_NAME: Final = "contract.freeze.lock.json"

COSMOLOGY_BUNDLE_FILENAME: Final = "cosmology_bundle.zip"
COSMOLOGY_PROVENANCE_FILENAME: Final = ".orae-cosmology-bundle-provenance.json"
UAEC_MANIFEST: Final = "uaec_manifest.json"

PYODIDE_PROVENANCE_FILENAME: Final = "pyodide_runtime_provenance.json"

# Official browser indexURL contract (upstream pyodide.js) — do not rename.
PYODIDE_INDEX_REQUIRED: Final[tuple[str, ...]] = (
    "pyodide.js",
    "pyodide.asm.js",
    "pyodide.asm.wasm",
    "python_stdlib.zip",
    "pyodide-lock.json",
)

# Retired Phase 2–4 compatibility artifacts — must not appear in Runtime 1.0.
PYODIDE_FORBIDDEN_FILES: Final[tuple[str, ...]] = (
    "pyodide.wasm",
    "wheels/pyodide-lock.json",
)

PYODIDE_FORBIDDEN_DIRS: Final[tuple[str, ...]] = (
    "stdlib",
    "wheels",
)


@dataclass(frozen=True)
class RuntimeBundleContract:
    """Immutable completeness contract for one Runtime Bundle root."""

    # Absolute paths from bundle root (POSIX).
    required_files: tuple[str, ...]
    required_dirs: tuple[str, ...]
    # Relative to pyodide/ — must exist as files.
    pyodide_index_required: tuple[str, ...]
    # Relative to pyodide/ — must not exist.
    pyodide_forbidden_files: tuple[str, ...]
    pyodide_forbidden_dirs: tuple[str, ...]


def runtime_bundle_contract() -> RuntimeBundleContract:
    """Return the sole authoritative Runtime Bundle completeness contract."""
    required_files = (
        BUNDLE_MANIFEST_NAME,
        f"{CALENDAR_DIR}/{ENGINE_WASM}",
        f"{CALENDAR_DIR}/{WASM_MANIFEST}",
        f"{CALENDAR_DIR}/{AEAVARA_STATE}",
        f"{CALENDAR_DIR}/{ARTIFACT_PACK}",
        f"{COSMOLOGY_DIR}/{COSMOLOGY_BUNDLE_FILENAME}",
        *[f"{PYODIDE_DIR}/{name}" for name in PYODIDE_INDEX_REQUIRED],
        f"{PYODIDE_DIR}/{PYODIDE_PROVENANCE_FILENAME}",
        f"{WITNESSES_DIR}/{UAEC_MANIFEST}",
        # Witness digest is required after bind; pre-bind validation skips it.
    )
    return RuntimeBundleContract(
        required_files=required_files,
        required_dirs=(
            CALENDAR_DIR,
            COSMOLOGY_DIR,
            PYODIDE_DIR,
            WITNESSES_DIR,
        ),
        pyodide_index_required=PYODIDE_INDEX_REQUIRED,
        pyodide_forbidden_files=PYODIDE_FORBIDDEN_FILES,
        pyodide_forbidden_dirs=PYODIDE_FORBIDDEN_DIRS,
    )


def pyodide_manifest_core_files() -> list[str]:
    """Manifest interpreter.core_files — official index members only."""
    return list(runtime_bundle_contract().pyodide_index_required)


def required_files_pre_bind() -> tuple[str, ...]:
    """Required members before witness binding (excludes bundle_manifest.sha256)."""
    return runtime_bundle_contract().required_files


def required_files_post_bind() -> tuple[str, ...]:
    """Required members after witness binding."""
    return required_files_pre_bind() + (BUNDLE_WITNESS_REL,)
