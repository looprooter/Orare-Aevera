"""
JSON stdin/stdout engine query CLI (Phase 25.1).

Release-mode clients invoke embedded Python without FastAPI::

    echo '{"op":"health"}' | python -m engine.query
    echo '{"op":"cosmology.live"}' | python -m engine.query
"""

from __future__ import annotations

import json
import sys
from typing import Any, Callable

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
    navigate_calendar_month,
    navigate_calendar_year,
)
from engine.entrypoint_guard import (
    assert_engine_query_context,
    deactivate_engine_query_context,
    enforce_release_engine_context,
)
from engine.cosmology import get_validation_snapshot


def _parse_request(raw: str) -> dict[str, Any]:
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError("request must be a JSON object")
    op = data.get("op")
    if not op or not isinstance(op, str):
        raise ValueError("missing string field: op")
    params = data.get("params") or {}
    if not isinstance(params, dict):
        raise ValueError("params must be an object")
    return {"op": op, "params": params}


def _optional_float(params: dict[str, Any], key: str) -> float | None:
    if key not in params or params[key] is None:
        return None
    return float(params[key])


def _optional_int(params: dict[str, Any], key: str) -> int | None:
    if key not in params or params[key] is None:
        return None
    return int(params[key])


_HANDLERS: dict[str, Callable[[dict[str, Any]], Any]] = {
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


def dispatch(op: str, params: dict[str, Any]) -> Any:
    assert_engine_query_context()
    handler = _HANDLERS.get(op)
    if handler is None:
        raise ValueError(f"unknown op: {op}")
    return handler(params)


def run_request(raw: str) -> dict[str, Any]:
    enforce_release_engine_context()
    try:
        req = _parse_request(raw)
        result = dispatch(req["op"], req["params"])
        return {"ok": True, "result": result}
    except Exception as exc:  # noqa: BLE001 — CLI boundary
        return {"ok": False, "error": str(exc)}
    finally:
        deactivate_engine_query_context()


def main() -> int:
    raw = sys.stdin.read()
    if not raw.strip():
        raw = json.dumps({"op": "health"})
    response = run_request(raw)
    sys.stdout.write(json.dumps(response, separators=(",", ":")))
    return 0 if response.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
