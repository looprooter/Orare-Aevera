"""
Month panel projection — SWAS v1 synthesizer grouping (Phase 11.13).
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import TYPE_CHECKING

from CALENDAR.indexer.calendar.instances import CalendarDayInstance, CalendarRegistry
from CALENDAR.projection.panel_projection import (
    PanelProjectionMap,
    build_panel_projection,
    calendar_days_for_panel,
)
from CALENDAR.swas_reconciler.edge_fragment_builder import column_for_day
from CALENDAR.swas_reconciler.v3_ecl import EclProjectionModel, apply_swas_v3_ecl
from CALENDAR.swas_reconciler.week_builder import SwasWeekModel, build_swas_week_model

if TYPE_CHECKING:
    from collections.abc import Mapping

    from CALENDAR.events.resolver.event_definition import BoundaryEvent


@dataclass(frozen=True)
class LunarPanelRow:
    """One SWAS lunar week row within a month panel projection."""

    lunar_week_index: int
    display_index: int
    week_length: int
    days: tuple[CalendarDayInstance, ...]
    day_positions: tuple[int, ...]
    fragment_role: str | None = None
    edge_side: str | None = None


@dataclass(frozen=True)
class MonthProjection:
    """Synthesizer month projection — SWAS weeks + overlap metadata."""

    zodiac_window_index: int
    rows: tuple[LunarPanelRow, ...]
    panel_projection: PanelProjectionMap
    panel_days: tuple[CalendarDayInstance, ...]
    window_days: tuple[CalendarDayInstance, ...]
    swas_model: SwasWeekModel
    ecl_model: EclProjectionModel | None = None


def _emit_whole_week_row(
    *,
    week_id: int,
    display_index: int,
    week_days: tuple[CalendarDayInstance, ...],
    swas_model: SwasWeekModel,
) -> LunarPanelRow:
    positions = tuple(
        swas_model.day_positions[(d.zodiac_window_index, d.day_ordinal)]
        for d in week_days
    )
    return LunarPanelRow(
        lunar_week_index=week_id,
        display_index=display_index,
        week_length=len(week_days),
        days=week_days,
        day_positions=positions,
        fragment_role="whole",
        edge_side=None,
    )


def _emit_fragment_row(
    *,
    week_id: int,
    display_index: int,
    fragment,
    panel_day_keys: set[tuple[int, int]],
) -> LunarPanelRow | None:
    visible = tuple(d for d in fragment.members if _day_key(d) in panel_day_keys)
    if not visible:
        return None
    positions = tuple(
        column_for_day(fragment, d)
        for d in visible
        if column_for_day(fragment, d) is not None
    )
    if len(positions) != len(visible):
        return None
    return LunarPanelRow(
        lunar_week_index=week_id,
        display_index=display_index,
        week_length=len(visible),
        days=visible,
        day_positions=positions,
        fragment_role=fragment.role,
        edge_side=fragment.side,
    )


def _day_key(day: CalendarDayInstance) -> tuple[int, int]:
    return (day.zodiac_window_index, day.day_ordinal)


def build_lunar_panel_rows(
    calendar_registry: CalendarRegistry,
    zodiac_window_index: int,
    projection: PanelProjectionMap,
    panel_days: tuple[CalendarDayInstance, ...],
    swas_model: SwasWeekModel,
    ecl_model: EclProjectionModel | None = None,
) -> tuple[LunarPanelRow, ...]:
    """One synthesizer row per SWAS lunar week (or ECL fragment row) intersecting the panel."""
    del calendar_registry, zodiac_window_index, projection  # signature parity with callers
    by_week: dict[int, list[CalendarDayInstance]] = defaultdict(list)
    for day in panel_days:
        week_id = swas_model.day_to_week_id.get(_day_key(day))
        if week_id is not None:
            by_week[week_id].append(day)

    panel_day_keys = {_day_key(d) for d in panel_days}
    visible_week_ids = sorted(by_week.keys())
    rows: list[LunarPanelRow] = []
    display_index = 0
    for week_id in visible_week_ids:
        week_days = tuple(
            sorted(
                by_week[week_id],
                key=lambda d: swas_model.day_positions.get(
                    _day_key(d),
                    d.start_mayan_atomic_s,
                ),
            )
        )
        if ecl_model is not None and ecl_model.is_split_week(week_id):
            for fragment in ecl_model.ordered_fragments(week_id):
                row = _emit_fragment_row(
                    week_id=week_id,
                    display_index=display_index,
                    fragment=fragment,
                    panel_day_keys=panel_day_keys,
                )
                if row is not None:
                    rows.append(row)
                    display_index += 1
            continue
        rows.append(
            _emit_whole_week_row(
                week_id=week_id,
                display_index=display_index,
                week_days=week_days,
                swas_model=swas_model,
            )
        )
        display_index += 1
    return tuple(rows)


def build_month_projection(
    calendar_registry: CalendarRegistry,
    zodiac_window_index: int,
    event_graphs: Mapping[str, tuple[BoundaryEvent, ...]],
    *,
    zodiac_window_indices: tuple[int, ...] | None = None,
    swas_model: SwasWeekModel | None = None,
    panel_projection: PanelProjectionMap | None = None,
    ecl_model: EclProjectionModel | None = None,
    apply_ecl: bool = True,
) -> MonthProjection:
    """Group SWAS lunar weeks by zodiac overlap; emit overlap metadata only."""
    from CALENDAR.indexer.calendar.lookup import calendar_days_for_window

    model = swas_model or build_swas_week_model(
        calendar_registry.calendar_days,
        event_graphs,
    )
    if ecl_model is None and apply_ecl:
        ecl_model = apply_swas_v3_ecl(model)
    indices = zodiac_window_indices or tuple(
        sorted({d.zodiac_window_index for d in calendar_registry.calendar_days})
    )
    projection = panel_projection or build_panel_projection(
        calendar_registry, indices, event_graphs, model
    )
    panel_days = calendar_days_for_panel(
        calendar_registry,
        zodiac_window_index,
        projection,
    )
    window_days = calendar_days_for_window(calendar_registry, zodiac_window_index)
    rows = build_lunar_panel_rows(
        calendar_registry,
        zodiac_window_index,
        projection,
        panel_days,
        model,
        ecl_model,
    )

    return MonthProjection(
        zodiac_window_index=zodiac_window_index,
        rows=rows,
        panel_projection=projection,
        panel_days=panel_days,
        window_days=window_days,
        swas_model=model,
        ecl_model=ecl_model,
    )
