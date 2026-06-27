"""Phase 18D.4 — AST calendar boundary isolation tests."""

from __future__ import annotations

from unittest.mock import patch

import pytest

from CALENDAR.api import CalendarQueryAPI
from CALENDAR.models.calendar_live import CalendarLiveEngine
from CALENDAR.models.versioning import DEFAULT_ARTIFACT_ID
from CALENDAR.provider import create_calendar_provider
from CALENDAR.provider.artifact_disk import ArtifactDiskBackend
from COSMOLOGY.output.view_model.ast_oracle_time import resolve_ast_oracle_calendar


def test_cosmology_ast_resolver_has_no_indexer_imports():
    import COSMOLOGY.output.view_model.ast_oracle_time as mod

    source = open(mod.__file__, encoding="utf-8").read()
    assert "indexer.calendar.lookup" not in source
    assert "indexer.dynamic.lookup" not in source
    assert "api.cache" not in source
    assert "calendar_registry" not in source
    assert "dynamic_registry" not in source


def test_live_artifact_ast_calendar_parity_sample():
    live_api = CalendarQueryAPI(mode="live")
    art_api = CalendarQueryAPI(mode="artifact", artifact_id=DEFAULT_ARTIFACT_ID)
    t = live_api.now_mayan_atomic_s()
    live_ast = live_api.ast_calendar_at(t)
    art_ast = art_api.ast_calendar_at(t)
    assert live_ast is not None
    assert art_ast is not None
    assert live_ast == art_ast


def test_resolve_ast_oracle_calendar_uses_public_api():
    t = CalendarQueryAPI(mode="live").now_mayan_atomic_s()
    direct = CalendarQueryAPI(mode="live").ast_calendar_at(t)
    curated = resolve_ast_oracle_calendar(t)
    assert curated is not None
    assert curated.to_dict() == direct


def test_artifact_ast_calendar_without_load_cache_from_graphs():
    def forbidden(*_args, **_kwargs):
        raise AssertionError("load_cache_from_graphs must not run for artifact AST")

    with patch.object(CalendarLiveEngine, "load_cache_from_graphs", forbidden):
        api = CalendarQueryAPI(mode="artifact", artifact_id=DEFAULT_ARTIFACT_ID)
        result = api.ast_calendar_at(api.now_mayan_atomic_s())
        assert result is not None
        assert 1 <= result["month"] <= 12


def test_artifact_provider_ast_calendar_at():
    provider = create_calendar_provider(mode="artifact")
    assert isinstance(provider, ArtifactDiskBackend)
    api = CalendarQueryAPI(provider=provider)
    result = api.ast_calendar_at(api.now_mayan_atomic_s())
    assert result is not None
    assert set(result.keys()) == {"day", "month", "year"}
