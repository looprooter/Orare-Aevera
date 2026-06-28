"""
Release-mode engine entrypoint guard (Phase 25.2 / Contract v1).

Single source of truth for production engine access: ``engine.query`` (stdin/stdout JSON).

In release mode this module blocks:
  - Loaded HTTP/API server modules (FastAPI, uvicorn, requests, …)
  - API server startup flags
  - Engine handler execution outside an active query context
  - Direct COSMOLOGY / CALENDAR access outside engine.query context

In dev mode, bypassing engine.query logs warnings (FastAPI debugging still allowed).
"""

from __future__ import annotations

import os
import sys
import warnings

RELEASE_VIOLATION_MSG = "Release runtime violation: invalid engine access"
WASM_VIOLATION_MSG = "WASM runtime violation: invalid engine access"

FORBIDDEN_HTTP_MODULES: tuple[str, ...] = (
    "api",
    "api.server",
    "uvicorn",
    "fastapi",
    "starlette",
    "requests",
    "httpx",
    "aiohttp",
    "urllib3",
)

FORBIDDEN_ENGINE_BYPASS_PREFIXES: tuple[str, ...] = (
    "COSMOLOGY",
    "CALENDAR",
)

FORBIDDEN_WASM_ESCAPE_MODULES: tuple[str, ...] = (
    "ctypes",
    "subprocess",
    "socket",
)

FORBIDDEN_WASM_HARD_MODE_MODULES: tuple[str, ...] = (
    "random",
    "time",
)

CANONICAL_ENTRYPOINT = "engine.query"

_engine_query_active = False
_dev_bypass_warned = False
_WASM_IMPORT_BASELINE: frozenset[str] = frozenset(sys.modules)


def product_runtime_mode() -> str:
    from engine.runtime_selector import get_runtime_mode

    return get_runtime_mode()


def is_release_mode() -> bool:
    return product_runtime_mode() == "release"


def is_dev_mode() -> bool:
    return product_runtime_mode() == "dev"


def is_wasm_mode() -> bool:
    return product_runtime_mode() == "wasm"


def _raise_release_violation() -> None:
    raise RuntimeError(RELEASE_VIOLATION_MSG)


def _raise_wasm_violation() -> None:
    raise RuntimeError(WASM_VIOLATION_MSG)


def _raise_production_violation() -> None:
    if is_wasm_mode():
        _raise_wasm_violation()
    _raise_release_violation()


def activate_engine_query_context() -> None:
    """Mark the current process as serving an engine.query request."""
    global _engine_query_active
    _engine_query_active = True


def deactivate_engine_query_context() -> None:
    global _engine_query_active
    _engine_query_active = False


def is_engine_query_context() -> bool:
    return _engine_query_active


def _caller_bypasses_engine_query() -> bool:
    """True when stack shows direct COSMOLOGY/CALENDAR access outside engine.query."""
    frame = sys._getframe(2)  # noqa: SLF001 — guard introspection
    module = frame.f_globals.get("__name__", "")
    if module.startswith("engine."):
        return False
    return any(
        module == prefix or module.startswith(f"{prefix}.")
        for prefix in FORBIDDEN_ENGINE_BYPASS_PREFIXES
    )


def _warn_dev_bypass_once() -> None:
    global _dev_bypass_warned
    if _dev_bypass_warned:
        return
    _dev_bypass_warned = True
    warnings.warn(
        f"Dev mode: engine access bypasses {CANONICAL_ENTRYPOINT}. "
        "Production runtimes must use engine.query only.",
        stacklevel=4,
        category=RuntimeWarning,
    )


def _warn_dev_http_modules() -> None:
    loaded = forbidden_modules_loaded()
    if loaded and is_dev_mode():
        warnings.warn(
            "Dev mode: HTTP/API modules loaded while engine is active: "
            + ", ".join(loaded)
            + ". Release builds must not import these during engine execution.",
            stacklevel=3,
            category=RuntimeWarning,
        )


def forbidden_modules_loaded() -> list[str]:
    hits: list[str] = []
    for mod_name in sys.modules:
        for forbidden in FORBIDDEN_HTTP_MODULES:
            if mod_name == forbidden or mod_name.startswith(f"{forbidden}."):
                hits.append(mod_name)
    return sorted(set(hits))


def forbidden_wasm_escape_modules_loaded() -> list[str]:
    """Escape modules imported after engine guard baseline (excludes test runner preload)."""
    hits: list[str] = []
    for mod_name in sys.modules:
        if mod_name in _WASM_IMPORT_BASELINE:
            continue
        for forbidden in FORBIDDEN_WASM_ESCAPE_MODULES + FORBIDDEN_WASM_HARD_MODE_MODULES:
            if mod_name == forbidden or mod_name.startswith(f"{forbidden}."):
                hits.append(mod_name)
    return sorted(set(hits))


def assert_no_http_modules_loaded() -> None:
    loaded = forbidden_modules_loaded()
    if loaded:
        _raise_production_violation()


def assert_no_api_server_started() -> None:
    if os.environ.get("ORAE_STARTING_API_SERVER") == "1":
        _raise_production_violation()


def assert_no_direct_engine_bypass() -> None:
    """Block direct COSMOLOGY/CALENDAR module calls outside engine.query in production."""
    if not (is_release_mode() or is_wasm_mode()) or is_engine_query_context():
        return
    if _caller_bypasses_engine_query():
        _raise_production_violation()


def assert_engine_query_context() -> None:
    if is_engine_query_context():
        return
    if is_release_mode() or is_wasm_mode():
        _raise_production_violation()
    if _caller_bypasses_engine_query():
        _warn_dev_bypass_once()


def assert_release_engine_purity(*, strict_sockets: bool = False) -> None:
    """
    Firewall for release-mode engine execution.

    Call at engine.query startup before dispatching handlers.
    """
    if is_wasm_mode():
        assert_wasm_engine_purity()
        return
    if not is_release_mode():
        _warn_dev_http_modules()
        return
    assert_no_http_modules_loaded()
    assert_no_api_server_started()
    assert_no_direct_engine_bypass()
    if strict_sockets:
        _install_socket_block()


def assert_wasm_engine_purity() -> None:
    """
    Firewall for WASM-mode engine execution (Phase 25.C3 / C4 hard mode).

    Blocks HTTP/API modules, COSMOLOGY/CALENDAR bypass, OS escape modules,
    and nondeterministic host imports. No Python engine fallback permitted.
    """
    if not is_wasm_mode():
        return
    assert_no_http_modules_loaded()
    assert_no_api_server_started()
    assert_no_direct_engine_bypass()
    escape_loaded = forbidden_wasm_escape_modules_loaded()
    if escape_loaded:
        _raise_wasm_violation()


def enforce_release_engine_context() -> None:
    """Full release check + activate query context (call once per query)."""
    assert_release_engine_purity()
    activate_engine_query_context()


def _install_socket_block() -> None:
    """Optional strict mode — block outbound sockets in release engine tests."""
    import socket

    if getattr(socket.socket, "_orae_release_guard", False):
        return

    _OriginalSocket = socket.socket

    class _GuardedSocket(_OriginalSocket):  # type: ignore[misc, valid-type]
        def connect(self, address):  # type: ignore[no-untyped-def]
            host = address[0] if isinstance(address, tuple) else str(address)
            host_str = str(host).lower()
            if host_str not in ("", "0.0.0.0"):
                raise OSError(
                    f"Release engine strict mode blocks socket connect to {address!r}"
                )
            return super().connect(address)

    _GuardedSocket._orae_release_guard = True  # type: ignore[attr-defined]
    socket.socket = _GuardedSocket  # type: ignore[misc, assignment]
