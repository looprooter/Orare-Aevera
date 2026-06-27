"""Optional event_layer derived from CycleKind — schema metadata only."""

from __future__ import annotations

from CALENDAR.events.cycles.definitions import CycleKind

EventLayer = str

PRIMARY_ORBITAL = "PRIMARY_ORBITAL"
LUNAR = "LUNAR"
PLANETARY_RELATION = "PLANETARY_RELATION"
EXTREME_VALUE = "EXTREME_VALUE"
LONG_CYCLE = "LONG_CYCLE"

EVENT_LAYER_BY_KIND: dict[CycleKind, EventLayer] = {
    CycleKind.SOLAR_ZODIAC: PRIMARY_ORBITAL,
    CycleKind.SEASONAL: PRIMARY_ORBITAL,
    CycleKind.LUNAR_PHASE: LUNAR,
    CycleKind.PLANETARY_ASPECT: PLANETARY_RELATION,
    CycleKind.RETROGRADE: PLANETARY_RELATION,
    CycleKind.PLANETARY_RETROGRADE: PLANETARY_RELATION,
    CycleKind.EARTH_ORBITAL_DISTANCE: EXTREME_VALUE,
    CycleKind.LUNAR_DISTANCE: EXTREME_VALUE,
    CycleKind.SOLAR_ACTIVITY: LONG_CYCLE,
}


def event_layer_for_kind(kind: CycleKind) -> EventLayer:
    return EVENT_LAYER_BY_KIND[kind]
