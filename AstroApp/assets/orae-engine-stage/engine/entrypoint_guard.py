"""
Release-mode engine entrypoint guard (Phase 25.2).

Single source of truth for production engine access: ``engine.query`` (stdin/stdout JSON).

In release mode this module blocks:
  - Loaded HTTP/API server modules (FastAPI, uvicorn, requests, …)
  - API server startup flags
  - Engine handler execution outside an active query context
"""

from __future__ import annotations

import os
import sys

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

CANONICAL_ENTRYPOINT = "engine.query"

_engine_query_active = False


def product_runtime_mode() -> str:
    raw = os.environ.get("ORAE_PRODUCT_RUNTIME", "dev").strip().lower()
    return raw if raw in ("dev", "release") else "dev"


def is_release_mode() -> bool:
    return product_runtime_mode() == "release"


def activate_engine_query_context() -> None:
    """Mark the current process as serving an engine.query request."""
    global _engine_query_active
    _engine_query_active = True


def deactivate_engine_query_context() -> None:
    global _engine_query_active
    _engine_query_active = False


def is_engine_query_context() -> bool:
    return _engine_query_active


def forbidden_modules_loaded() -> list[str]:
    hits: list[str] = []
    for mod_name in sys.modules:
        for forbidden in FORBIDDEN_HTTP_MODULES:
            if mod_name == forbidden or mod_name.startswith(f"{forbidden}."):
                hits.append(mod_name)
    return sorted(set(hits))


def assert_no_http_modules_loaded() -> None:
    loaded = forbidden_modules_loaded()
    if loaded:
        raise RuntimeError(
            "Release engine forbids HTTP/API modules in-process: "
            + ", ".join(loaded)
        )


def assert_no_api_server_started() -> None:
    if os.environ.get("ORAE_STARTING_API_SERVER") == "1":
        raise RuntimeError(
            "Release engine context cannot run while ORAE_STARTING_API_SERVER=1"
        )


def assert_engine_query_context() -> None:
    if is_release_mode() and not is_engine_query_context():
        raise RuntimeError(
            f"Release mode requires all engine access via {CANONICAL_ENTRYPOINT} "
            "(stdin/stdout JSON or native bridge invoking it)"
        )


def assert_release_engine_purity(*, strict_sockets: bool = False) -> None:
    """
    Firewall for release-mode engine execution.

    Call at engine.query startup before dispatching handlers.
    """
    if not is_release_mode():
        return
    assert_no_http_modules_loaded()
    assert_no_api_server_started()
    if strict_sockets:
        _install_socket_block()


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
