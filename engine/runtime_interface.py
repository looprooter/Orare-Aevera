"""Engine runtime interface — platform-agnostic query boundary (Phase 25.C2)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Callable

from engine.contract_v1 import error_response, parse_contract_input, success_response
from engine.entrypoint_guard import (
    activate_engine_query_context,
    assert_release_engine_purity,
    deactivate_engine_query_context,
)


def normalize_runtime_input(raw: str) -> dict[str, Any]:
    """Parse and normalize contract v1 or legacy bridge input."""
    return parse_contract_input(raw)


def _optional_float(params: dict[str, Any], key: str) -> float | None:
    if key not in params or params[key] is None:
        return None
    return float(params[key])


def _optional_int(params: dict[str, Any], key: str) -> int | None:
    if key not in params or params[key] is None:
        return None
    return int(params[key])


def _build_handlers() -> dict[str, Callable[[dict[str, Any]], Any]]:
    from engine import (
        get_calendar,
        get_calendar_month,
        get_calendar_now,
        get_calendar_registry,
        get_calendar_snapshot,
        get_cosmology_field_metadata,
        get_cosmology_live,
        get_cosmology_state,
        get_health,
        get_zodiac_state,
        get_ast_calendar_at,
        navigate_calendar_month,
        navigate_calendar_year,
    )
    from engine.cosmology import get_validation_snapshot

    return {
        "health": lambda _p: get_health(),
        "cosmology.state": lambda p: get_cosmology_state(_optional_float(p, "t")),
        "cosmology.live": lambda p: get_cosmology_live(
            _optional_float(p, "t"),
            include_direct=bool(p.get("include_direct", False)),
            include_derived=bool(p.get("include_derived", False)),
        ),
        "cosmology.metadata.fields": lambda _p: get_cosmology_field_metadata(),
        "calendar": lambda p: get_calendar(_optional_float(p, "t")),
        "calendar.now": lambda _p: get_calendar_now(),
        "calendar.snapshot": lambda p: get_calendar_snapshot(_optional_float(p, "t")),
        "calendar.month": lambda p: get_calendar_month(
            zodiac_window_index=_optional_int(p, "zodiac_window_index"),
            t=_optional_float(p, "t"),
        ),
        "calendar.registry": lambda _p: get_calendar_registry(),
        "calendar.zodiac": lambda p: get_zodiac_state(float(p["t"])),
        "calendar.ast": lambda p: get_ast_calendar_at(_optional_float(p, "t")),
        "calendar.navigate.month": lambda p: navigate_calendar_month(
            int(p["zodiac_window_index"]),
            int(p["direction"]),
        ),
        "calendar.navigate.year": lambda p: navigate_calendar_year(
            int(p["zodiac_window_index"]),
            int(p["direction"]),
        ),
        "validation.snapshot": lambda p: get_validation_snapshot(str(p["snapshot_id"])),
    }


_HANDLERS: dict[str, Callable[[dict[str, Any]], Any]] | None = None


def dispatch(op: str, params: dict[str, Any]) -> Any:
    """Execute an engine operation (internal — requires active query context)."""
    global _HANDLERS
    if _HANDLERS is None:
        _HANDLERS = _build_handlers()
    handler = _HANDLERS.get(op)
    if handler is None:
        raise ValueError(f"unknown op: {op}")
    return handler(params)


class EngineRuntime(ABC):
    """Strict runtime adapter: ``query(input_json) -> output_json``."""

    @property
    @abstractmethod
    def mode(self) -> str:
        """Runtime mode identifier (``dev``, ``release``, or ``wasm``)."""

    @property
    @abstractmethod
    def transport_path(self) -> str:
        """Execution transport category for platform routing."""

    @abstractmethod
    def query(self, input_json: dict[str, Any]) -> dict[str, Any]:
        """Execute a normalized engine request and return the contract envelope."""


class EmbeddedEngineRuntime(EngineRuntime):
    """Embedded Python reference engine (dev and release)."""

    def __init__(self, *, mode: str, transport_path: str) -> None:
        self._mode = mode
        self._transport_path = transport_path

    @property
    def mode(self) -> str:
        return self._mode

    @property
    def transport_path(self) -> str:
        return self._transport_path

    def query(self, input_json: dict[str, Any]) -> dict[str, Any]:
        from engine.transport_trace import TransportTraceTimer, trace_transport_query

        operation = input_json.get("op")
        params = input_json.get("params") or {}
        if not operation or not isinstance(operation, str):
            raise ValueError("missing string field: op")

        assert_release_engine_purity()
        activate_engine_query_context()
        timer = TransportTraceTimer()
        envelope: dict[str, Any]
        try:
            result = dispatch(operation, params)
            envelope = success_response(operation=operation, result=result)
        except Exception as exc:  # noqa: BLE001 — runtime boundary
            envelope = error_response(operation=operation, message=str(exc))
        finally:
            deactivate_engine_query_context()

        trace_transport_query(
            transport=self._transport_path,
            op=operation,
            params=params,
            envelope=envelope,
            dispatch_ms=timer.stop(),
        )
        return envelope


class DevEngineRuntime(EmbeddedEngineRuntime):
    """Dev runtime — FastAPI transport allowed; embedded query for engine.query CLI."""

    def __init__(self) -> None:
        super().__init__(mode="dev", transport_path="fastapi")


class ReleaseEngineRuntime(EmbeddedEngineRuntime):
    """Reference Python engine for golden generation and dev parity — not production runtime."""

    def __init__(self) -> None:
        super().__init__(mode="release", transport_path="embedded")

