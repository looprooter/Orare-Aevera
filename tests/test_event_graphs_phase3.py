"""Phase 3 — EVENT_GRAPHS population, schema, and immutability tests."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from CALENDAR.models.calendar_live.builder import CalendarV1Builder
from CALENDAR.indexer.dynamic import DynamicCycleIndexer
from CALENDAR.events.graphs.horizon import (
    HORIZON_END_MAYAN_ATOMIC_S,
    HORIZON_START_MAYAN_ATOMIC_S,
    PRIMARY_GRAPH_CYCLES,
)
from CALENDAR.events.graphs.storage import (
    graphs_package_root,
    legacy_graphs_archive_root,
    read_event_graph,
    read_graph_metadata,
    validate_graph_payload,
)
from CALENDAR.events.graphs.validate import (
    GraphValidationError,
    validate_cycle_graph,
    validate_registry,
)

# Archived Phase 3 bundle — canonical production bundle is event_graph_v1-1.
GRAPHS = legacy_graphs_archive_root()
GRAPHS_BASE = graphs_package_root()


@pytest.fixture
def graphs_dir() -> Path:
    return GRAPHS


def test_primary_graph_files_exist(graphs_dir: Path):
    for cycle_id in PRIMARY_GRAPH_CYCLES:
        assert (graphs_dir / f"{cycle_id}.json").is_file()


def test_registry_references_primary_graphs(graphs_dir: Path):
    validate_registry(base=graphs_dir.parent)


def test_graph_schema_and_counts(graphs_dir: Path):
    for cycle_id in PRIMARY_GRAPH_CYCLES:
        meta = read_graph_metadata(cycle_id, base=GRAPHS_BASE, event_graph_id="event_graph_v1-1")
        assert meta["cosmology_version"] == "cosmology_v1"
        assert meta["resolver_version"]
        assert meta["calendar_model_id"] == "calendar_v1.0"
        events = read_event_graph(cycle_id, base=GRAPHS_BASE, event_graph_id="event_graph_v1-1")
        assert meta["event_count"] == len(events)
        for ev in events:
            assert "residual_error" in ev.to_dict()


def test_full_cycle_validation(graphs_dir: Path):
    for cycle_id in PRIMARY_GRAPH_CYCLES:
        validate_cycle_graph(cycle_id, base=GRAPHS_BASE)


def test_horizon_metadata(graphs_dir: Path):
    for cycle_id in PRIMARY_GRAPH_CYCLES:
        meta = read_graph_metadata(cycle_id, base=GRAPHS_BASE, event_graph_id="event_graph_v1-1")
        h = meta["horizon"]
        assert h["t_start_mayan_atomic_s"] == HORIZON_START_MAYAN_ATOMIC_S
        assert h["t_end_mayan_atomic_s"] == HORIZON_END_MAYAN_ATOMIC_S


def test_pipeline_from_event_graphs(graphs_dir: Path):
    event_graphs = {
        cid: read_event_graph(cid, base=GRAPHS_BASE, event_graph_id="event_graph_v1-1")
        for cid in PRIMARY_GRAPH_CYCLES
    }
    builder = CalendarV1Builder()
    cache = builder.build_cache(event_graphs)
    assert cache.dynamic_registry is not None
    assert cache.structure is not None
    assert len(cache.dynamic_registry.solar_years) >= 1
    assert len(cache.dynamic_registry.lunar_months) >= 1


def test_indexer_does_not_mutate_timestamps(graphs_dir: Path):
    event_graphs = {
        cid: read_event_graph(cid, base=GRAPHS_BASE, event_graph_id="event_graph_v1-1")
        for cid in PRIMARY_GRAPH_CYCLES
    }
    before = {
        cid: tuple(e.mayan_atomic_s for e in evs)
        for cid, evs in event_graphs.items()
    }
    DynamicCycleIndexer().index(event_graphs)
    after = {
        cid: tuple(e.mayan_atomic_s for e in read_event_graph(cid, base=GRAPHS_BASE, event_graph_id="event_graph_v1-1"))
        for cid in PRIMARY_GRAPH_CYCLES
    }
    assert before == after


def test_synthesizer_does_not_mutate_graph_files(graphs_dir: Path, tmp_path: Path):
    """Projector reads graphs; on-disk ledger bytes unchanged."""
    import shutil

    dest = tmp_path / "cosmology_v1"
    shutil.copytree(graphs_dir, dest)
    event_graphs = {
        cid: read_event_graph(cid, base=tmp_path)
        for cid in PRIMARY_GRAPH_CYCLES
    }
    builder = CalendarV1Builder(graphs_base=tmp_path)
    builder.build_cache(event_graphs)
    for cycle_id in PRIMARY_GRAPH_CYCLES:
        original = (graphs_dir / f"{cycle_id}.json").read_bytes()
        copied = (dest / f"{cycle_id}.json").read_bytes()
        assert original == copied


def test_event_counts_documented_minimums(graphs_dir: Path):
    """Sanity: ~38 years of primary cycles should exceed minimal counts."""
    minimums = {
        "solar_zodiac": 400,
        "seasonal": 100,
        "lunar_phase": 1800,
    }
    for cycle_id, minimum in minimums.items():
        meta = read_graph_metadata(
            cycle_id, base=GRAPHS_BASE, event_graph_id="event_graph_v1-1"
        )
        assert meta["event_count"] >= minimum, (
            f"{cycle_id}: {meta['event_count']} < {minimum}"
        )
