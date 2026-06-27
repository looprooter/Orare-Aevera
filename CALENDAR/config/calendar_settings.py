"""
Phase 15.5 — unified calendar configuration authority.

Edit SETTINGS in this file to control development mode and engine lineage (X/Y/Z).
Release selection (current event graph, current promoted artifact) remains registry-controlled.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

CalendarModeSetting = Literal["live", "artifact"]


@dataclass(frozen=True)
class CalendarSettings:
    """
    User-controlled engine lineage and runtime mode.

    X = cosmology_version       → cosmology_vX
    Y = event_resolver_version  → event_resolver_vY (event graph axis)
    Z = calendar_engine_version → calendar_engine_vZ

    Derived lineage ids (not releases):
      event_graph_vX-Y
      calendar_vX-Y-Z
    """

    mode: CalendarModeSetting

    cosmology_version: str
    event_resolver_version: str
    calendar_engine_version: str

    def __post_init__(self) -> None:
        normalized = self.mode.strip().lower()
        if normalized not in ("live", "artifact"):
            raise ValueError(
                f"CalendarSettings.mode must be 'live' or 'artifact', got {self.mode!r}"
            )
        object.__setattr__(self, "mode", normalized)  # type: ignore[arg-type]

    @property
    def event_graph_lineage_id(self) -> str:
        return f"event_graph_v{self.cosmology_version}-{self.event_resolver_version}"

    @property
    def calendar_lineage_id(self) -> str:
        return (
            f"calendar_v{self.cosmology_version}-"
            f"{self.event_resolver_version}-"
            f"{self.calendar_engine_version}"
        )

    @property
    def cosmology_engine_id(self) -> str:
        return f"cosmology_v{self.cosmology_version}"

    def calendar_version(self):
        from CALENDAR.models.calendar_version import CalendarVersion

        return CalendarVersion(
            cosmology=self.cosmology_version,
            event_graph=f"{self.cosmology_version}-{self.event_resolver_version}",
            calendar=self.calendar_engine_version,
        )


SETTINGS = CalendarSettings(
    mode="artifact",
    cosmology_version="1",
    event_resolver_version="1",
    calendar_engine_version="1",
)
