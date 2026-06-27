"""
Phase 13 — live calendar provider (memory-backed compiled cache).
"""

from __future__ import annotations

from typing import Any

from CALENDAR.api.month_panel import build_month_panel
from CALENDAR.models.calendar_live import CalendarLiveEngine
from CALENDAR.models.calendar_version import CalendarVersion
from CALENDAR.state.cache import CalendarCache
from CALENDAR.state.compiled_cache import get_compiled_cache


class MemoryCacheBackend:
    """
    Live engine with SWAS compiled once per cache key (Phase 12 compiled_cache).

    Layer 2 (SWAS) runs at first month-panel request, then is memoized.
  """

    source_kind = "live"

    def __init__(
        self,
        *,
        engine: CalendarLiveEngine | None = None,
        version: CalendarVersion | None = None,
    ) -> None:
        self._engine = engine or CalendarLiveEngine()
        self._version = version or CalendarVersion.default()
        self._cache: CalendarCache | None = None

    @property
    def version(self) -> CalendarVersion:
        return self._version

    @property
    def cache(self) -> CalendarCache:
        if self._cache is None:
            self._cache = self._engine.load_cache_from_graphs()
        return self._cache

    @property
    def live_engine(self) -> CalendarLiveEngine:
        return self._engine

    def get_month_panel(self, zodiac_window_index: int) -> dict[str, Any]:
        cache = self.cache
        dynamic = cache.dynamic_registry
        calendar = cache.calendar_registry
        assert dynamic is not None
        assert calendar is not None
        compiled = get_compiled_cache(cache)
        return build_month_panel(
            dynamic,
            calendar,
            cache.event_graphs,
            zodiac_window_index,
            swas_model=compiled.swas_model,
            panel_projection=compiled.panel_projection,
            ecl_model=compiled.ecl_model,
            zodiac_window_indices=compiled.zodiac_window_indices,
        )

    def version_metadata(self) -> dict[str, Any]:
        cache = self.cache
        meta: dict[str, Any] = {
            "source_kind": self.source_kind,
            **self._version.to_dict(),
        }
        if cache.compiled is not None:
            meta["compiled_cache_key"] = cache.compiled.cache_key
        return meta


LiveCalendarProvider = MemoryCacheBackend
