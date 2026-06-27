"""Registry of all static cycle definitions (single source of boundary topology)."""

from __future__ import annotations

from CALENDAR.events.cycles.definitions import StaticCycle
from CALENDAR.events.cycles.earth_orbital import EARTH_ORBITAL_DISTANCE_CYCLE
from CALENDAR.events.cycles.lunar_distance import LUNAR_DISTANCE_CYCLE
from CALENDAR.events.cycles.lunar_phase import LUNAR_PHASE_CYCLE
from CALENDAR.events.cycles.planetary_aspect import PLANETARY_ASPECT_CYCLES
from CALENDAR.events.cycles.retrograde import RETROGRADE_CYCLES
from CALENDAR.events.cycles.seasonal import SEASONAL_CYCLE
from CALENDAR.events.cycles.solar_activity import SOLAR_ACTIVITY_CYCLE
from CALENDAR.events.cycles.solar_zodiac import SOLAR_ZODIAC_CYCLE

STATIC_CYCLES: dict[str, StaticCycle] = {
    LUNAR_PHASE_CYCLE.cycle_id: LUNAR_PHASE_CYCLE,
    SEASONAL_CYCLE.cycle_id: SEASONAL_CYCLE,
    SOLAR_ZODIAC_CYCLE.cycle_id: SOLAR_ZODIAC_CYCLE,
    EARTH_ORBITAL_DISTANCE_CYCLE.cycle_id: EARTH_ORBITAL_DISTANCE_CYCLE,
    LUNAR_DISTANCE_CYCLE.cycle_id: LUNAR_DISTANCE_CYCLE,
    SOLAR_ACTIVITY_CYCLE.cycle_id: SOLAR_ACTIVITY_CYCLE,
}

for _rc in RETROGRADE_CYCLES:
    STATIC_CYCLES[_rc.cycle_id] = _rc

for _ac in PLANETARY_ASPECT_CYCLES:
    STATIC_CYCLES[_ac.cycle_id] = _ac


def get_static_cycle(cycle_id: str) -> StaticCycle:
    if cycle_id not in STATIC_CYCLES:
        raise KeyError(f"Unknown static cycle: {cycle_id}")
    return STATIC_CYCLES[cycle_id]


def all_cycle_ids() -> tuple[str, ...]:
    return tuple(STATIC_CYCLES.keys())


def cycles_by_kind(kind) -> tuple[StaticCycle, ...]:
    from CALENDAR.events.cycles.definitions import CycleKind

    if isinstance(kind, str):
        kind = CycleKind(kind)
    return tuple(c for c in STATIC_CYCLES.values() if c.kind == kind)
