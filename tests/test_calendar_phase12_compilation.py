"""Phase 12 — compiled cache and artifact mode tests."""

from __future__ import annotations

import time

from CALENDAR.api import CalendarQueryAPI
from CALENDAR.models.versioning import DEFAULT_ARTIFACT_ID
from CALENDAR.state.compiled_cache import get_compiled_cache


def test_live_mode_compiles_swas_once():
    api = CalendarQueryAPI(mode="live")
    cache = api.cache
    assert cache.compiled is None
    api.month_panel(42)
    compiled = get_compiled_cache(cache)
    assert compiled.swas_model is not None
    assert len(compiled.swas_model.weeks) > 0
    # second panel reuses same compile key
    key_before = compiled.cache_key
    api.month_panel(0)
    assert get_compiled_cache(cache).cache_key == key_before


def test_artifact_mode_skips_swas_rebuild():
    api = CalendarQueryAPI(mode="artifact", artifact_id=DEFAULT_ARTIFACT_ID)
    t0 = time.perf_counter()
    panel = api.month_panel(42)
    elapsed = time.perf_counter() - t0
    assert panel["zodiac_window_index"] == 42
    assert api.registry_summary()["mode"] == "artifact"
    assert elapsed < 2.0
