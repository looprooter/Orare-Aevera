"""Phase 8 subsystem boundaries — import and DATA layout smoke tests."""

from __future__ import annotations

from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]


def test_data_layer_layout() -> None:
    for name in ("reference", "horizons", "validation", "audits", "stability"):
        assert (REPO / "DATA" / name).is_dir(), f"missing DATA/{name}"


def test_calendar_pipeline_importable() -> None:
    from CALENDAR import CalendarV1Builder, CALENDAR_MODEL_ID, EventResolver
    from CALENDAR.state import TemporalState
    from CALENDAR.events.cycles import get_static_cycle

    assert CALENDAR_MODEL_ID == "calendar_v1.0"
    assert CalendarV1Builder
    assert EventResolver
    assert TemporalState
    assert get_static_cycle("seasonal")


def test_divination_skeleton_importable() -> None:
    from DIVINATION.core.engine import DivinationEngine
    from DIVINATION.core.state import DivinationState

    assert DivinationState(system_id="scientific").placeholder is True
    assert DivinationEngine


def test_cosmology_models_registry() -> None:
    reg = REPO / "COSMOLOGY" / "models" / "registry.json"
    assert reg.exists()


def test_data_paths_resolve_horizons() -> None:
    from DATA.paths import paths

    p = paths.horizons / "horizons_j2000.json"
    if not p.exists():
        pytest.skip("Horizons reference not fetched")
    assert p.is_file()
