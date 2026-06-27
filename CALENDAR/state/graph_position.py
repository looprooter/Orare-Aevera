"""Graph-authoritative TemporalPosition construction."""

from __future__ import annotations

from CALENDAR.state.cache import CalendarCache
from CALENDAR.state.temporal_state import TemporalPosition
from CALENDAR.indexer.dynamic.lookup import graph_lookup_snapshot


def temporal_position_from_cache(
    cache: CalendarCache,
    mayan_atomic_s: float,
) -> TemporalPosition:
    """
    Build calendar position from EVENT_GRAPHS + registry only.

    No COSMOLOGY. No EVENT_RESOLVER.
    """
    assert cache.dynamic_registry is not None
    snap = graph_lookup_snapshot(
        cache.dynamic_registry,
        cache.event_graphs,
        mayan_atomic_s,
        calendar_registry=cache.calendar_registry,
    )
    return TemporalPosition(
        mayan_atomic_s=mayan_atomic_s,
        calendar_model_id=cache.calendar_model_id,
        cosmology_version=cache.cosmology_version,
        active_solar_sign=snap["zodiac_sign"],
        active_season=snap["season_label"],
        lunar_phase_label=snap["lunar_phase_label"],
        metadata={
            "calendar_solar_year_index": snap["calendar_solar_year_index"],
            "in_epoch_segment": snap["in_epoch_segment"],
            "solar_year_cycle_index": snap["solar_year_cycle_index"],
            "lunar_month_index": snap["lunar_month_index"],
            "zodiac_window_index": snap["zodiac_window_index"],
        },
    )
