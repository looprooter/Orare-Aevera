"""Phase 7 — event richness: cycles, residuals, indexer layers."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from CALENDAR.events.cycles.definitions import CycleKind
from CALENDAR.events.cycles.event_layers import EVENT_LAYER_BY_KIND, event_layer_for_kind
from CALENDAR.events.cycles.position import (
    circular_residual_deg,
    ecliptic_separation_deg,
    is_extremum_boundary_match,
    is_rate_boundary_match,
)
from CALENDAR.events.cycles.registry import STATIC_CYCLES, all_cycle_ids, get_static_cycle
from CALENDAR.events.cycles.residual_taxonomy import (
    ResidualTaxonomy,
    residual_taxonomy,
)
from CALENDAR.indexer.dynamic import DynamicCycleIndexer
from CALENDAR.indexer.dynamic.layer_grouping import (
    build_orbital_extremes,
    build_planetary_aspects,
    build_retrograde_windows,
)
from CALENDAR.events.graphs.horizon import PRIMARY_GRAPH_CYCLES
from CALENDAR.events.graphs.storage import graphs_package_root, read_event_graph
from CALENDAR.events.resolver.event_definition import BoundaryEvent
from CALENDAR.events.resolver.resolver import EventResolver

GRAPHS_BASE = graphs_package_root()


@pytest.fixture(scope="module")
def primary_graphs() -> dict:
    return {
        cid: read_event_graph(cid, base=GRAPHS_BASE)
        for cid in PRIMARY_GRAPH_CYCLES
    }


def test_all_kinds_have_taxonomy_and_event_layer():
    for cycle in STATIC_CYCLES.values():
        tax = residual_taxonomy(cycle.kind)
        assert isinstance(tax, ResidualTaxonomy)
        layer = event_layer_for_kind(cycle.kind)
        assert layer == EVENT_LAYER_BY_KIND[cycle.kind]


def test_phase7_cycle_kinds_registered():
    kinds = {c.kind for c in STATIC_CYCLES.values()}
    assert CycleKind.EARTH_ORBITAL_DISTANCE in kinds
    assert CycleKind.LUNAR_DISTANCE in kinds
    assert CycleKind.PLANETARY_ASPECT in kinds
    assert CycleKind.PLANETARY_RETROGRADE in kinds
    assert CycleKind.SOLAR_ACTIVITY in kinds
    assert len(all_cycle_ids()) >= 10 + 4  # primary + new + aspects + retrogrades


def test_aspect_symmetry_conjunction_opposition():
    assert abs(circular_residual_deg(0.0, 0.0)) < 1e-9
    assert abs(circular_residual_deg(180.0, 180.0)) < 1e-9
    assert abs(ecliptic_separation_deg(0.0, 180.0) - 180.0) < 1e-9
    assert abs(ecliptic_separation_deg(10.0, 190.0) - 180.0) < 1e-9


def test_rate_boundary_match_semantics():
    assert is_rate_boundary_match("retrograde_start", 1.0, -1.0)
    assert is_rate_boundary_match("retrograde_end", -1.0, 1.0)
    assert not is_rate_boundary_match("retrograde_start", -1.0, 1.0)


def test_extremum_boundary_match_semantics():
    assert is_extremum_boundary_match("perihelion", 1.02, 1.0, 1.01)
    assert is_extremum_boundary_match("aphelion", 1.0, 1.02, 1.01)
    assert not is_extremum_boundary_match("perihelion", 0.99, 1.0, 1.01)
    # finite-difference noise tolerance
    assert is_extremum_boundary_match(
        "perihelion", 0.983296381, 0.983296579, 0.983296785
    )


def test_primary_graphs_unchanged_event_count(primary_graphs):
    total = sum(len(v) for v in primary_graphs.values())
    assert total == 2426


def test_indexer_primary_graphs_no_regression(primary_graphs):
    reg = DynamicCycleIndexer().index(primary_graphs)
    assert len(reg.lunar_months) >= 450
    assert len(reg.zodiac_windows) >= 440
    assert reg.event_layers["lunar_phase"] == "LUNAR"
    assert reg.event_layers["seasonal"] == "PRIMARY_ORBITAL"
    assert len(reg.planetary_aspects) == 0
    assert len(reg.orbital_extremes) == 0


def test_indexer_layer_grouping_synthetic():
    aspect_ev = BoundaryEvent(
        event_type="planetary_aspect",
        cycle_id="aspect_moon_sun",
        boundary_id="conjunction",
        mayan_atomic_s=1_000_000.0,
        residual_error=0.0,
        metadata={
            "body_a": "moon",
            "body_b": "sun",
            "event_layer": "PLANETARY_RELATION",
        },
    )
    retro_start = BoundaryEvent(
        event_type="planetary_retrograde",
        cycle_id="retrograde_mars",
        boundary_id="retrograde_start",
        mayan_atomic_s=2_000_000.0,
        residual_error=0.0,
        metadata={"body": "mars", "event_layer": "PLANETARY_RELATION"},
    )
    retro_end = BoundaryEvent(
        event_type="planetary_retrograde",
        cycle_id="retrograde_mars",
        boundary_id="retrograde_end",
        mayan_atomic_s=2_100_000.0,
        residual_error=0.0,
        metadata={"body": "mars", "event_layer": "PLANETARY_RELATION"},
    )
    peri = BoundaryEvent(
        event_type="earth_orbital_distance",
        cycle_id="earth_orbital_distance",
        boundary_id="perihelion",
        mayan_atomic_s=3_000_000.0,
        residual_error=0.0,
        metadata={"body": "earth", "event_layer": "EXTREME_VALUE"},
    )
    graphs = {
        "aspect_moon_sun": (aspect_ev,),
        "retrograde_mars": (retro_start, retro_end),
        "earth_orbital_distance": (peri,),
    }
    reg = DynamicCycleIndexer().index(graphs)
    assert len(reg.planetary_aspects) == 1
    assert reg.planetary_aspects[0].aspect_type == "conjunction"
    assert len(reg.retrograde_windows) == 1
    assert reg.retrograde_windows[0].body == "mars"
    assert len(reg.orbital_extremes) == 1
    assert reg.orbital_extremes[0].extreme_type == "perihelion"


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


@pytest.mark.skip(reason="resolver integration — run explicitly when needed")
def test_resolver_earth_perihelion():
    resolver = EventResolver()
    t0 = 0.0
    ev = resolver.solve_next_event(
        "earth_orbital_distance", "perihelion", t0, direction=1.0
    )
    assert ev.mayan_atomic_s > t0
    assert ev.metadata.get("event_layer") == "EXTREME_VALUE"
    assert ev.metadata.get("residual_taxonomy") == "extremum"
    assert "distance_au" in ev.metadata


@pytest.mark.skip(reason="resolver integration — run explicitly when needed")
def test_resolver_aspect_conjunction():
    resolver = EventResolver()
    ev = resolver.solve_next_event(
        "aspect_moon_sun", "conjunction", 86400.0 * 20, direction=1.0
    )
    assert ev.metadata.get("event_layer") == "PLANETARY_RELATION"
    assert ev.metadata.get("residual_taxonomy") == "angular"
    sep = ev.metadata.get("separation_deg")
    assert sep is not None
    assert abs(sep) < 1.0 or abs(sep - 360.0) < 1.0


@pytest.mark.skip(reason="resolver integration — run explicitly when needed")
def test_resolver_solar_activity_extremum():
    resolver = EventResolver()
    ev = resolver.solve_next_event(
        "solar_activity", "solar_maximum", 0.0, direction=1.0
    )
    assert ev.metadata.get("event_layer") == "LONG_CYCLE"
    assert ev.metadata.get("activity_index", 0) > 0.9
