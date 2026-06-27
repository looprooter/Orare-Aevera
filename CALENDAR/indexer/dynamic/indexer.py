"""Astronomical cycle indexing only — no calendar structure assignment."""

from __future__ import annotations

from CALENDAR.events.cycles.solar_zodiac import SIGN_NAMES
from CALENDAR.indexer.dynamic.instances import (
    DynamicCycleRegistry,
    EventInterval,
    LunarCycleInstance,
    OrbitalExtremeInstance,
    PlanetaryAspectInstance,
    RetrogradeWindowInstance,
    SolarYearInstance,
    ZodiacWindowInstance,
)
from CALENDAR.indexer.dynamic.layer_grouping import (
    build_event_layers,
    build_orbital_extremes,
    build_planetary_aspects,
    build_retrograde_windows,
)
from CALENDAR.events.resolver.event_definition import BoundaryEvent


def partition_events(
    events: tuple[BoundaryEvent, ...],
    *,
    cycle_id: str,
) -> tuple[EventInterval, ...]:
    if len(events) < 2:
        return ()
    ordered = tuple(sorted(events, key=lambda e: e.mayan_atomic_s))
    return tuple(
        EventInterval(
            cycle_id=cycle_id,
            start=ordered[i],
            end=ordered[i + 1],
            index=i,
        )
        for i in range(len(ordered) - 1)
    )


def build_lunar_months(
    phase_events: tuple[BoundaryEvent, ...],
) -> tuple[LunarCycleInstance, ...]:
    new_moons = tuple(
        sorted(
            (e for e in phase_events if e.boundary_id == "new_moon"),
            key=lambda e: e.mayan_atomic_s,
        )
    )
    months: list[LunarCycleInstance] = []
    for i in range(len(new_moons) - 1):
        t0, t1 = new_moons[i].mayan_atomic_s, new_moons[i + 1].mayan_atomic_s
        month_events = tuple(
            sorted(
                (e for e in phase_events if t0 <= e.mayan_atomic_s < t1),
                key=lambda e: e.mayan_atomic_s,
            )
        )
        months.append(
            LunarCycleInstance(
                cycle_index=i,
                events=month_events,
                start_mayan_atomic_s=t0,
                end_mayan_atomic_s=t1,
            )
        )
    return tuple(months)


def build_solar_years(
    seasonal_events: tuple[BoundaryEvent, ...],
) -> tuple[SolarYearInstance, ...]:
    equinoxes = tuple(
        sorted(
            (e for e in seasonal_events if e.boundary_id == "vernal_equinox"),
            key=lambda e: e.mayan_atomic_s,
        )
    )
    return tuple(
        SolarYearInstance(
            cycle_index=i,
            start=equinoxes[i],
            end=equinoxes[i + 1],
        )
        for i in range(len(equinoxes) - 1)
    )


def build_zodiac_windows(
    zodiac_events: tuple[BoundaryEvent, ...],
) -> tuple[ZodiacWindowInstance, ...]:
    ordered = tuple(sorted(zodiac_events, key=lambda e: e.mayan_atomic_s))
    if len(ordered) < 2:
        return ()
    windows: list[ZodiacWindowInstance] = []
    for i in range(len(ordered) - 1):
        start = ordered[i]
        sign = start.boundary_id.replace("_ingress", "")
        windows.append(
            ZodiacWindowInstance(
                cycle_index=i,
                sign=sign,
                start=start,
                end=ordered[i + 1],
            )
        )
    return tuple(windows)


def phase_label_at(
    phase_events: tuple[BoundaryEvent, ...],
    mayan_atomic_s: float,
) -> str | None:
    prior = [e for e in phase_events if e.mayan_atomic_s <= mayan_atomic_s]
    if not prior:
        return None
    return max(prior, key=lambda e: e.mayan_atomic_s).metadata.get("label")


def season_label_at(
    seasonal_events: tuple[BoundaryEvent, ...],
    mayan_atomic_s: float,
) -> str | None:
    prior = [e for e in seasonal_events if e.mayan_atomic_s <= mayan_atomic_s]
    if not prior:
        return None
    return max(prior, key=lambda e: e.mayan_atomic_s).metadata.get("label")


def solar_year_index_at(
    years: tuple[SolarYearInstance, ...],
    mayan_atomic_s: float,
) -> int | None:
    for y in years:
        if y.start.mayan_atomic_s <= mayan_atomic_s < y.end.mayan_atomic_s:
            return y.cycle_index
    return None


class DynamicCycleIndexer:
    """Assign astronomical indices from EVENT_GRAPHS — no calendar structure."""

    def index(
        self,
        event_graphs: dict[str, tuple[BoundaryEvent, ...]],
        *,
        cosmology_version: str = "cosmology_v1",
        calendar_model_id: str = "calendar_v1.0",
    ) -> DynamicCycleRegistry:
        intervals: dict[str, tuple[EventInterval, ...]] = {}
        for cycle_id, events in event_graphs.items():
            if events:
                intervals[cycle_id] = partition_events(events, cycle_id=cycle_id)

        lunar = event_graphs.get("lunar_phase", ())
        seasonal = event_graphs.get("seasonal", ())
        zodiac = event_graphs.get("solar_zodiac", ())

        return DynamicCycleRegistry(
            cosmology_version=cosmology_version,
            calendar_model_id=calendar_model_id,
            lunar_months=build_lunar_months(lunar) if lunar else (),
            solar_years=build_solar_years(seasonal) if seasonal else (),
            zodiac_windows=build_zodiac_windows(zodiac) if zodiac else (),
            intervals=intervals,
            metadata={"indexer": "dynamic_cycle_indexer_v3_astronomical", "sign_names": SIGN_NAMES},
            planetary_aspects=build_planetary_aspects(event_graphs),
            orbital_extremes=build_orbital_extremes(event_graphs),
            retrograde_windows=build_retrograde_windows(event_graphs),
            event_layers=build_event_layers(event_graphs),
        )
