"""CALENDAR architecture and cycle definition tests."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import pytest

from CALENDAR.models.calendar_live.builder import CalendarV1Builder
from CALENDAR.projection.dynamic_projector import CalendarProjector
from CALENDAR.events.cycles.registry import get_static_cycle
from CALENDAR.events.cycles.solar_zodiac import SIGN_NAMES
from CALENDAR.indexer.dynamic import DynamicCycleIndexer
from CALENDAR.events.resolver.resolver import EventResolver
from COSMOLOGY.time.atomic_time import mayan_seconds_since_epoch


@pytest.fixture
def t_j2000() -> float:
    return mayan_seconds_since_epoch(datetime(2000, 1, 1, 12, 0, 0, tzinfo=timezone.utc))


def test_static_solar_zodiac_has_twelve_boundaries():
    cycle = get_static_cycle("solar_zodiac")
    assert len(cycle.boundaries) == 12
    assert cycle.boundaries[0].boundary_id == "aries_ingress"
    assert cycle.boundaries[0].target_angle_deg == 0.0
    assert SIGN_NAMES[0] == "aries"


def test_static_lunar_phase_quarters():
    cycle = get_static_cycle("lunar_phase")
    ids = {b.boundary_id for b in cycle.boundaries}
    assert ids == {"new_moon", "first_quarter", "full_moon", "last_quarter"}


def test_single_zodiac_boundary_solver(t_j2000: float):
    resolver = EventResolver()
    ev = resolver.solve_next_event("solar_zodiac", "aries_ingress", t_j2000, direction=1.0)
    assert ev.cycle_id == "solar_zodiac"
    assert ev.boundary_id == "aries_ingress"
    assert ev.mayan_atomic_s > t_j2000
    assert ev.residual_error is not None


def test_lunar_new_moon_sequence_monotonic(t_j2000: float):
    builder = CalendarV1Builder()
    events = builder.resolve_events("lunar_phase", "new_moon", t_j2000, 3)
    times = [e.mayan_atomic_s for e in events]
    assert len(times) == 3
    assert times == sorted(times)
    assert all(t2 - t1 > 25 * 86400 for t1, t2 in zip(times, times[1:]))


def test_seasonal_vernal_equinox_sequence(t_j2000: float):
    builder = CalendarV1Builder()
    events = builder.resolve_events("seasonal", "vernal_equinox", t_j2000, 2)
    assert len(events) == 2
    assert events[1].mayan_atomic_s > events[0].mayan_atomic_s
    assert events[0].boundary_id == "vernal_equinox"


def test_synthesizer_partitions_without_cosmology(t_j2000: float):
    builder = CalendarV1Builder()
    new_moons = builder.resolve_events("lunar_phase", "new_moon", t_j2000, 2)
    full_moons = builder.resolve_events("lunar_phase", "full_moon", t_j2000, 2)
    events = tuple(sorted(new_moons + full_moons, key=lambda e: e.mayan_atomic_s))
    registry = DynamicCycleIndexer().index({"lunar_phase": events})
    structure = CalendarProjector().project(registry)
    assert len(structure.intervals.get("lunar_phase", ())) >= 1
    assert len(structure.lunar_months) >= 1


def test_forbidden_scan_patterns_not_in_calendar_package():
    cal_root = Path(__file__).resolve().parents[1] / "CALENDAR"
    forbidden = (
        "extract_",
        "detect_",
        "_build_temporal_timeline",
        "mean synodic",
    )
    for path in cal_root.rglob("*.py"):
        if "legacy" in path.parts or "_archive" in path.parts:
            continue
        text = path.read_text(encoding="utf-8").lower()
        for token in forbidden:
            assert token not in text, f"{token} found in {path}"


def test_calendar_v1_builder_import():
    from CALENDAR import CalendarV1Builder, CALENDAR_MODEL_ID

    assert CALENDAR_MODEL_ID == "calendar_v1.0"
    assert CalendarV1Builder
