"""Phase 13 — provider architecture tests."""

from __future__ import annotations

import os

from CALENDAR.api import CalendarQueryAPI
from CALENDAR.config.calendar_settings import SETTINGS
from CALENDAR.models.calendar_version import CalendarVersion
from CALENDAR.models.versioning import DEFAULT_ARTIFACT_ID
from CALENDAR.provider import (
    ArtifactDiskBackend,
    MemoryCacheBackend,
    create_calendar_provider,
    resolve_calendar_mode,
)


def test_calendar_version_identity():
    v = CalendarVersion.default()
    assert v.artifact_id == DEFAULT_ARTIFACT_ID
    assert v.event_graph_id == SETTINGS.event_graph_lineage_id
    assert CalendarVersion.from_artifact_id(DEFAULT_ARTIFACT_ID) == v


def test_provider_factory_live():
    provider = create_calendar_provider(mode="live")
    assert provider.source_kind == "live"
    panel = provider.get_month_panel(42)
    assert panel["zodiac_window_index"] == 42


def test_provider_factory_artifact():
    provider = create_calendar_provider(mode="artifact")
    assert provider.source_kind == "artifact"
    panel = provider.get_month_panel(42)
    assert panel["zodiac_window_index"] == 42


def test_api_delegates_to_provider():
    provider = create_calendar_provider(mode="artifact")
    api = CalendarQueryAPI(provider=provider)
    assert api.provider is provider
    assert api.month_panel(42)["zodiac_window_index"] == 42


def test_resolve_mode_from_env():
    assert resolve_calendar_mode(env={"ORACLE_CALENDAR_MODE": "artifact"}) == "artifact"
    assert resolve_calendar_mode(mode="live", env={"ORACLE_CALENDAR_MODE": "artifact"}) == "live"


def test_provider_types():
    live = MemoryCacheBackend()
    assert isinstance(live, MemoryCacheBackend)
    artifact = ArtifactDiskBackend()
    assert isinstance(artifact, ArtifactDiskBackend)
