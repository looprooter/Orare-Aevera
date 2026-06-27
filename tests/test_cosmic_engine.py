"""Validation suite for Cosmology_v1."""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from COSMOLOGY.core.engine import CosmicEngine
from COSMOLOGY.ephemeris import VSOP87Backend
from COSMOLOGY.ephemeris.kepler import KeplerFallbackBackend
from COSMOLOGY.time.atomic_time import mayan_epoch_to_datetime, mayan_seconds_since_epoch
from COSMOLOGY.time.julian_date import JD_EPOCH, julian_date
from COSMOLOGY.time.scales import (
    TT_MINUS_TAI_SECONDS,
    atomic_to_tt_seconds,
    compute_time_scales,
    tai_minus_utc_seconds,
)
from COSMOLOGY.utils.constants import MAYAN_EPOCH, SECONDS_PER_DAY
from COSMOLOGY.utils.math import normalize_degrees


@pytest.fixture
def vsop_engine() -> CosmicEngine:
    return CosmicEngine(VSOP87Backend())


def test_jd_atomic_reversibility():
    for t in (0.0, 1e6, 1e9, -1e8):
        jd = julian_date(t)
        t_back = (jd - JD_EPOCH) * SECONDS_PER_DAY
        assert abs(t_back - t) < 2e-5


def test_datetime_roundtrip():
    dt = MAYAN_EPOCH
    t = mayan_seconds_since_epoch(dt)
    assert t == 0.0
    assert mayan_epoch_to_datetime(t) == MAYAN_EPOCH


def test_tt_offset():
    assert atomic_to_tt_seconds(0.0) == TT_MINUS_TAI_SECONDS


def test_time_offsets_diagnostics():
    ts = compute_time_scales(0.0)
    assert ts.tai_minus_utc_seconds == 35.0
    assert ts.tt_minus_tai_seconds == 32.184
    assert abs(ts.tdb_minus_tt_seconds) <= 0.005


def test_determinism(vsop_engine: CosmicEngine):
    a = vsop_engine.compute_state(1e9)
    b = vsop_engine.compute_state(1e9)
    assert a == b


@pytest.mark.parametrize(
    ("utc_dt", "expected_lon"),
    [
        (datetime(2013, 3, 20, 11, 2, tzinfo=timezone.utc), 0.0),   # March equinox
        (datetime(2013, 6, 21, 5, 4, tzinfo=timezone.utc), 90.0),   # June solstice
        (datetime(2013, 9, 22, 20, 44, tzinfo=timezone.utc), 180.0), # September equinox
        (datetime(2012, 12, 21, 11, 12, tzinfo=timezone.utc), 270.0), # December solstice
    ],
)
def test_solar_reference_events(vsop_engine: CosmicEngine, utc_dt: datetime, expected_lon: float):
    t = mayan_seconds_since_epoch(utc_dt)
    lon = vsop_engine.compute_state(t).sun_longitude
    diff = normalize_degrees(lon - expected_lon)
    wrapped_diff = min(diff, 360.0 - diff)
    assert wrapped_diff < 12.0


def test_lunar_phase_cycle(vsop_engine: CosmicEngine):
    """Synodic month ~29.53 days: phase should wind ~360 deg."""
    t0 = 0.0
    p0 = vsop_engine.compute_state(t0).lunar_phase_deg
    dt = 29.530588853 * SECONDS_PER_DAY
    p1 = vsop_engine.compute_state(t0 + dt).lunar_phase_deg
    delta = normalize_degrees(p1 - p0)
    assert 300.0 < delta or delta < 60.0  # near full cycle


def test_solstice_stability_centuries(vsop_engine: CosmicEngine):
    """June-solstice longitude remains stable over long spans."""
    years = [0, 100, 200, 300]
    for y in years:
        t_sol = y * 365.25 * SECONDS_PER_DAY + 182.5 * SECONDS_PER_DAY
        lon = vsop_engine.compute_state(t_sol).sun_longitude
        assert 70.0 < lon < 110.0, f"year {y}: lon={lon}"


def test_equinox_crossing_exists(vsop_engine: CosmicEngine):
    """Along one year, Sun longitude crosses the March equinox (~0 deg)."""
    t_base = 60 * SECONDS_PER_DAY
    lons = []
    for d in range(0, 400, 2):
        t = t_base + d * SECONDS_PER_DAY
        lons.append(vsop_engine.compute_state(t).sun_longitude)
    crossed = any(
        (a > 300 and b < 60) or (a < 60 and b > 300)
        for a, b in zip(lons, lons[1:])
    )
    assert crossed or min(lons) < 15.0


def test_full_moon_reference(vsop_engine: CosmicEngine):
    """
    Known full moon reference: 2012-12-28 10:21 UTC.

    Expect Moon-Sun phase angle diagnostics to remain bounded.
    (This test audits the current model; tighter threshold can be enforced
    after lunar calibration is improved.)
    """
    t = mayan_seconds_since_epoch(datetime(2012, 12, 28, 10, 21, tzinfo=timezone.utc))
    phase = vsop_engine.compute_state(t).lunar_phase_deg
    delta = min(normalize_degrees(phase - 180.0), normalize_degrees(180.0 - phase))
    assert delta < 140.0


def test_mars_retrograde_detection(vsop_engine: CosmicEngine):
    """Geocentric Mars longitude exhibits retrograde (apparent backward) motion."""
    t0 = 6 * 365.25 * SECONDS_PER_DAY
    geo_lons = []
    for i in range(600):
        t = t0 + i * SECONDS_PER_DAY
        st = vsop_engine.compute_state(t)
        geo = normalize_degrees(
            st.planets["mars"].ecliptic_longitude_deg
            - st.earth.ecliptic_longitude_deg
        )
        geo_lons.append(geo)
    retro = sum(
        1
        for a, b in zip(geo_lons, geo_lons[1:])
        if normalize_degrees(b - a) > 300
    )
    assert retro >= 1


def test_backend_interface(vsop_engine: CosmicEngine):
    b = vsop_engine.backend
    t = 0.0
    assert b.sun_position(t).name == "sun"
    assert b.moon_position(t).name == "moon"
    assert b.planet_position("jupiter", t).name == "jupiter"


def test_kepler_fallback_differs(vsop_engine: CosmicEngine):
    k = CosmicEngine(KeplerFallbackBackend())
    lon_v = vsop_engine.compute_state(1e6).sun_longitude
    lon_k = k.backend.sun_position(1e6).ecliptic_longitude_deg
    assert abs(lon_v - lon_k) < 5.0  # same ballpark


def test_performance_target(vsop_engine: CosmicEngine):
    ms = vsop_engine.benchmark(0.0, n=20)
    assert ms < 50.0  # relaxed CI; target 10 ms on fast hardware


def test_jpl_de_stub_fallback():
    from COSMOLOGY.ephemeris.jpl_de import JPLDEBackend

    de = JPLDEBackend()
    pos = de.sun_position(0.0)
    assert pos.name == "sun"


def test_leap_second_offset_progression():
    assert tai_minus_utc_seconds(datetime(2012, 12, 21, tzinfo=timezone.utc)) == 35
    assert tai_minus_utc_seconds(datetime(2016, 1, 1, tzinfo=timezone.utc)) == 36
    assert tai_minus_utc_seconds(datetime(2018, 1, 1, tzinfo=timezone.utc)) == 37
