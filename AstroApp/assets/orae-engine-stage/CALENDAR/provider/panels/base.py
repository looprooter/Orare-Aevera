"""
Phase 18D.1 — Panel provider abstract base.

PanelProvider is the read surface CalendarQueryAPI consumes. It formalizes the
path from indexed truth → panel JSON without changing runtime behavior.

Truth → Projection → Panel Renderer → Panel JSON → UI
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Any

from COSMOLOGY.time.atomic_time import mayan_seconds_since_epoch

from CALENDAR.api.ast_calendar import AstCalendarDate, resolve_ast_calendar_live
from CALENDAR.api.navigation import first_zodiac_window_in_year, zodiac_window_index_at
from CALENDAR.indexer.dynamic.lookup import calendar_solar_year_index_at, graph_lookup_snapshot
from CALENDAR.models.calendar_live import CalendarLiveEngine
from CALENDAR.models.calendar_version import CalendarVersion
from CALENDAR.provider.factory import CalendarMode
from CALENDAR.provider.interface import CalendarProvider
from CALENDAR.state.cache import CalendarCache


class PanelProvider(ABC):
    """
    Panel-facing calendar read operations.

    LivePanelProvider and ArtifactPanelProvider delegate panel materialization to
    existing backends; shared snapshot/navigation logic lives here.
    """

    @property
    @abstractmethod
    def backend(self) -> CalendarProvider:
        """Underlying Phase 13 calendar provider (live or artifact disk)."""

    @property
    def version(self) -> CalendarVersion:
        return self.backend.version

    @property
    def source_kind(self) -> str:
        return self.backend.source_kind

    @property
    def mode(self) -> CalendarMode:
        return "artifact" if self.source_kind == "artifact" else "live"

    @property
    def cache(self) -> CalendarCache:
        return self.backend.cache

    @property
    def registry(self):
        reg = self.cache.dynamic_registry
        assert reg is not None
        return reg

    @property
    def calendar_registry(self):
        reg = self.cache.calendar_registry
        assert reg is not None
        return reg

    def live_engine(self) -> CalendarLiveEngine:
        """Engine for temporal_state_at — live uses shared instance; artifact uses default."""
        return CalendarLiveEngine()

    @abstractmethod
    def get_month_panel(self, zodiac_window_index: int) -> dict[str, Any]:
        """Month panel JSON for one zodiac window."""

    def ast_calendar_at(self, mayan_atomic_s: float) -> AstCalendarDate | None:
        """Aevaran calendar day/month/year at a Mayan Atomic instant."""
        return resolve_ast_calendar_live(self.cache, mayan_atomic_s)

    def version_metadata(self) -> dict[str, Any]:
        return self.backend.version_metadata()

    def now_mayan_atomic_s(self) -> float:
        return mayan_seconds_since_epoch(datetime.now(timezone.utc))

    def calendar_snapshot(self, mayan_atomic_s: float) -> dict[str, Any]:
        cache = self.cache
        dynamic = cache.dynamic_registry
        calendar = cache.calendar_registry
        assert dynamic is not None
        assert calendar is not None
        state = self.live_engine().temporal_state_at(cache, mayan_atomic_s)
        lookup = graph_lookup_snapshot(
            dynamic,
            cache.event_graphs,
            mayan_atomic_s,
            calendar_registry=calendar,
        )
        zw_index = zodiac_window_index_at(dynamic, mayan_atomic_s)
        return {
            "mayan_atomic_s": mayan_atomic_s,
            "temporal_state": state.to_dict(),
            "lookup": lookup,
            "zodiac_window_index": zw_index,
            "calendar_solar_year_index": lookup["calendar_solar_year_index"],
        }

    def month_panel_at(self, mayan_atomic_s: float) -> dict[str, Any]:
        dynamic = self.registry
        idx = zodiac_window_index_at(dynamic, mayan_atomic_s)
        if idx is None:
            raise ValueError(f"No zodiac window at t={mayan_atomic_s}")
        panel = self.get_month_panel(idx)
        panel["mayan_atomic_s"] = mayan_atomic_s
        return panel

    def registry_summary(self) -> dict[str, Any]:
        dynamic = self.registry
        calendar = self.calendar_registry
        windows = []
        for i, w in enumerate(dynamic.zodiac_windows):
            mid = (w.start.mayan_atomic_s + w.end.mayan_atomic_s) * 0.5
            windows.append(
                {
                    "zodiac_window_index": i,
                    "cycle_index": w.cycle_index,
                    "sign": w.sign,
                    "start_mayan_atomic_s": w.start.mayan_atomic_s,
                    "end_mayan_atomic_s": w.end.mayan_atomic_s,
                    "calendar_solar_year_index": calendar_solar_year_index_at(
                        dynamic,
                        mid,
                        calendar_registry=calendar,
                    ),
                }
            )
        epoch = calendar.epoch_segment
        summary = {
            "mode": self.mode,
            "provider": self.source_kind,
            "calendar_model_id": dynamic.calendar_model_id,
            "cosmology_version": dynamic.cosmology_version,
            "calendar_spec_id": calendar.calendar_spec_id,
            "epoch_segment": (
                {
                    "start_mayan_atomic_s": epoch.start_mayan_atomic_s,
                    "end_mayan_atomic_s": epoch.end_mayan_atomic_s,
                }
                if epoch
                else None
            ),
            "solar_year_count": len(dynamic.solar_years),
            "zodiac_window_count": len(dynamic.zodiac_windows),
            "lunar_month_count": len(dynamic.lunar_months),
            "calendar_day_count": len(calendar.calendar_days),
            "zodiac_windows": windows,
            **self.version_metadata(),
        }
        return summary

    def resolve_now(self) -> dict[str, Any]:
        t = self.now_mayan_atomic_s()
        snap = self.calendar_snapshot(t)
        zw_index = snap["zodiac_window_index"]
        panel = self.get_month_panel(zw_index) if zw_index is not None else None
        return {
            "mayan_atomic_s": t,
            "zodiac_window_index": zw_index,
            "calendar_solar_year_index": snap["calendar_solar_year_index"],
            "snapshot": snap,
            "month_panel": panel,
        }

    def navigate_month(self, zodiac_window_index: int, direction: int) -> dict[str, Any]:
        count = len(self.registry.zodiac_windows)
        target = max(0, min(count - 1, zodiac_window_index + direction))
        panel = self.get_month_panel(target)
        mid = (
            panel["window"]["start_mayan_atomic_s"]
            + panel["window"]["end_mayan_atomic_s"]
        ) * 0.5
        return {
            "zodiac_window_index": target,
            "mayan_atomic_s": mid,
            "month_panel": panel,
        }

    def navigate_year(self, zodiac_window_index: int, direction: int) -> dict[str, Any]:
        dynamic = self.registry
        calendar = self.calendar_registry
        window = dynamic.zodiac_windows[zodiac_window_index]
        mid = (window.start.mayan_atomic_s + window.end.mayan_atomic_s) * 0.5
        year = calendar_solar_year_index_at(
            dynamic,
            mid,
            calendar_registry=calendar,
        )
        if year is None:
            return self.navigate_month(zodiac_window_index, 0)
        target_year = year + direction
        if target_year < 0:
            target_idx = 0
        else:
            found = first_zodiac_window_in_year(dynamic, calendar, target_year)
            target_idx = found if found is not None else zodiac_window_index
        panel = self.get_month_panel(target_idx)
        t_mid = (
            panel["window"]["start_mayan_atomic_s"]
            + panel["window"]["end_mayan_atomic_s"]
        ) * 0.5
        return {
            "zodiac_window_index": target_idx,
            "calendar_solar_year_index": target_year,
            "mayan_atomic_s": t_mid,
            "month_panel": panel,
        }
