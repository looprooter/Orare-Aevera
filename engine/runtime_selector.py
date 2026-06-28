"""Runtime mode selection and engine adapter factory (Phase 25.C2 / C3)."""

from __future__ import annotations

import os

from engine.runtime_interface import DevEngineRuntime, EngineRuntime, ReleaseEngineRuntime
from engine.runtime_wasm import WasmEngineRuntime

_VALID_MODES: frozenset[str] = frozenset({"dev", "release", "wasm"})

_cached_engine: EngineRuntime | None = None
_cached_mode: str | None = None


def get_runtime_mode() -> str:
    """
    Return active runtime mode from ``ORAE_PRODUCT_RUNTIME``.

    Supported values: ``dev``, ``release``, ``wasm``.
    Unknown values default to ``dev``.
    """
    raw = os.environ.get("ORAE_PRODUCT_RUNTIME", "dev").strip().lower()
    return raw if raw in _VALID_MODES else "dev"


def get_runtime_engine() -> EngineRuntime:
    """Return the platform runtime adapter for the current mode."""
    global _cached_engine, _cached_mode

    mode = get_runtime_mode()
    if _cached_engine is not None and _cached_mode == mode:
        return _cached_engine

    if mode == "wasm":
        # Phase C4: real WASM only — no Python engine fallback.
        _cached_engine = WasmEngineRuntime()
    elif mode == "release":
        _cached_engine = ReleaseEngineRuntime()
    else:
        _cached_engine = DevEngineRuntime()

    _cached_mode = mode
    return _cached_engine


def reset_runtime_cache() -> None:
    """Clear cached adapter (tests only)."""
    global _cached_engine, _cached_mode
    _cached_engine = None
    _cached_mode = None
