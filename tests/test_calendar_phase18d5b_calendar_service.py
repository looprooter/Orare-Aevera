"""Phase 18D.5B — calendar service singleton consolidation tests."""

from __future__ import annotations

from unittest.mock import patch

from CALENDAR.api import CalendarQueryAPI
from CALENDAR.runtime import get_calendar_api, reset_calendar_api
from COSMOLOGY.output.view_model.ast_oracle_time import resolve_ast_oracle_calendar


def test_get_calendar_api_returns_process_singleton():
    reset_calendar_api()
    first = get_calendar_api()
    second = get_calendar_api()
    assert first is second


def test_reset_calendar_api_clears_singleton():
    reset_calendar_api()
    first = get_calendar_api()
    reset_calendar_api()
    second = get_calendar_api()
    assert first is not second


def test_ast_resolver_shares_runtime_singleton():
    reset_calendar_api()
    api = get_calendar_api()
    t = api.now_mayan_atomic_s()
    direct = api.ast_calendar_at(t)
    curated = resolve_ast_oracle_calendar(t)
    assert curated is not None
    assert curated.to_dict() == direct


def test_server_routes_use_shared_singleton():
    reset_calendar_api()
    from api.server import calendar_now, calendar_registry

    shared = get_calendar_api()
    with patch.object(CalendarQueryAPI, "__init__", side_effect=AssertionError("no new API")):
        calendar_registry()
        calendar_now()
    assert get_calendar_api() is shared


def test_no_module_level_calendar_api_in_server():
    import api.server as server_mod

    source = open(server_mod.__file__, encoding="utf-8").read()
    assert "_calendar_api =" not in source
    assert "CalendarQueryAPI()" not in source


def test_ast_oracle_time_has_no_local_singleton():
    import COSMOLOGY.output.view_model.ast_oracle_time as mod

    source = open(mod.__file__, encoding="utf-8").read()
    assert "lru_cache" not in source
    assert "CalendarQueryAPI()" not in source
    assert "get_calendar_api" in source
