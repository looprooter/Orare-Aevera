"""WASM runtime determinism enforcement (Phase 25.C4)."""

from __future__ import annotations

from typing import Any

WASM_DETERMINISM_VIOLATION = "WASM determinism violation: forbidden host capability"


def assert_wasm_determinism(env: Any | None = None) -> None:  # noqa: ARG001
    """
    Assert the Python host environment does not inject nondeterministic WASM bindings.

    Called before WASM execution in ``runtime_wasm.py``.
    """
    from engine.entrypoint_guard import (
        assert_wasm_engine_purity,
        forbidden_wasm_escape_modules_loaded,
        is_wasm_mode,
    )

    if not is_wasm_mode():
        return

    assert_wasm_engine_purity()

    if forbidden_wasm_escape_modules_loaded():
        raise RuntimeError(WASM_DETERMINISM_VIOLATION)
