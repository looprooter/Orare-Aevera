"""
Edge Fragment Lattice — deterministic split of calendar-edge lunar weeks (SWAS v3 ECL).

Splits only EDGE weeks with length > 9 into a 7-day INNER block and OUTER remainder.
Does not modify SI-day instances or anchor assignments.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from CALENDAR.indexer.calendar.instances import CalendarDayInstance
from CALENDAR.swas_reconciler.week_builder import LunarWeek, SwasWeekModel

INNER_CANONICAL_DAYS = 7
UI_GRID_COLUMNS = 9
INNER_COLUMN_START = 2
INNER_COLUMN_END = 8

FragmentRole = Literal["inner", "outer"]
EdgeSide = Literal["head", "tail"]


def _day_key(day: CalendarDayInstance) -> tuple[int, int]:
    return (day.zodiac_window_index, day.day_ordinal)


@dataclass(frozen=True)
class WeekFragment:
    """One contiguous projection fragment from an edge week split."""

    parent_week_id: int
    role: FragmentRole
    side: EdgeSide
    members: tuple[CalendarDayInstance, ...]
    columns: tuple[int, ...]

    @property
    def length(self) -> int:
        return len(self.members)


@dataclass(frozen=True)
class EdgeFragmentLattice:
    """Lattice of edge-week splits keyed by parent week id."""

    fragments_by_week: dict[int, tuple[WeekFragment, ...]]
    split_week_ids: tuple[int, ...]

    def fragments_for_week(self, week_id: int) -> tuple[WeekFragment, ...]:
        return self.fragments_by_week.get(week_id, ())


def _head_columns(outer_len: int, inner_len: int) -> tuple[tuple[int, ...], tuple[int, ...]]:
    outer_cols = tuple(range(1, outer_len + 1))
    inner_cols = tuple(range(INNER_COLUMN_START, INNER_COLUMN_START + inner_len))
    return outer_cols, inner_cols


def _tail_columns(outer_len: int, inner_len: int) -> tuple[tuple[int, ...], tuple[int, ...]]:
    inner_cols = tuple(range(INNER_COLUMN_START, INNER_COLUMN_START + inner_len))
    outer_cols = tuple(
        range(UI_GRID_COLUMNS - outer_len + 1, UI_GRID_COLUMNS + 1)
    )
    return inner_cols, outer_cols


def split_edge_week(week: LunarWeek, *, side: EdgeSide) -> tuple[WeekFragment, WeekFragment] | None:
    """
    Split EDGE week with length > 9 into OUTER + INNER (HEAD) or INNER + OUTER (TAIL).

    HEAD temporal order: OUTER (calendar start) then INNER.
    TAIL temporal order: INNER then OUTER (calendar end).
    """
    members = week.si_day_members
    if len(members) <= 9:
        return None

    outer_len = len(members) - INNER_CANONICAL_DAYS
    if outer_len < 1:
        return None

    if side == "head":
        outer_days = members[:outer_len]
        inner_days = members[outer_len:]
        outer_cols, inner_cols = _head_columns(outer_len, len(inner_days))
        outer = WeekFragment(
            parent_week_id=week.week_id,
            role="outer",
            side="head",
            members=outer_days,
            columns=outer_cols,
        )
        inner = WeekFragment(
            parent_week_id=week.week_id,
            role="inner",
            side="head",
            members=inner_days,
            columns=inner_cols,
        )
        return outer, inner

    inner_days = members[:INNER_CANONICAL_DAYS]
    outer_days = members[INNER_CANONICAL_DAYS:]
    inner_cols, outer_cols = _tail_columns(len(outer_days), len(inner_days))
    inner = WeekFragment(
        parent_week_id=week.week_id,
        role="inner",
        side="tail",
        members=inner_days,
        columns=inner_cols,
    )
    outer = WeekFragment(
        parent_week_id=week.week_id,
        role="outer",
        side="tail",
        members=outer_days,
        columns=outer_cols,
    )
    return inner, outer


def build_edge_fragment_lattice(model: SwasWeekModel) -> EdgeFragmentLattice:
    """Inspect first/last SWAS weeks; split when length > 9."""
    if not model.weeks:
        return EdgeFragmentLattice(fragments_by_week={}, split_week_ids=())

    fragments_by_week: dict[int, tuple[WeekFragment, ...]] = {}
    split_ids: list[int] = []

    first = model.weeks[0]
    first_split = split_edge_week(first, side="head")
    if first_split is not None:
        fragments_by_week[first.week_id] = first_split
        split_ids.append(first.week_id)

    if len(model.weeks) > 1:
        last = model.weeks[-1]
        if last.week_id != first.week_id:
            last_split = split_edge_week(last, side="tail")
            if last_split is not None:
                fragments_by_week[last.week_id] = last_split
                split_ids.append(last.week_id)

    return EdgeFragmentLattice(
        fragments_by_week=fragments_by_week,
        split_week_ids=tuple(split_ids),
    )


def fragment_display_order(side: EdgeSide) -> tuple[FragmentRole, ...]:
    """Row emission order for a split edge week within a month panel."""
    if side == "head":
        return ("outer", "inner")
    return ("inner", "outer")


def column_for_day(fragment: WeekFragment, day: CalendarDayInstance) -> int | None:
    for member, col in zip(fragment.members, fragment.columns):
        if _day_key(member) == _day_key(day):
            return col
    return None
