"""Static cycle types — angular topology only, no timestamps."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Callable


class CycleKind(str, Enum):
    SOLAR_ZODIAC = "solar_zodiac"
    LUNAR_PHASE = "lunar_phase"
    SEASONAL = "seasonal"
    RETROGRADE = "retrograde"  # legacy value — prefer PLANETARY_RETROGRADE
    PLANETARY_RETROGRADE = "planetary_retrograde"
    EARTH_ORBITAL_DISTANCE = "earth_orbital_distance"
    LUNAR_DISTANCE = "lunar_distance"
    PLANETARY_ASPECT = "planetary_aspect"
    SOLAR_ACTIVITY = "solar_activity"


@dataclass(frozen=True)
class StaticBoundary:
    """One angle partition edge used to define an event trigger."""

    boundary_id: str
    label: str
    target_angle_deg: float


@dataclass(frozen=True)
class StaticCycle:
    """Static cycle definition — geometry/topology only, not a timeline."""

    cycle_id: str
    kind: CycleKind
    description: str
    boundaries: tuple[StaticBoundary, ...]
    body: str | None = None
    body_a: str | None = None
    body_b: str | None = None


ResidualFn = Callable[[float], float]
