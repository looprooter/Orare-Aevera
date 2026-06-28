"""Dynamic cycle instance records — astronomical labeling only."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from CALENDAR.events.resolver.event_definition import BoundaryEvent


@dataclass(frozen=True)
class EventInterval:
    """Half-open interval [start, end) between consecutive boundary events."""

    cycle_id: str
    start: BoundaryEvent
    end: BoundaryEvent
    index: int

    @property
    def duration_mayan_atomic_s(self) -> float:
        return self.end.mayan_atomic_s - self.start.mayan_atomic_s

    def to_dict(self) -> dict[str, Any]:
        return {
            "cycle_id": self.cycle_id,
            "index": self.index,
            "start_mayan_atomic_s": self.start.mayan_atomic_s,
            "end_mayan_atomic_s": self.end.mayan_atomic_s,
            "start_boundary_id": self.start.boundary_id,
            "end_boundary_id": self.end.boundary_id,
            "duration_mayan_atomic_s": self.duration_mayan_atomic_s,
        }


@dataclass(frozen=True)
class LunarCycleInstance:
    cycle_index: int
    events: tuple[BoundaryEvent, ...]
    start_mayan_atomic_s: float
    end_mayan_atomic_s: float

    @property
    def duration_mayan_atomic_s(self) -> float:
        return self.end_mayan_atomic_s - self.start_mayan_atomic_s


@dataclass(frozen=True)
class SolarYearInstance:
    """Vernal equinox → vernal equinox."""

    cycle_index: int
    start: BoundaryEvent
    end: BoundaryEvent

    @property
    def duration_mayan_atomic_s(self) -> float:
        return self.end.mayan_atomic_s - self.start.mayan_atomic_s


@dataclass(frozen=True)
class ZodiacWindowInstance:
    cycle_index: int
    sign: str
    start: BoundaryEvent
    end: BoundaryEvent

    @property
    def duration_mayan_atomic_s(self) -> float:
        return self.end.mayan_atomic_s - self.start.mayan_atomic_s


@dataclass(frozen=True)
class PlanetaryAspectInstance:
    body_a: str
    body_b: str
    aspect_type: str
    start_mayan_atomic_s: float
    end_mayan_atomic_s: float
    peak_mayan_atomic_s: float
    cycle_id: str
    peak_event: BoundaryEvent


@dataclass(frozen=True)
class OrbitalExtremeInstance:
    body: str
    extreme_type: str
    t: float
    event: BoundaryEvent


@dataclass(frozen=True)
class RetrogradeWindowInstance:
    body: str
    start: float
    end: float
    start_event: BoundaryEvent
    end_event: BoundaryEvent


@dataclass(frozen=True)
class DynamicCycleRegistry:
    cosmology_version: str
    calendar_model_id: str
    lunar_months: tuple[LunarCycleInstance, ...]
    solar_years: tuple[SolarYearInstance, ...]
    zodiac_windows: tuple[ZodiacWindowInstance, ...]
    intervals: dict[str, tuple[EventInterval, ...]]
    metadata: dict[str, Any]
    planetary_aspects: tuple[PlanetaryAspectInstance, ...] = ()
    orbital_extremes: tuple[OrbitalExtremeInstance, ...] = ()
    retrograde_windows: tuple[RetrogradeWindowInstance, ...] = ()
    event_layers: dict[str, str] = field(default_factory=dict)
