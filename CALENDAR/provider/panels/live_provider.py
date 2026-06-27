"""
Phase 18D.1 — live panel provider.

Developer runtime path:

  CalendarQueryAPI → LivePanelProvider → MemoryCacheBackend
    → CalendarLiveEngine → SWAS compile → build_month_panel → panel JSON

Extraction only — delegates to existing live backend without logic changes.
"""

from __future__ import annotations

from typing import Any

from CALENDAR.models.calendar_live import CalendarLiveEngine
from CALENDAR.models.calendar_version import CalendarVersion
from CALENDAR.provider.memory_cache import MemoryCacheBackend
from CALENDAR.provider.panels.base import PanelProvider


class LivePanelProvider(PanelProvider):
    """Panel provider backed by the live memory cache pipeline."""

    def __init__(
        self,
        backend: MemoryCacheBackend | None = None,
        *,
        engine: CalendarLiveEngine | None = None,
        version: CalendarVersion | None = None,
    ) -> None:
        self._backend = backend or MemoryCacheBackend(engine=engine, version=version)

    @property
    def backend(self) -> MemoryCacheBackend:
        return self._backend

    def live_engine(self) -> CalendarLiveEngine:
        return self._backend.live_engine

    def get_month_panel(self, zodiac_window_index: int) -> dict[str, Any]:
        return self._backend.get_month_panel(zodiac_window_index)
