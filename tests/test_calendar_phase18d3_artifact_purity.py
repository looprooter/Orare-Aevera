"""Phase 18D.3 — artifact purity and live/artifact parity acceptance tests."""

from __future__ import annotations

from unittest.mock import patch

import pytest

from CALENDAR.api import CalendarQueryAPI
from CALENDAR.models.calendar_live import CalendarLiveEngine
from CALENDAR.models.versioning import DEFAULT_ARTIFACT_ID
from CALENDAR.provider import create_calendar_provider
from CALENDAR.provider.artifact_disk import ArtifactDiskBackend
from CALENDAR.provider.artifact_purity import ArchitectureViolationError
from CALENDAR.validation.phase14_artifact_certification import (
    compare_month_panel,
    serialize_month_panel,
    sha256_hex,
)


def test_artifact_load_does_not_run_indexers():
    """Artifact init must not invoke load_cache_from_graphs (indexer rebuild)."""

    def forbidden(*_args, **_kwargs):
        raise AssertionError("load_cache_from_graphs must not run in artifact mode")

    with patch.object(CalendarLiveEngine, "load_cache_from_graphs", forbidden):
        provider = create_calendar_provider(mode="artifact")
        panel = provider.get_month_panel(0)
        assert panel["zodiac_window_index"] == 0


def test_artifact_provider_cache_access_forbidden():
    provider = create_calendar_provider(mode="artifact")
    assert isinstance(provider, ArtifactDiskBackend)
    with pytest.raises(RuntimeError, match="compute-free"):
        _ = provider.cache


def test_artifact_panel_provider_no_live_engine():
    api = CalendarQueryAPI(mode="artifact", artifact_id=DEFAULT_ARTIFACT_ID)
    with pytest.raises(ArchitectureViolationError):
        api.panel_provider.live_engine()


def test_artifact_mode_registry_summary_is_frozen():
    api = CalendarQueryAPI(mode="artifact", artifact_id=DEFAULT_ARTIFACT_ID)
    summary = api.registry_summary()
    assert summary["mode"] == "artifact"
    assert summary["zodiac_window_count"] == 444
    assert len(summary["zodiac_windows"]) == 444


def test_live_artifact_month_panel_parity_sample():
    live_api = CalendarQueryAPI(mode="live")
    art_api = CalendarQueryAPI(mode="artifact", artifact_id=DEFAULT_ARTIFACT_ID)
    for zw in (0, 1, 42, 200, 443):
        live_panel = live_api.month_panel(zw)
        art_panel = art_api.month_panel(zw)
        assert compare_month_panel(live_panel, art_panel, zodiac_window_index=zw) == []


def test_live_artifact_month_panel_hash_parity_sample():
    live_api = CalendarQueryAPI(mode="live")
    art_api = CalendarQueryAPI(mode="artifact", artifact_id=DEFAULT_ARTIFACT_ID)
    for zw in (0, 42, 443):
        live_h = sha256_hex(serialize_month_panel(live_api.month_panel(zw)))
        art_h = sha256_hex(serialize_month_panel(art_api.month_panel(zw)))
        assert live_h == art_h, f"hash mismatch at window {zw}"


def test_artifact_resolve_now_structure():
    api = CalendarQueryAPI(mode="artifact", artifact_id=DEFAULT_ARTIFACT_ID)
    now = api.resolve_now()
    assert "mayan_atomic_s" in now
    assert "snapshot" in now
    assert "month_panel" in now
    assert now["snapshot"]["temporal_state"]["structure"] is not None


def test_artifact_navigate_month():
    api = CalendarQueryAPI(mode="artifact", artifact_id=DEFAULT_ARTIFACT_ID)
    nav = api.navigate_month(10, 1)
    assert nav["zodiac_window_index"] == 11
    assert nav["month_panel"]["zodiac_window_index"] == 11


def test_artifact_purity_bundle_files_present():
    provider = create_calendar_provider(mode="artifact")
    assert isinstance(provider, ArtifactDiskBackend)
    bundle = provider.frozen_bundle
    assert bundle.registry
    assert bundle.temporal_index
    assert bundle.swas_snapshot
    assert bundle.manifest.get("purity_bundle") is True
