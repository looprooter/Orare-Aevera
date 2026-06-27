"""
Phase 18D.1 / 18D.3 — artifact panel provider.

Artifact runtime path (compute-free):

  CalendarQueryAPI → ArtifactPanelProvider → ArtifactDiskBackend
    → load_frozen_artifact → registry.json + temporal_index.json + month_panels/*.json
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from CALENDAR.api.ast_calendar import AstCalendarDate, resolve_ast_calendar_frozen
from CALENDAR.models.calendar_version import CalendarVersion
from CALENDAR.provider.artifact_disk import ArtifactDiskBackend
from CALENDAR.provider.artifact_loader import (
    frozen_calendar_snapshot,
    frozen_first_zodiac_window_in_year,
    frozen_zodiac_window_index_at,
)
from CALENDAR.provider.artifact_purity import ArchitectureViolationError, assert_artifact_compute_free
from CALENDAR.provider.panels.base import PanelProvider
from CALENDAR.state.cache import CalendarCache


class ArtifactPanelProvider(PanelProvider):
    """Read-only panel provider backed by a frozen calendar artifact bundle."""

    def __init__(
        self,
        backend: ArtifactDiskBackend | None = None,
        *,
        version: CalendarVersion | None = None,
        artifact_id: str | None = None,
        use_current: bool = False,
        artifacts_base: Path | None = None,
    ) -> None:
        if backend is not None:
            self._backend = backend
        else:
            self._backend = ArtifactDiskBackend(
                version=version,
                artifact_id=artifact_id,
                use_current=use_current,
                artifacts_base=artifacts_base,
            )

    @property
    def backend(self) -> ArtifactDiskBackend:
        return self._backend

    @property
    def cache(self) -> CalendarCache:
        assert_artifact_compute_free("ArtifactPanelProvider.cache")
        raise ArchitectureViolationError(
            "Artifact mode is compute-free — cache access is forbidden"
        )

    def live_engine(self):
        assert_artifact_compute_free("ArtifactPanelProvider.live_engine")
        raise ArchitectureViolationError(
            "Artifact mode is compute-free — CalendarLiveEngine is forbidden"
        )

    @property
    def registry(self):
        assert_artifact_compute_free("ArtifactPanelProvider.registry")
        raise ArchitectureViolationError(
            "Artifact mode is compute-free — dynamic registry access is forbidden"
        )

    @property
    def calendar_registry(self):
        assert_artifact_compute_free("ArtifactPanelProvider.calendar_registry")
        raise ArchitectureViolationError(
            "Artifact mode is compute-free — calendar registry access is forbidden"
        )

    def get_month_panel(self, zodiac_window_index: int) -> dict[str, Any]:
        return self._backend.get_month_panel(zodiac_window_index)

    def ast_calendar_at(self, mayan_atomic_s: float) -> AstCalendarDate | None:
        return resolve_ast_calendar_frozen(self._backend.frozen_bundle, mayan_atomic_s)

    def registry_summary(self) -> dict[str, Any]:
        summary = {
            "mode": "artifact",
            "provider": self.source_kind,
            **self._backend.frozen_bundle.registry,
            **self.version_metadata(),
        }
        return summary

    def calendar_snapshot(self, mayan_atomic_s: float) -> dict[str, Any]:
        return frozen_calendar_snapshot(self._backend.frozen_bundle, mayan_atomic_s)

    def month_panel_at(self, mayan_atomic_s: float) -> dict[str, Any]:
        idx = frozen_zodiac_window_index_at(self._backend.frozen_bundle, mayan_atomic_s)
        if idx is None:
            raise ValueError(f"No zodiac window at t={mayan_atomic_s}")
        panel = self.get_month_panel(idx)
        panel = dict(panel)
        panel["mayan_atomic_s"] = mayan_atomic_s
        return panel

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
        count = self._backend.frozen_bundle.zodiac_window_count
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
        bundle = self._backend.frozen_bundle
        windows = bundle.temporal_index["zodiac_window_map"]
        window = windows[zodiac_window_index]
        mid = (window["start_mayan_atomic_s"] + window["end_mayan_atomic_s"]) * 0.5
        snap = frozen_calendar_snapshot(bundle, mid)
        year = snap["calendar_solar_year_index"]
        if year is None:
            return self.navigate_month(zodiac_window_index, 0)
        target_year = year + direction
        if target_year < 0:
            target_idx = 0
        else:
            found = frozen_first_zodiac_window_in_year(bundle, target_year)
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
