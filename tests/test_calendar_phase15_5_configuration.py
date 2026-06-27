"""Phase 15.5 — unified configuration authority tests."""

from __future__ import annotations

from CALENDAR.config.calendar_settings import CalendarSettings, SETTINGS
from CALENDAR.models.calendar_version import CalendarVersion
from CALENDAR.models.versioning import (
    CALENDAR_ENGINE_VERSION,
    DEFAULT_ARTIFACT_ID,
    EVENT_GRAPH_ID,
)
from CALENDAR.provider import create_calendar_provider, resolve_calendar_mode
from CALENDAR.provider.artifact_disk import ArtifactDiskBackend
from CALENDAR.provider.memory_cache import MemoryCacheBackend


def test_settings_load_with_expected_defaults():
    assert SETTINGS.cosmology_version == "1"
    assert SETTINGS.event_resolver_version == "1"
    assert SETTINGS.calendar_engine_version
    assert SETTINGS.mode in ("live", "artifact")


def test_event_graph_lineage_id():
    assert SETTINGS.event_graph_lineage_id == "event_graph_v1-1"
    assert EVENT_GRAPH_ID == SETTINGS.event_graph_lineage_id


def test_calendar_lineage_id():
    expected = (
        f"calendar_v{SETTINGS.cosmology_version}-"
        f"{SETTINGS.event_resolver_version}-"
        f"{SETTINGS.calendar_engine_version}"
    )
    assert SETTINGS.calendar_lineage_id == expected
    assert DEFAULT_ARTIFACT_ID == SETTINGS.calendar_lineage_id


def test_calendar_version_from_settings():
    version = SETTINGS.calendar_version()
    assert version.artifact_id == DEFAULT_ARTIFACT_ID
    assert version.event_graph_id == "event_graph_v1-1"
    assert CalendarVersion.default() == version


def test_versioning_axes_match_settings():
    assert CALENDAR_ENGINE_VERSION == int(SETTINGS.calendar_engine_version)


def test_resolve_mode_defaults_to_settings():
    assert resolve_calendar_mode(env={}) == SETTINGS.mode


def test_resolve_mode_explicit_overrides_settings():
    assert resolve_calendar_mode(mode="artifact", env={}) == "artifact"
    assert resolve_calendar_mode(mode="live", env={"ORACLE_CALENDAR_MODE": "artifact"}) == "live"


def test_resolve_mode_env_overrides_settings():
    assert resolve_calendar_mode(env={"ORACLE_CALENDAR_MODE": "artifact"}) == "artifact"


def test_provider_defaults_to_settings_mode():
    provider = create_calendar_provider(env={})
    if SETTINGS.mode == "live":
        assert isinstance(provider, MemoryCacheBackend)
    else:
        assert isinstance(provider, ArtifactDiskBackend)


def test_provider_explicit_mode_backward_compat():
    live = create_calendar_provider(mode="live", env={})
    artifact = create_calendar_provider(mode="artifact", env={})
    assert isinstance(live, MemoryCacheBackend)
    assert isinstance(artifact, ArtifactDiskBackend)


def test_invalid_settings_mode_raises():
    try:
        CalendarSettings(
            mode="invalid",
            cosmology_version=SETTINGS.cosmology_version,
            event_resolver_version=SETTINGS.event_resolver_version,
            calendar_engine_version=SETTINGS.calendar_engine_version,
        )
        raised = False
    except ValueError:
        raised = True
    assert raised
