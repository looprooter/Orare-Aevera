"""SWAS v3 ECL — edge fragment lattice correction reference."""

from __future__ import annotations

import pytest

from CALENDAR.api import CalendarQueryAPI
from CALENDAR.swas_reconciler.edge_fragment_builder import (
    INNER_CANONICAL_DAYS,
    INNER_COLUMN_END,
    INNER_COLUMN_START,
    UI_GRID_COLUMNS,
    build_edge_fragment_lattice,
)
from CALENDAR.projection.month_projection import build_month_projection
from CALENDAR.swas_reconciler.v3_ecl import apply_swas_v3_ecl
from CALENDAR.swas_reconciler.week_builder import build_swas_week_model


@pytest.fixture(scope="module")
def api() -> CalendarQueryAPI:
    return CalendarQueryAPI()


@pytest.fixture(scope="module")
def calendar(api: CalendarQueryAPI):
    return api.calendar_registry


@pytest.fixture(scope="module")
def event_graphs(api: CalendarQueryAPI):
    return api.cache.event_graphs


@pytest.fixture(scope="module")
def swas_model(calendar, event_graphs):
    return build_swas_week_model(calendar.calendar_days, event_graphs)


@pytest.fixture(scope="module")
def ecl_model(swas_model):
    return apply_swas_v3_ecl(swas_model)


def test_splits_only_head_edge_week_over_nine(swas_model, ecl_model):
    assert swas_model.weeks[0].length == 11
    assert ecl_model.diagnostics.split_week_ids == (0,)
    assert ecl_model.diagnostics.head_splits == 1
    assert ecl_model.diagnostics.tail_splits == 0


def test_head_fragment_lengths_and_columns(ecl_model):
    outer, inner = ecl_model.ordered_fragments(0)
    assert outer.role == "outer"
    assert outer.side == "head"
    assert inner.role == "inner"
    assert inner.length == INNER_CANONICAL_DAYS
    assert outer.length == 4
    assert outer.columns == (1, 2, 3, 4)
    assert inner.columns == tuple(range(INNER_COLUMN_START, INNER_COLUMN_END + 1))


def test_no_si_day_loss_or_duplication(swas_model, ecl_model):
    source_keys = {
        (d.zodiac_window_index, d.day_ordinal)
        for w in swas_model.weeks
        for d in w.si_day_members
    }
    fragment_keys: list[tuple[int, int]] = []
    for week_id in ecl_model.lattice.split_week_ids:
        for fragment in ecl_model.lattice.fragments_for_week(week_id):
            for day in fragment.members:
                key = (day.zodiac_window_index, day.day_ordinal)
                fragment_keys.append(key)
    assert len(fragment_keys) == len(set(fragment_keys))
    split_members = set(fragment_keys)
    week0_keys = {
        (d.zodiac_window_index, d.day_ordinal) for d in swas_model.weeks[0].si_day_members
    }
    assert split_members == week0_keys
    assert source_keys == {
        (d.zodiac_window_index, d.day_ordinal)
        for w in swas_model.weeks
        for d in w.si_day_members
    }


def test_assignments_unchanged(swas_model, ecl_model):
    assert ecl_model.assignments == swas_model.assignments


def test_inner_fragment_at_most_seven_columns(ecl_model):
    for week_id in ecl_model.lattice.split_week_ids:
        for fragment in ecl_model.lattice.fragments_for_week(week_id):
            if fragment.role == "inner":
                assert fragment.length <= INNER_CANONICAL_DAYS
                assert all(INNER_COLUMN_START <= c <= INNER_COLUMN_END for c in fragment.columns)


def test_outer_fragment_contiguous_columns(ecl_model):
    for week_id in ecl_model.lattice.split_week_ids:
        for fragment in ecl_model.lattice.fragments_for_week(week_id):
            if fragment.role != "outer":
                continue
            cols = list(fragment.columns)
            assert cols == list(range(cols[0], cols[0] + len(cols)))
            assert all(1 <= c <= UI_GRID_COLUMNS for c in cols)


def test_month_projection_emits_fragment_rows(calendar, event_graphs):
    proj = build_month_projection(calendar, 0, event_graphs)
    assert proj.ecl_model is not None
    week0_rows = [r for r in proj.rows if r.lunar_week_index == 0]
    assert len(week0_rows) == 2
    assert week0_rows[0].fragment_role == "outer"
    assert week0_rows[1].fragment_role == "inner"
    assert week0_rows[0].edge_side == "head"
    assert week0_rows[1].edge_side == "head"


def test_deterministic_lattice(swas_model):
    first = build_edge_fragment_lattice(swas_model)
    second = build_edge_fragment_lattice(swas_model)
    assert first.split_week_ids == second.split_week_ids
    assert first.fragments_by_week.keys() == second.fragments_by_week.keys()
