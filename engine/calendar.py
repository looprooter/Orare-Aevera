"""Direct CALENDAR engine access — internal to engine.query handlers only."""

from __future__ import annotations

from typing import Any

from CALENDAR.runtime import get_calendar_api
from engine.entrypoint_guard import assert_engine_query_context


def _guard() -> None:
    assert_engine_query_context()


def get_calendar_now() -> dict[str, Any]:
    _guard()
    return get_calendar_api().resolve_now()


def get_calendar(t: float | None = None) -> dict[str, Any]:
    _guard()
    if t is None:
        return get_calendar_now()
    return get_calendar_api().calendar_snapshot(t)


def get_calendar_snapshot(t: float | None = None) -> dict[str, Any]:
    _guard()
    if t is None:
        t = get_calendar_api().now_mayan_atomic_s()
    return get_calendar_api().calendar_snapshot(t)


def get_calendar_month(
    *,
    zodiac_window_index: int | None = None,
    t: float | None = None,
) -> dict[str, Any]:
    _guard()
    api = get_calendar_api()
    if zodiac_window_index is not None:
        return api.month_panel(zodiac_window_index)
    if t is None:
        t = api.now_mayan_atomic_s()
    return api.month_panel_at(t)


def get_zodiac_state(t: float) -> dict[str, Any]:
    _guard()
    return get_calendar_api().month_panel_at(t)


def get_calendar_registry() -> dict[str, Any]:
    _guard()
    return get_calendar_api().registry_summary()


def navigate_calendar_month(
    zodiac_window_index: int,
    direction: int,
) -> dict[str, Any]:
    _guard()
    return get_calendar_api().navigate_month(zodiac_window_index, direction)


def navigate_calendar_year(
    zodiac_window_index: int,
    direction: int,
) -> dict[str, Any]:
    _guard()
    return get_calendar_api().navigate_year(zodiac_window_index, direction)


def get_ast_calendar_at(t: float | None = None) -> dict[str, Any]:
    """Canonical AST calendar date at Mayan Atomic instant."""
    _guard()
    api = get_calendar_api()
    if t is None:
        t = api.now_mayan_atomic_s()
    ast = api.ast_calendar_at(t)
    if ast is None:
        raise ValueError(f"No AST calendar at t={t}")
    snap = api.calendar_snapshot(t)
    return {
        "day": ast["day"],
        "month": ast["month"],
        "year": ast["year"],
        "ordinal": ast["day"],
        "panel_index": snap.get("zodiac_window_index"),
    }
