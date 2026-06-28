"""Runtime mode helpers for embedded engine (Phase 25.1 / Contract v1 / C2)."""

from __future__ import annotations

from engine.engine_version import ENGINE_CONTRACT_VERSION, ENGINE_IMPLEMENTATION_VERSION
from engine.runtime_selector import get_runtime_mode

PRODUCT_VERSION = ENGINE_IMPLEMENTATION_VERSION


def product_runtime_mode() -> str:
    """Return ``dev``, ``release``, or ``wasm`` from ORAE_PRODUCT_RUNTIME."""
    return get_runtime_mode()


def get_health() -> dict[str, str]:
    return {
        "status": "ok",
        "version": PRODUCT_VERSION,
        "runtime": product_runtime_mode(),
        "engine_contract_version": ENGINE_CONTRACT_VERSION,
    }
