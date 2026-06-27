"""Static cycle definitions — angular topology only."""

from CALENDAR.events.cycles.definitions import CycleKind, StaticBoundary, StaticCycle
from CALENDAR.events.cycles.event_layers import event_layer_for_kind
from CALENDAR.events.cycles.registry import STATIC_CYCLES, all_cycle_ids, get_static_cycle
from CALENDAR.events.cycles.residual_taxonomy import ResidualTaxonomy, residual_taxonomy
from CALENDAR.events.cycles.solar_zodiac import SIGN_NAMES, SOLAR_ZODIAC_CYCLE

__all__ = [
    "CycleKind",
    "StaticBoundary",
    "StaticCycle",
    "STATIC_CYCLES",
    "SIGN_NAMES",
    "SOLAR_ZODIAC_CYCLE",
    "ResidualTaxonomy",
    "all_cycle_ids",
    "event_layer_for_kind",
    "get_static_cycle",
    "residual_taxonomy",
]
