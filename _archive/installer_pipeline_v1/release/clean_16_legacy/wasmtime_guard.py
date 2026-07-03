"""Phase 27D — wasmtime availability guard for sealed release builds."""

from __future__ import annotations


def wasmtime_available() -> bool:
    try:
        import wasmtime  # noqa: F401
    except ImportError:
        return False
    return True


def require_wasmtime(*, context: str = "sealed release") -> None:
    """Hard-fail when wasmtime is missing (27D: no skip allowed)."""
    if not wasmtime_available():
        raise RuntimeError(
            f"wasmtime is required for {context} — install with: poetry install --with wasm"
        )
