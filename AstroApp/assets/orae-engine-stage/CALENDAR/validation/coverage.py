"""Horizon coverage checks for indexed structures."""

from __future__ import annotations

from CALENDAR.indexer.calendar.instances import CalendarRegistry
from CALENDAR.indexer.calendar.lookup import epoch_segment_at
from CALENDAR.indexer.dynamic.instances import (
    DynamicCycleRegistry,
    EventInterval,
)
from CALENDAR.indexer.dynamic.lookup import (
    calendar_solar_year_index_at,
    solar_year_at,
    solar_year_or_epoch_at,
)
from CALENDAR.events.graphs.horizon import HORIZON_END_MAYAN_ATOMIC_S, HORIZON_START_MAYAN_ATOMIC_S
from CALENDAR.events.resolver.event_definition import BoundaryEvent


class CoverageError(Exception):
    pass


def _assert_partition_no_gaps(
    intervals: tuple[EventInterval, ...],
    *,
    label: str,
) -> None:
    if len(intervals) < 1:
        return
    for i in range(len(intervals) - 1):
        if intervals[i].end.mayan_atomic_s != intervals[i + 1].start.mayan_atomic_s:
            raise CoverageError(
                f"{label} gap/overlap between interval {i} and {i + 1}"
            )


def _assert_span(
    intervals: tuple[EventInterval, ...],
    events: tuple[BoundaryEvent, ...],
    *,
    label: str,
) -> None:
    if not events or not intervals:
        return
    t0 = events[0].mayan_atomic_s
    t1 = events[-1].mayan_atomic_s
    if intervals[0].start.mayan_atomic_s != t0:
        raise CoverageError(f"{label} first interval does not start at first event")
    if intervals[-1].end.mayan_atomic_s != t1:
        raise CoverageError(f"{label} last interval does not end at last event")


def validate_registry_coverage(
    dynamic_registry: DynamicCycleRegistry,
    event_graphs: dict[str, tuple[BoundaryEvent, ...]],
    *,
    calendar_registry: CalendarRegistry | None = None,
) -> None:
    """Verify indexed intervals partition each graph without gaps or overlaps."""
    registry = dynamic_registry
    for cycle_id, events in event_graphs.items():
        if not events:
            continue
        ivs = registry.intervals.get(cycle_id, ())
        _assert_partition_no_gaps(ivs, label=cycle_id)
        _assert_span(ivs, events, label=cycle_id)

    lunar = event_graphs.get("lunar_phase", ())
    if lunar and registry.lunar_months:
        nm = [e for e in lunar if e.boundary_id == "new_moon"]
        if len(nm) >= 2:
            if registry.lunar_months[0].start_mayan_atomic_s != nm[0].mayan_atomic_s:
                raise CoverageError("lunar months do not start at first new moon")
            if registry.lunar_months[-1].end_mayan_atomic_s != nm[-1].mayan_atomic_s:
                raise CoverageError("lunar months do not end at last new moon")
        for i in range(len(registry.lunar_months) - 1):
            if (
                registry.lunar_months[i].end_mayan_atomic_s
                != registry.lunar_months[i + 1].start_mayan_atomic_s
            ):
                raise CoverageError("lunar month gap/overlap")

    seasonal = event_graphs.get("seasonal", ())
    ve: list[BoundaryEvent] = []
    if seasonal:
        ve = [e for e in seasonal if e.boundary_id == "vernal_equinox"]
    if seasonal and registry.solar_years:
        if len(ve) >= 2:
            if registry.solar_years[0].start.mayan_atomic_s != ve[0].mayan_atomic_s:
                raise CoverageError("solar years do not start at first VE")
            if registry.solar_years[-1].end.mayan_atomic_s != ve[-1].mayan_atomic_s:
                raise CoverageError("solar years do not end at last VE")

    if calendar_registry is not None and calendar_registry.epoch_segment is not None:
        seg = calendar_registry.epoch_segment
        if seg.start_mayan_atomic_s != HORIZON_START_MAYAN_ATOMIC_S:
            raise CoverageError("epoch segment must start at Mayan Epoch (t=0)")
        if not ve:
            raise CoverageError("epoch segment requires vernal equinox events")
        if seg.end.mayan_atomic_s != ve[0].mayan_atomic_s:
            raise CoverageError("epoch segment must end at first vernal equinox")
        if seg.end_mayan_atomic_s != ve[0].mayan_atomic_s:
            raise CoverageError("epoch segment end timestamp mismatch")

    zodiac = event_graphs.get("solar_zodiac", ())
    if zodiac and registry.zodiac_windows:
        if registry.zodiac_windows[0].start.mayan_atomic_s != zodiac[0].mayan_atomic_s:
            raise CoverageError("zodiac windows do not start at first ingress")
        if registry.zodiac_windows[-1].end.mayan_atomic_s != zodiac[-1].mayan_atomic_s:
            raise CoverageError("zodiac windows do not end at last ingress")
        for i in range(len(registry.zodiac_windows) - 1):
            if (
                registry.zodiac_windows[i].end.mayan_atomic_s
                != registry.zodiac_windows[i + 1].start.mayan_atomic_s
            ):
                raise CoverageError("zodiac window gap/overlap")


def validate_solar_year_coverage(
    dynamic_registry: DynamicCycleRegistry,
    *,
    calendar_registry: CalendarRegistry | None = None,
    t_start: float = HORIZON_START_MAYAN_ATOMIC_S,
    t_end: float = HORIZON_END_MAYAN_ATOMIC_S,
    sample_count: int = 200,
) -> None:
    """
    Sample horizon: every t must resolve to epoch segment or solar year within indexed span.
    """
    epoch = calendar_registry.epoch_segment if calendar_registry else None
    if epoch is None and not dynamic_registry.solar_years:
        return
    indexed_end = t_end
    if dynamic_registry.solar_years:
        indexed_end = min(indexed_end, dynamic_registry.solar_years[-1].end.mayan_atomic_s)
    elif epoch:
        indexed_end = min(indexed_end, epoch.end_mayan_atomic_s)

    step = (indexed_end - t_start) / sample_count if indexed_end > t_start else 0.0
    for i in range(sample_count):
        t = t_start + step * (i + 0.5)
        if t >= indexed_end:
            break
        if solar_year_or_epoch_at(dynamic_registry, t, calendar_registry=calendar_registry) is None:
            raise CoverageError(f"No epoch/solar year at t={t}")
        if calendar_solar_year_index_at(
            dynamic_registry,
            t,
            calendar_registry=calendar_registry,
        ) is None:
            raise CoverageError(f"No calendar solar year index at t={t}")


def collect_registry_event_timestamps(
    dynamic_registry: DynamicCycleRegistry,
    *,
    calendar_registry: CalendarRegistry | None = None,
) -> set[float]:
    times: set[float] = set()
    if calendar_registry is not None and calendar_registry.epoch_segment is not None:
        times.add(calendar_registry.epoch_segment.start_mayan_atomic_s)
        times.add(calendar_registry.epoch_segment.end_mayan_atomic_s)
    registry = dynamic_registry
    for ivs in registry.intervals.values():
        for iv in ivs:
            times.add(iv.start.mayan_atomic_s)
            times.add(iv.end.mayan_atomic_s)
    for m in registry.lunar_months:
        for e in m.events:
            times.add(e.mayan_atomic_s)
    for y in registry.solar_years:
        times.add(y.start.mayan_atomic_s)
        times.add(y.end.mayan_atomic_s)
    for w in registry.zodiac_windows:
        times.add(w.start.mayan_atomic_s)
        times.add(w.end.mayan_atomic_s)
    return times


def validate_registry_timestamp_authority(
    dynamic_registry: DynamicCycleRegistry,
    event_graphs: dict[str, tuple[BoundaryEvent, ...]],
    *,
    calendar_registry: CalendarRegistry | None = None,
) -> None:
    """Registry must not introduce timestamps absent from graphs."""
    graph_times: set[float] = set()
    for events in event_graphs.values():
        for e in events:
            graph_times.add(e.mayan_atomic_s)
    registry_times = collect_registry_event_timestamps(
        dynamic_registry,
        calendar_registry=calendar_registry,
    )
    extra = registry_times - graph_times
    if calendar_registry is not None and calendar_registry.epoch_segment is not None:
        extra.discard(calendar_registry.epoch_segment.start_mayan_atomic_s)
    if extra:
        raise CoverageError(f"Registry contains timestamps not in graphs: {len(extra)} extras")
