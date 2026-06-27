"""Unit tests for SWAS v2 Rule D edge freezing."""

from __future__ import annotations

from CALENDAR.swas_reconciler.v2_reconciler import (
    EdgeHorizonWeek,
    _MutableWeek,
    _frozen_by_rule_d,
)
from CALENDAR.indexer.calendar.instances import CalendarDayInstance


def _week(
    length: int,
    week_id: int = 0,
    *,
    edge: str | None = None,
) -> _MutableWeek:
    day = CalendarDayInstance(
        zodiac_window_index=0,
        day_ordinal=1,
        start_mayan_atomic_s=float(week_id * 86400),
        end_mayan_atomic_s=float(week_id * 86400 + 86400),
        zodiac_sign="aries",
        lunar_week_index=week_id,
        lunar_week_day_index=1,
        lunar_phase_label=None,
        is_overflow_prev=False,
        is_overflow_next=False,
        panel_membership=(),
    )
    return _MutableWeek(
        week_id=week_id,
        anchor_id="test",
        anchor_boundary_id="test",
        anchor_timestamp_mayan_atomic_s=day.start_mayan_atomic_s,
        days=[day] * length,
        horizon_edge=edge,  # type: ignore[arg-type]
    )


def test_rule_d_freezes_edge_weeks_outside_six_and_nine():
    assert _frozen_by_rule_d(_week(1, edge="end"))
    assert _frozen_by_rule_d(_week(8, edge="start"))
    assert _frozen_by_rule_d(_week(11, edge="start"))


def test_rule_d_allows_edge_six_and_nine_for_reconciliation():
    assert not _frozen_by_rule_d(_week(6, edge="end"))
    assert not _frozen_by_rule_d(_week(9, edge="start"))


def test_rule_d_interior_weeks_never_frozen():
    assert not _frozen_by_rule_d(_week(7))


def test_edge_horizon_week_dataclass():
    entry = EdgeHorizonWeek(week_id=0, side="start", length=11)
    assert entry.side == "start"
    assert entry.length == 11
