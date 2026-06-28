"""Phase 13 — calendar provider layer."""

from CALENDAR.provider.artifact_disk import ArtifactCalendarProvider, ArtifactDiskBackend
from CALENDAR.provider.artifact_loader import FrozenArtifactBundle, load_frozen_artifact
from CALENDAR.provider.artifact_purity import ArchitectureViolationError, artifact_purity_guard
from CALENDAR.provider.factory import CalendarMode, create_calendar_provider, resolve_calendar_mode
from CALENDAR.provider.interface import CalendarProvider
from CALENDAR.provider.memory_cache import LiveCalendarProvider, MemoryCacheBackend
from CALENDAR.provider.panels import (
    ArtifactPanelProvider,
    LivePanelProvider,
    PanelProvider,
    create_panel_provider,
    wrap_calendar_provider,
)

__all__ = [
    "ArchitectureViolationError",
    "ArtifactCalendarProvider",
    "ArtifactDiskBackend",
    "ArtifactPanelProvider",
    "CalendarMode",
    "CalendarProvider",
    "FrozenArtifactBundle",
    "LiveCalendarProvider",
    "LivePanelProvider",
    "MemoryCacheBackend",
    "PanelProvider",
    "artifact_purity_guard",
    "create_calendar_provider",
    "create_panel_provider",
    "load_frozen_artifact",
    "resolve_calendar_mode",
    "wrap_calendar_provider",
]
