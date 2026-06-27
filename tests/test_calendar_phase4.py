"""Phase 4 — graph-driven calendar validation and indexer stress tests."""

from __future__ import annotations

import ast
import random
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from CALENDAR.models.calendar_live.builder import CalendarV1Builder
from CALENDAR.projection.dynamic_projector import CalendarProjector
from CALENDAR.indexer.dynamic import DynamicCycleIndexer
from CALENDAR.events.graphs.horizon import (
    HORIZON_END_MAYAN_ATOMIC_S,
    HORIZON_START_MAYAN_ATOMIC_S,
    PRIMARY_GRAPH_CYCLES,
)
from CALENDAR.events.graphs.storage import graphs_package_root, read_event_graph
from CALENDAR.validation.audit import audit_graph, audit_registry, graph_events_unchanged
from CALENDAR.indexer.dynamic import graph_lookup_snapshot
from CALENDAR.validation.coverage import (
    validate_registry_coverage,
    validate_registry_timestamp_authority,
    validate_solar_year_coverage,
)

GRAPHS_BASE = graphs_package_root()
SAMPLE_SIZE = 10_000
RNG = random.Random(0xCA1E4)


@pytest.fixture(scope="module")
def event_graphs() -> dict:
    return {
        cid: read_event_graph(cid, base=GRAPHS_BASE)
        for cid in PRIMARY_GRAPH_CYCLES
    }


@pytest.fixture(scope="module")
def registry(event_graphs):
    return DynamicCycleIndexer().index(event_graphs)


@pytest.fixture(scope="module")
def cache(event_graphs):
    return CalendarV1Builder().build_cache(event_graphs)


@pytest.fixture(scope="module")
def calendar_registry(cache):
    assert cache.calendar_registry is not None
    return cache.calendar_registry


def test_registry_timestamps_match_graph_authority(registry, event_graphs, calendar_registry):
    validate_registry_timestamp_authority(
        registry, event_graphs, calendar_registry=calendar_registry
    )
    for cycle_id, events in event_graphs.items():
        graph_times = {e.mayan_atomic_s for e in events}
        for iv in registry.intervals.get(cycle_id, ()):
            assert iv.start.mayan_atomic_s in graph_times
            assert iv.end.mayan_atomic_s in graph_times


def test_full_horizon_coverage_no_gaps(registry, event_graphs, calendar_registry):
    validate_registry_coverage(registry, event_graphs, calendar_registry=calendar_registry)
    validate_solar_year_coverage(registry, calendar_registry=calendar_registry)


def test_indexer_preserves_graph_events(registry, event_graphs):
    before = {k: tuple(v) for k, v in event_graphs.items()}
    DynamicCycleIndexer().index(event_graphs)
    after = {cid: read_event_graph(cid, base=GRAPHS_BASE) for cid in PRIMARY_GRAPH_CYCLES}
    assert graph_events_unchanged(before, after)


def test_random_graph_lookups_10000(registry, event_graphs):
    for i in range(SAMPLE_SIZE):
        t = HORIZON_START_MAYAN_ATOMIC_S + (
            (HORIZON_END_MAYAN_ATOMIC_S - HORIZON_START_MAYAN_ATOMIC_S)
            * RNG.random()
        )
        snap = graph_lookup_snapshot(registry, event_graphs, t)
        assert snap["mayan_atomic_s"] == t


def test_deterministic_graph_lookup(registry, event_graphs):
    samples = [
        HORIZON_START_MAYAN_ATOMIC_S,
        HORIZON_END_MAYAN_ATOMIC_S * 0.25,
        HORIZON_END_MAYAN_ATOMIC_S * 0.5,
        HORIZON_END_MAYAN_ATOMIC_S * 0.75,
        HORIZON_END_MAYAN_ATOMIC_S - 1.0,
    ]
    for t in samples:
        a = graph_lookup_snapshot(registry, event_graphs, t)
        b = graph_lookup_snapshot(registry, event_graphs, t)
        assert a == b


def test_deterministic_independent_of_graph_dict_order(registry, event_graphs):
    t = HORIZON_END_MAYAN_ATOMIC_S * 0.42
    order_a = graph_lookup_snapshot(registry, event_graphs, t)
    shuffled = dict(reversed(list(event_graphs.items())))
    reg_b = DynamicCycleIndexer().index(shuffled)
    order_b = graph_lookup_snapshot(reg_b, shuffled, t)
    assert order_a == order_b


def test_build_cache_does_not_call_event_resolver(event_graphs):
    builder = CalendarV1Builder()
    with patch.object(builder, "_resolver", MagicMock()) as mock_resolver:
        builder.build_cache(event_graphs)
        mock_resolver.solve_next_event.assert_not_called()


def test_synthesizer_presentation_only(registry):
    structure = CalendarProjector().project(registry)
    assert structure.lunar_months == registry.lunar_months
    assert structure.intervals == registry.intervals


def test_indexer_has_no_cosmology_imports():
    root = Path(__file__).resolve().parents[1] / "CALENDAR" / "indexer" / "dynamic"
    for path in root.rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert not alias.name.startswith("COSMOLOGY"), path
            elif isinstance(node, ast.ImportFrom) and node.module:
                assert not node.module.startswith("COSMOLOGY"), path


def test_temporal_state_at_random_samples(cache, event_graphs):
    """Graph-authoritative TemporalState — no COSMOLOGY on query path."""
    builder = CalendarV1Builder()
    cache2 = builder.load_cache_from_graphs(event_graphs)
    with patch("COSMOLOGY.compute_state", MagicMock()) as mock_compute:
        for _ in range(SAMPLE_SIZE):
            t = HORIZON_START_MAYAN_ATOMIC_S + (
                (HORIZON_END_MAYAN_ATOMIC_S - HORIZON_START_MAYAN_ATOMIC_S) * RNG.random()
            )
            state = builder.temporal_state_at(cache2, t)
            assert state.position.mayan_atomic_s == t
            assert state.structure is not None
        mock_compute.assert_not_called()


def test_graph_audit_metrics(event_graphs):
    for cid in PRIMARY_GRAPH_CYCLES:
        rec = audit_graph(cid, base=GRAPHS_BASE)
        assert rec.event_count == len(event_graphs[cid])
        assert rec.max_residual_error <= 0.01


def test_registry_audit_metrics(registry):
    rec = audit_registry(registry)
    assert rec.lunar_month_count >= 450
    assert rec.solar_year_count >= 35
    assert rec.zodiac_window_count >= 440
    assert rec.lunar_avg_s is not None
    assert rec.lunar_shortest_s >= 25 * 86400
