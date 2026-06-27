"""Phase 5 — calendar completeness: epoch segment, graph-only TemporalState."""

from __future__ import annotations

import random
from unittest.mock import MagicMock, patch

import pytest

from CALENDAR.indexer.calendar import EpochSegmentInstance, epoch_segment_at
from CALENDAR.models.calendar_live.builder import CalendarV1Builder
from CALENDAR.indexer.dynamic import (
    DynamicCycleIndexer,
    calendar_solar_year_index_at,
    graph_lookup_snapshot,
    solar_year_at,
    solar_year_or_epoch_at,
    zodiac_window_at,
)
from CALENDAR.indexer.dynamic.instances import SolarYearInstance
from CALENDAR.events.graphs.horizon import (
    HORIZON_END_MAYAN_ATOMIC_S,
    HORIZON_START_MAYAN_ATOMIC_S,
    PRIMARY_GRAPH_CYCLES,
)
from CALENDAR.events.graphs.storage import graphs_package_root, read_event_graph
from CALENDAR.validation.coverage import validate_registry_coverage, validate_solar_year_coverage

GRAPHS_BASE = graphs_package_root()
RNG = random.Random(0xCA1E5)


@pytest.fixture(scope="module")
def event_graphs() -> dict:
    return {
        cid: read_event_graph(cid, base=GRAPHS_BASE)
        for cid in PRIMARY_GRAPH_CYCLES
    }


@pytest.fixture(scope="module")
def cache(event_graphs):
    return CalendarV1Builder().load_cache_from_graphs(event_graphs)


@pytest.fixture(scope="module")
def registry(cache):
    assert cache.dynamic_registry is not None
    return cache.dynamic_registry


@pytest.fixture(scope="module")
def calendar_registry(cache):
    assert cache.calendar_registry is not None
    return cache.calendar_registry


def test_epoch_segment_indexed(calendar_registry, event_graphs, registry):
    assert calendar_registry.epoch_segment is not None
    seg = calendar_registry.epoch_segment
    assert seg.start_mayan_atomic_s == HORIZON_START_MAYAN_ATOMIC_S
    seasonal = event_graphs["seasonal"]
    first_ve = min(
        (e for e in seasonal if e.boundary_id == "vernal_equinox"),
        key=lambda e: e.mayan_atomic_s,
    )
    assert seg.end_mayan_atomic_s == first_ve.mayan_atomic_s
    validate_registry_coverage(registry, event_graphs, calendar_registry=calendar_registry)


def test_epoch_segment_lookup(registry, calendar_registry):
    seg = calendar_registry.epoch_segment
    assert seg is not None
    mid = (seg.start_mayan_atomic_s + seg.end_mayan_atomic_s) / 2.0
    assert epoch_segment_at(calendar_registry, mid) is seg
    assert isinstance(
        solar_year_or_epoch_at(registry, mid, calendar_registry=calendar_registry),
        EpochSegmentInstance,
    )
    assert solar_year_at(registry.solar_years, mid) is None
    assert calendar_solar_year_index_at(
        registry, mid, calendar_registry=calendar_registry
    ) == 0


def test_solar_year_after_epoch(registry, calendar_registry):
    seg = calendar_registry.epoch_segment
    assert seg is not None
    t = seg.end_mayan_atomic_s + 86400.0
    sy = solar_year_at(registry.solar_years, t)
    assert sy is not None
    assert isinstance(
        solar_year_or_epoch_at(registry, t, calendar_registry=calendar_registry),
        SolarYearInstance,
    )
    assert calendar_solar_year_index_at(
        registry, t, calendar_registry=calendar_registry
    ) == sy.cycle_index + 1
    assert epoch_segment_at(calendar_registry, t) is None


def test_horizon_epoch_or_solar_year_coverage(registry, calendar_registry):
    validate_solar_year_coverage(registry, calendar_registry=calendar_registry)


def test_active_solar_sign_from_zodiac_windows(cache, event_graphs):
    builder = CalendarV1Builder()
    registry = cache.dynamic_registry
    calendar_reg = cache.calendar_registry
    assert registry is not None
    assert calendar_reg is not None
    for _ in range(500):
        t = HORIZON_START_MAYAN_ATOMIC_S + (
            (HORIZON_END_MAYAN_ATOMIC_S - HORIZON_START_MAYAN_ATOMIC_S) * RNG.random()
        )
        zw = zodiac_window_at(registry.zodiac_windows, t)
        snap = graph_lookup_snapshot(
            registry, event_graphs, t, calendar_registry=calendar_reg
        )
        if zw is not None:
            assert snap["zodiac_sign"] == zw.sign
        with patch("COSMOLOGY.compute_state", MagicMock()) as mock_compute:
            state = builder.temporal_state_at(cache, t)
            mock_compute.assert_not_called()
        if zw is not None:
            assert state.position.active_solar_sign == zw.sign


def test_temporal_state_calendar_labels_graph_only(cache, event_graphs):
    builder = CalendarV1Builder()
    registry = cache.dynamic_registry
    calendar_reg = cache.calendar_registry
    assert registry is not None
    assert calendar_reg is not None
    with patch("COSMOLOGY.compute_state", MagicMock()) as mock_compute:
        with patch.object(builder, "_resolver", MagicMock()) as mock_resolver:
            for _ in range(200):
                t = HORIZON_START_MAYAN_ATOMIC_S + (
                    (HORIZON_END_MAYAN_ATOMIC_S - HORIZON_START_MAYAN_ATOMIC_S)
                    * RNG.random()
                )
                snap = graph_lookup_snapshot(
                    registry, event_graphs, t, calendar_registry=calendar_reg
                )
                state = builder.temporal_state_at(cache, t)
                assert state.position.active_season == snap["season_label"]
                assert state.position.lunar_phase_label == snap["lunar_phase_label"]
                assert state.position.active_solar_sign == snap["zodiac_sign"]
                assert (
                    state.position.metadata["calendar_solar_year_index"]
                    == snap["calendar_solar_year_index"]
                )
            mock_compute.assert_not_called()
            mock_resolver.solve_next_event.assert_not_called()


def test_year_zero_eliminates_none_in_epoch(registry, calendar_registry):
    seg = calendar_registry.epoch_segment
    assert seg is not None
    samples = [
        seg.start_mayan_atomic_s,
        seg.start_mayan_atomic_s + 1.0,
        seg.end_mayan_atomic_s - 1.0,
    ]
    for t in samples:
        assert (
            solar_year_or_epoch_at(registry, t, calendar_registry=calendar_registry)
            is not None
        )
        assert calendar_solar_year_index_at(
            registry, t, calendar_registry=calendar_registry
        ) == 0
