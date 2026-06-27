"""CALENDAR Phase 2 — resolver purity, S¹ residual, indexer, graph schema."""

from __future__ import annotations

import ast
import math
from datetime import datetime, timezone
from pathlib import Path

import pytest

from CALENDAR.events.cycles.position import circular_residual_deg
from CALENDAR.models.calendar_live.builder import CALENDAR_MODEL_ID, CalendarV1Builder
from CALENDAR.indexer.dynamic import DynamicCycleIndexer
from CALENDAR.events.graphs.storage import (
    read_graph_metadata,
    validate_graph_payload,
    write_event_graph,
)
from CALENDAR.events.resolver.resolver import EventResolver
from COSMOLOGY import compute_state
from COSMOLOGY.time.atomic_time import mayan_seconds_since_epoch


REPO = Path(__file__).resolve().parents[1]
RESOLVER_DIR = REPO / "CALENDAR" / "events" / "resolver"
INDEXER_DIR = REPO / "CALENDAR" / "indexer" / "dynamic"


@pytest.fixture
def t_j2000() -> float:
    return mayan_seconds_since_epoch(datetime(2000, 1, 1, 12, 0, 0, tzinfo=timezone.utc))


def test_circular_residual_antipode_not_zero():
    assert abs(circular_residual_deg(180.0, 0.0)) > 90.0
    assert abs(circular_residual_deg(0.0, 0.0)) < 1e-9
    assert abs(circular_residual_deg(360.0, 0.0)) < 1e-9


def test_circular_residual_wrap_continuous():
    values = [circular_residual_deg(d, 0.0) for d in (358.0, 359.0, 0.0, 1.0, 2.0)]
    assert abs(values[2]) < 1e-9
    assert all(abs(values[i] - values[i + 1]) < 5.0 for i in range(len(values) - 1))
    assert abs(circular_residual_deg(180.0, 0.0)) > 90.0


def test_full_moon_not_valid_new_moon_root(t_j2000: float):
    resolver = EventResolver()
    ev = resolver.solve_next_event("lunar_phase", "new_moon", t_j2000)
    st = compute_state(ev.mayan_atomic_s)
    elong = st.lunar_phase_deg % 360.0
    assert min(elong, 360.0 - elong) < 1.0
    assert abs(circular_residual_deg(st.lunar_phase_deg, 0.0)) < 0.01
    assert ev.residual_error is not None
    assert abs(ev.residual_error) < 1e-3


def test_resolver_has_no_sequence_or_lunar_special_cases():
    forbidden = (
        "solve_sequence",
        "solve_next_in_cycle",
        "solve_boundary",
        "is_angle_boundary_match",
        "antipode",
    )
    resolver_src = (RESOLVER_DIR / "resolver.py").read_text(encoding="utf-8")
    for token in forbidden:
        assert token not in resolver_src, token
    assert "solve_next_event" in resolver_src
    assert "for _ in range(8)" not in resolver_src
    assert "is_boundary_match" in resolver_src


def test_indexer_imports_no_cosmology():
    for path in INDEXER_DIR.rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert not alias.name.startswith("COSMOLOGY"), path
            elif isinstance(node, ast.ImportFrom) and node.module:
                assert not node.module.startswith("COSMOLOGY"), path


def test_graph_schema_residual_and_horizon(tmp_path, t_j2000: float):
    builder = CalendarV1Builder(graphs_base=tmp_path)
    events = builder.resolve_events("lunar_phase", "new_moon", t_j2000, 2)
    write_event_graph("lunar_phase", events, base=tmp_path, calendar_model_id=CALENDAR_MODEL_ID)
    meta = read_graph_metadata("lunar_phase", base=tmp_path)
    validate_graph_payload(meta)
    assert meta["calendar_model_id"] == CALENDAR_MODEL_ID
    assert meta["resolver_version"]
    assert meta["horizon"]["t_start_mayan_atomic_s"] is not None
    for ev in meta["events"]:
        assert "residual_error" in ev


def test_resolved_events_carry_residual_error(t_j2000: float):
    ev = EventResolver().solve_next_event("seasonal", "vernal_equinox", t_j2000)
    assert isinstance(ev.residual_error, float)
    assert math.isfinite(ev.residual_error)


def test_indexer_builds_lunar_months_from_graph(t_j2000: float):
    builder = CalendarV1Builder()
    nm = builder.resolve_events("lunar_phase", "new_moon", t_j2000, 3)
    registry = DynamicCycleIndexer().index({"lunar_phase": nm})
    assert len(registry.lunar_months) == 2
    assert registry.lunar_months[0].cycle_index == 0
