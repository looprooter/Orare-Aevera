"""CalendarQueryAPI — read-only calendar queries over EVENT_GRAPHS."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from COSMOLOGY.time.atomic_time import mayan_seconds_since_epoch

from CALENDAR.models.calendar_version import CalendarVersion
from CALENDAR.models.versioning import DEFAULT_ARTIFACT_ID
from CALENDAR.provider import CalendarMode, CalendarProvider
from CALENDAR.provider.panels import PanelProvider, create_panel_provider, wrap_calendar_provider
from CALENDAR.state.cache import CalendarCache


class CalendarQueryAPI:
    """
    Graph-authoritative calendar query surface for UI layers.

    Phase 18D.1: delegates panel-facing reads to a PanelProvider (live or artifact).
    Mode selection occurs once at construction — not per consumer.
    """

    def __init__(
        self,
        builder: CalendarLiveEngine | None = None,
        *,
        provider: CalendarProvider | None = None,
        panel_provider: PanelProvider | None = None,
        mode: CalendarMode | None = None,
        artifact_id: str = DEFAULT_ARTIFACT_ID,
        artifacts_base: Path | None = None,
        version: CalendarVersion | None = None,
    ) -> None:
        if panel_provider is not None:
            self._panel_provider = panel_provider
        elif provider is not None:
            self._panel_provider = wrap_calendar_provider(provider)
        else:
            ver = version or CalendarVersion.from_artifact_id(artifact_id)
            self._panel_provider = create_panel_provider(
                mode=mode,
                version=ver,
                engine=builder,
                artifacts_base=artifacts_base,
            )

    @property
    def panel_provider(self) -> PanelProvider:
        return self._panel_provider

    @property
    def provider(self) -> CalendarProvider:
        """Phase 13 CalendarProvider — backward compatible accessor."""
        return self._panel_provider.backend

    @property
    def mode(self) -> CalendarMode:
        return self._panel_provider.mode

    @property
    def version(self) -> CalendarVersion:
        return self._panel_provider.version

    @property
    def cache(self) -> CalendarCache:
        return self._panel_provider.cache

    @property
    def _builder(self) -> CalendarLiveEngine:
        return self._panel_provider.live_engine()

    def _ensure_cache(self) -> CalendarCache:
        return self.cache

    def now_mayan_atomic_s(self) -> float:
        return mayan_seconds_since_epoch(datetime.now(timezone.utc))

    def calendar_snapshot(self, mayan_atomic_s: float) -> dict:
        return self._panel_provider.calendar_snapshot(mayan_atomic_s)

    def month_panel(self, zodiac_window_index: int) -> dict:
        return self._panel_provider.get_month_panel(zodiac_window_index)

    def month_panel_at(self, mayan_atomic_s: float) -> dict:
        return self._panel_provider.month_panel_at(mayan_atomic_s)

    def ast_calendar_at(self, mayan_atomic_s: float) -> dict[str, int] | None:
        """Aevaran AST calendar date at a Mayan Atomic instant (live or artifact)."""
        result = self._panel_provider.ast_calendar_at(mayan_atomic_s)
        return None if result is None else result.to_dict()

    def range_query(
        self,
        t_start: float,
        t_end: float,
        *,
        step_s: float = 86400.0,
        max_points: int = 400,
    ) -> dict:
        if t_end < t_start:
            raise ValueError("t_end must be >= t_start")
        span = t_end - t_start
        step = step_s
        if span / step > max_points:
            step = span / max_points
        snapshots: list[dict] = []
        t = t_start
        while t <= t_end and len(snapshots) < max_points:
            snapshots.append(self.calendar_snapshot(t))
            t += step
        return {
            "t_start": t_start,
            "t_end": t_end,
            "step_s": step,
            "count": len(snapshots),
            "snapshots": snapshots,
        }

    @property
    def registry(self):
        return self._panel_provider.registry

    @property
    def calendar_registry(self):
        return self._panel_provider.calendar_registry

    def registry_summary(self) -> dict:
        return self._panel_provider.registry_summary()

    def resolve_now(self) -> dict:
        return self._panel_provider.resolve_now()

    def navigate_month(self, zodiac_window_index: int, direction: int) -> dict:
        return self._panel_provider.navigate_month(zodiac_window_index, direction)

    def navigate_year(self, zodiac_window_index: int, direction: int) -> dict:
        return self._panel_provider.navigate_year(zodiac_window_index, direction)
