"""
Phase 18D.1 — panel provider factory.

Selects LivePanelProvider or ArtifactPanelProvider using the same mode
resolution as create_calendar_provider (Phase 13).
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path

from CALENDAR.models.calendar_live import CalendarLiveEngine
from CALENDAR.models.calendar_version import CalendarVersion
from CALENDAR.provider.artifact_disk import ArtifactDiskBackend
from CALENDAR.provider.factory import CalendarMode, resolve_calendar_mode
from CALENDAR.provider.interface import CalendarProvider
from CALENDAR.provider.memory_cache import MemoryCacheBackend
from CALENDAR.provider.panels.artifact_provider import ArtifactPanelProvider
from CALENDAR.provider.panels.base import PanelProvider
from CALENDAR.provider.panels.live_provider import LivePanelProvider


class DelegatingPanelProvider(PanelProvider):
    """Thin wrapper for an existing CalendarProvider (backward compatibility)."""

    def __init__(self, backend: CalendarProvider) -> None:
        self._backend = backend

    @property
    def backend(self) -> CalendarProvider:
        return self._backend

    def live_engine(self) -> CalendarLiveEngine:
        if isinstance(self._backend, MemoryCacheBackend):
            return self._backend.live_engine
        return CalendarLiveEngine()

    def get_month_panel(self, zodiac_window_index: int) -> dict[str, Any]:
        return self._backend.get_month_panel(zodiac_window_index)


def wrap_calendar_provider(provider: CalendarProvider) -> PanelProvider:
    """Wrap an existing CalendarProvider in the appropriate PanelProvider."""
    if isinstance(provider, MemoryCacheBackend):
        return LivePanelProvider(backend=provider)
    if isinstance(provider, ArtifactDiskBackend):
        return ArtifactPanelProvider(backend=provider)
    return DelegatingPanelProvider(provider)


def create_panel_provider(
    *,
    mode: CalendarMode | None = None,
    version: CalendarVersion | None = None,
    engine: CalendarLiveEngine | None = None,
    artifacts_base: Path | None = None,
    env: Mapping[str, str] | None = None,
) -> PanelProvider:
    """Central factory — mirrors create_calendar_provider mode resolution."""
    resolved = resolve_calendar_mode(mode, env=env)
    ver = version or CalendarVersion.default()

    if resolved == "artifact":
        if version is not None:
            return ArtifactPanelProvider(
                version=ver,
                artifact_id=ver.artifact_id,
                artifacts_base=artifacts_base,
            )
        return ArtifactPanelProvider(use_current=True, artifacts_base=artifacts_base)
    return LivePanelProvider(engine=engine, version=ver)
