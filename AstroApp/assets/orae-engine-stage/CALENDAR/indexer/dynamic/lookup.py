"""Graph-backed astronomical lookups — no COSMOLOGY, no EVENT_RESOLVER."""

from __future__ import annotations

from typing import TYPE_CHECKING

from CALENDAR.indexer.dynamic.instances import (
    DynamicCycleRegistry,
    LunarCycleInstance,
    SolarYearInstance,
    ZodiacWindowInstance,
)
from CALENDAR.indexer.dynamic.indexer import phase_label_at, season_label_at
from CALENDAR.events.resolver.event_definition import BoundaryEvent

if TYPE_CHECKING:
    from CALENDAR.indexer.calendar.instances import CalendarRegistry, EpochSegmentInstance


def solar_year_or_epoch_at(
    dynamic_registry: DynamicCycleRegistry,
    mayan_atomic_s: float,
    *,
    calendar_registry: CalendarRegistry | None = None,
) -> EpochSegmentInstance | SolarYearInstance | None:
    if calendar_registry is not None:
        seg = calendar_registry.epoch_segment
        if seg is not None and seg.start_mayan_atomic_s <= mayan_atomic_s < seg.end_mayan_atomic_s:
            return seg
    return solar_year_at(dynamic_registry.solar_years, mayan_atomic_s)
def lunar_month_index_at(
    months: tuple[LunarCycleInstance, ...],
    mayan_atomic_s: float,
) -> int | None:
    for m in months:
        if m.start_mayan_atomic_s <= mayan_atomic_s < m.end_mayan_atomic_s:
            return m.cycle_index
    return None


def zodiac_window_at(
    windows: tuple[ZodiacWindowInstance, ...],
    mayan_atomic_s: float,
) -> ZodiacWindowInstance | None:
    for w in windows:
        if w.start.mayan_atomic_s <= mayan_atomic_s < w.end.mayan_atomic_s:
            return w
    return None


def solar_year_at(
    years: tuple[SolarYearInstance, ...],
    mayan_atomic_s: float,
) -> SolarYearInstance | None:
    for y in years:
        if y.start.mayan_atomic_s <= mayan_atomic_s < y.end.mayan_atomic_s:
            return y
    return None


def calendar_solar_year_index_at(
    dynamic_registry: DynamicCycleRegistry,
    mayan_atomic_s: float,
    *,
    calendar_registry: CalendarRegistry | None = None,
) -> int | None:
    """
    Calendar year index: 0 = Epoch Segment, 1+ = numbered solar years (VE→VE).
    """
    if calendar_registry is not None and calendar_registry.epoch_segment is not None:
        seg = calendar_registry.epoch_segment
        if seg.start_mayan_atomic_s <= mayan_atomic_s < seg.end_mayan_atomic_s:
            return 0
    sy = solar_year_at(dynamic_registry.solar_years, mayan_atomic_s)
    if sy is not None:
        return sy.cycle_index + 1
    return None


def graph_lookup_snapshot(
    dynamic_registry: DynamicCycleRegistry,
    event_graphs: dict[str, tuple[BoundaryEvent, ...]],
    mayan_atomic_s: float,
    *,
    calendar_registry: CalendarRegistry | None = None,
) -> dict:
    """Deterministic graph-backed lookup — no COSMOLOGY, no resolver."""
    lunar = event_graphs.get("lunar_phase", ())
    seasonal = event_graphs.get("seasonal", ())
    zw = zodiac_window_at(dynamic_registry.zodiac_windows, mayan_atomic_s)
    sy = solar_year_at(dynamic_registry.solar_years, mayan_atomic_s)
    in_epoch = False
    if calendar_registry is not None and calendar_registry.epoch_segment is not None:
        seg = calendar_registry.epoch_segment
        in_epoch = seg.start_mayan_atomic_s <= mayan_atomic_s < seg.end_mayan_atomic_s

    return {
        "mayan_atomic_s": mayan_atomic_s,
        "in_epoch_segment": in_epoch,
        "calendar_solar_year_index": calendar_solar_year_index_at(
            dynamic_registry,
            mayan_atomic_s,
            calendar_registry=calendar_registry,
        ),
        "solar_year_cycle_index": sy.cycle_index if sy else None,
        "lunar_month_index": lunar_month_index_at(dynamic_registry.lunar_months, mayan_atomic_s),
        "zodiac_sign": zw.sign if zw else None,
        "zodiac_window_index": zw.cycle_index if zw else None,
        "season_label": season_label_at(seasonal, mayan_atomic_s) if seasonal else None,
        "lunar_phase_label": phase_label_at(lunar, mayan_atomic_s) if lunar else None,
    }
