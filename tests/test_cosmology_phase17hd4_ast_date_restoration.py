"""Phase 17H.D.4 — AST date restoration (Observatory presentation)."""

from __future__ import annotations

import pytest

from COSMOLOGY.core.engine import CosmicEngine
from COSMOLOGY.ephemeris.vsop87 import VSOP87Backend
from COSMOLOGY.output.pipeline import build_live_output
from COSMOLOGY.output.view_model.ast_oracle_time import resolve_ast_oracle_calendar
from COSMOLOGY.time.j2000 import tt_seconds_since_j2000


@pytest.fixture
def engine() -> CosmicEngine:
    return CosmicEngine(VSOP87Backend())


@pytest.fixture
def t_sample() -> float:
    return tt_seconds_since_j2000(0.0) + 86400.0 * 365.25 * 12.0


def test_ast_oracle_calendar_always_present_at_sample_epoch(
    engine: CosmicEngine,
    t_sample: float,
):
    astro = build_live_output(engine, t_sample).view_model.observatory["astronomy"]
    assert astro["phase"] == "17H.D.4"
    cal = astro["mayan_atomic"]["ast_oracle_calendar"]
    assert cal is not None
    assert cal["day"] >= 1
    assert 1 <= cal["month"] <= 12
    assert cal["year"] >= 0


def test_ast_oracle_calendar_matches_resolver(engine: CosmicEngine, t_sample: float):
    live = build_live_output(engine, t_sample)
    t = live.direct.t
    expected = resolve_ast_oracle_calendar(t)
    assert expected is not None
    assert live.view_model.observatory["astronomy"]["mayan_atomic"]["ast_oracle_calendar"] == (
        expected.to_dict()
    )


def test_mayan_atomic_carries_independent_date_and_time_inputs(
    engine: CosmicEngine,
    t_sample: float,
):
    mayan = build_live_output(engine, t_sample).view_model.observatory["astronomy"]["mayan_atomic"]
    assert isinstance(mayan["ast_mayan_atomic_s"], float)
    cal = mayan["ast_oracle_calendar"]
    assert isinstance(cal, dict)
    assert set(cal.keys()) == {"day", "month", "year"}
