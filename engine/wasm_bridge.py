"""
Rust/WASM interop boundary (Phase 25.C4).

Loads ``dist/wasm/engine.wasm`` via wasmtime and invokes ``engine_query``.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from engine.engine_version import WASM_ENGINE_SHA256, WASM_ENGINE_VERSION
from engine.json_serializer import canonicalize_json

ROOT = Path(__file__).resolve().parents[1]
WASM_INPUT_OFFSET = 8
DEFAULT_WASM_PATH = ROOT / "dist" / "wasm" / "engine.wasm"

WASM_ARTIFACT_MISSING = "WASM engine not built — C4 required artifact missing"

_wasm_path_override: Path | None = None


class WasmEngineError(RuntimeError):
    """WASM bridge execution failure."""


def set_wasm_artifact_path_override(path: Path | None) -> None:
    """Test / mobile parity hook — load WASM from alternate bundled path."""
    global _wasm_path_override
    _wasm_path_override = path
    reset_wasm_cache()


@lru_cache(maxsize=1)
def _wasm_artifact_path() -> Path:
    if _wasm_path_override is not None:
        return _wasm_path_override
    return DEFAULT_WASM_PATH


def wasm_artifact_path() -> Path:
    return _wasm_artifact_path()


def assert_wasm_artifact_present() -> Path:
    path = wasm_artifact_path()
    if not path.is_file():
        raise WasmEngineError(WASM_ARTIFACT_MISSING)
    if WASM_ENGINE_SHA256:
        import hashlib

        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != WASM_ENGINE_SHA256:
            raise WasmEngineError(
                f"WASM artifact hash mismatch: expected {WASM_ENGINE_SHA256}, got {digest}"
            )
    return path


@lru_cache(maxsize=1)
def _load_instance() -> tuple[Any, Any, Any, Any]:
    try:
        import wasmtime
    except ImportError as exc:
        raise WasmEngineError(
            "wasmtime is required for WASM execution — install with: poetry install --with wasm"
        ) from exc

    path = assert_wasm_artifact_present()
    engine = wasmtime.Engine()
    store = wasmtime.Store(engine)
    module = wasmtime.Module.from_file(engine, str(path))
    instance = wasmtime.Instance(store, module, [])

    exports = instance.exports(store)
    memory = exports["memory"]
    engine_query = exports["engine_query"]
    output_ptr_fn = exports["engine_query_output_ptr"]
    return store, memory, engine_query, output_ptr_fn


def reset_wasm_cache() -> None:
    """Clear cached wasmtime instance (tests only)."""
    _load_instance.cache_clear()
    _wasm_artifact_path.cache_clear()


def wasm_call_engine(input_json: str) -> str:
    """
    Invoke compiled WASM ``engine_query`` with canonical JSON input.

    Returns canonical JSON output envelope string.
    """
    assert_wasm_artifact_present()
    store, memory, engine_query, output_ptr_fn = _load_instance()

    payload = input_json.encode("utf-8")
    input_ptr = WASM_INPUT_OFFSET
    needed = input_ptr + len(payload)
    while memory.data_len(store) < needed:
        memory.grow(store, max(1, (needed - memory.data_len(store) + 65535) // 65536))

    memory.write(store, payload, input_ptr)

    out_len = engine_query(store, input_ptr, len(payload))
    if out_len <= 0:
        raise WasmEngineError("WASM engine_query returned empty output")

    out_ptr = output_ptr_fn(store)
    output_bytes = memory.read(store, out_ptr, out_ptr + out_len)
    output_str = output_bytes.decode("utf-8")

    parsed = json.loads(output_str)
    return canonicalize_json(parsed)


def wasm_engine_info() -> dict[str, str | None]:
    return {
        "wasm_engine_version": WASM_ENGINE_VERSION,
        "wasm_engine_sha256": WASM_ENGINE_SHA256,
        "wasm_artifact": str(wasm_artifact_path()),
    }
