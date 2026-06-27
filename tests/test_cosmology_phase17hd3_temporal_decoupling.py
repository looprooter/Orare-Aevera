"""Phase 17H.D.3 — Observatory temporal decoupling and metadata tests."""

from __future__ import annotations

import pytest

from COSMOLOGY.core.engine import CosmicEngine
from COSMOLOGY.ephemeris.vsop87 import VSOP87Backend
from COSMOLOGY.metadata import get_field_metadata, has_metadata
from COSMOLOGY.output.pipeline import build_live_output
from COSMOLOGY.output.view_model.ast_oracle_time import resolve_ast_oracle_calendar
from COSMOLOGY.time.j2000 import tt_seconds_since_j2000

TEMPORAL_FIELD_IDS = ("ast_oracle_time", "utc_iso", "julian_date")


@pytest.fixture
def engine() -> CosmicEngine:
    return CosmicEngine(VSOP87Backend())


@pytest.fixture
def t_sample() -> float:
    return tt_seconds_since_j2000(0.0) + 86400.0 * 365.25 * 12.0


def test_temporal_metadata_registry_entries():
    for field_id in TEMPORAL_FIELD_IDS:
        assert has_metadata(field_id), field_id
        meta = get_field_metadata(field_id)
        assert meta is not None
        assert meta["id"] == field_id
        assert meta["short_description"]
        assert meta["interpretation"]
        assert "astronomy" in meta["visible_in"]


def test_astronomy_mayan_atomic_includes_oracle_calendar(
    engine: CosmicEngine,
    t_sample: float,
):
    astro = build_live_output(engine, t_sample).view_model.observatory["astronomy"]
    assert astro["phase"] == "17H.D.4"
    mayan = astro["mayan_atomic"]
    assert "ast_oracle_calendar" in mayan
    cal = mayan["ast_oracle_calendar"]
    assert cal is not None
    assert isinstance(cal["day"], int)
    assert isinstance(cal["month"], int)
    assert 1 <= cal["month"] <= 12
    assert isinstance(cal["year"], int)


def test_resolve_ast_oracle_calendar_matches_view_model(
    engine: CosmicEngine,
    t_sample: float,
):
    live = build_live_output(engine, t_sample)
    t = live.direct.t
    curated = resolve_ast_oracle_calendar(t)
    assert curated is not None
    vm_cal = live.view_model.observatory["astronomy"]["mayan_atomic"]["ast_oracle_calendar"]
    assert vm_cal == curated.to_dict()


def test_mayan_atomic_panel_field_order_unchanged(engine: CosmicEngine, t_sample: float):
    mayan = build_live_output(engine, t_sample).view_model.observatory["astronomy"]["mayan_atomic"]
    keys = list(mayan.keys())
    assert keys[:2] == ["ast_mayan_atomic_s", "ast_oracle_calendar"]
    for field_id in ("utc_iso", "julian_date", "tt_seconds_since_j2000"):
        assert field_id in mayan
