"""
Phase 12 — compiled SWAS + projection cache.

SWAS and panel projection are deterministic for a fixed indexer + event graph +
calendar engine version. This module memoizes that compile step so UI paths reuse
one SwasWeekModel instead of rebuilding per request.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from CALENDAR.models.versioning import (
    CALENDAR_ENGINE_VERSION,
    COSMOLOGY_ENGINE_ID,
    EVENT_GRAPH_ID,
    SWAS_RECONCILER_VERSION,
)
from CALENDAR.projection.panel_projection import PanelProjectionMap, build_panel_projection
from CALENDAR.swas_reconciler.v3_ecl import EclProjectionModel, apply_swas_v3_ecl
from CALENDAR.swas_reconciler.week_builder import SwasWeekModel, build_swas_week_model

if TYPE_CHECKING:
    from collections.abc import Mapping

    from CALENDAR.events.resolver.event_definition import BoundaryEvent
    from CALENDAR.indexer.calendar.instances import CalendarRegistry
    from CALENDAR.state.cache import CalendarCache


def _indexer_fingerprint(calendar_registry: CalendarRegistry) -> str:
    meta = calendar_registry.metadata or {}
    payload = {
        "spec_id": calendar_registry.calendar_spec_id,
        "indexer": meta.get("indexer"),
        "day_count": len(calendar_registry.calendar_days),
        "week_count": len(calendar_registry.lunar_weeks),
        "first_day": (
            calendar_registry.calendar_days[0].start_mayan_atomic_s
            if calendar_registry.calendar_days
            else None
        ),
        "last_day": (
            calendar_registry.calendar_days[-1].end_mayan_atomic_s
            if calendar_registry.calendar_days
            else None
        ),
    }
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, default=str).encode()
    ).hexdigest()[:16]


def _event_graph_fingerprint(event_graphs: Mapping[str, tuple]) -> str:
    counts = {k: len(v) for k, v in sorted(event_graphs.items())}
    ends = {
        k: (v[-1].mayan_atomic_s if v else None)
        for k, v in sorted(event_graphs.items())
    }
    payload = {"counts": counts, "ends": ends, "graph_id": EVENT_GRAPH_ID}
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, default=str).encode()
    ).hexdigest()[:16]


def compiled_cache_key(
    calendar_registry: CalendarRegistry,
    event_graphs: Mapping[str, tuple],
    *,
    cosmology_version: str = COSMOLOGY_ENGINE_ID,
    event_graph_version: str = EVENT_GRAPH_ID,
    calendar_engine_version: int = CALENDAR_ENGINE_VERSION,
    swas_reconciler_version: str = SWAS_RECONCILER_VERSION,
) -> str:
    """Stable compile key — SWAS runs once per unique key."""
    parts = (
        cosmology_version,
        event_graph_version,
        str(calendar_engine_version),
        swas_reconciler_version,
        _indexer_fingerprint(calendar_registry),
        _event_graph_fingerprint(event_graphs),
    )
    return hashlib.sha256("|".join(parts).encode()).hexdigest()


@dataclass
class CompiledCalendarCache:
    """Memoized SWAS compile + global panel projection for one cache key."""

    cache_key: str
    swas_model: SwasWeekModel
    panel_projection: PanelProjectionMap
    ecl_model: EclProjectionModel
    zodiac_window_indices: tuple[int, ...] = field(default_factory=tuple)


def build_compiled_cache(
    calendar_registry: CalendarRegistry,
    event_graphs: Mapping[str, tuple],
    *,
    cosmology_version: str = COSMOLOGY_ENGINE_ID,
) -> CompiledCalendarCache:
    """Run SWAS + ECL + panel projection once."""
    key = compiled_cache_key(
        calendar_registry,
        event_graphs,
        cosmology_version=cosmology_version,
    )
    swas_model = build_swas_week_model(calendar_registry.calendar_days, event_graphs)
    ecl_model = apply_swas_v3_ecl(swas_model)
    indices = tuple(
        sorted({d.zodiac_window_index for d in calendar_registry.calendar_days})
    )
    panel_projection = build_panel_projection(
        calendar_registry,
        indices,
        event_graphs,
        swas_model=swas_model,
        ecl_model=ecl_model,
    )
    return CompiledCalendarCache(
        cache_key=key,
        swas_model=swas_model,
        panel_projection=panel_projection,
        ecl_model=ecl_model,
        zodiac_window_indices=indices,
    )


def get_compiled_cache(cache: CalendarCache) -> CompiledCalendarCache:
    """Return attached compiled cache or build and attach it."""
    compiled = getattr(cache, "compiled", None)
    if compiled is not None:
        return compiled
    calendar = cache.calendar_registry
    assert calendar is not None
    compiled = build_compiled_cache(
        calendar,
        cache.event_graphs,
        cosmology_version=cache.cosmology_version,
    )
    cache.compiled = compiled  # type: ignore[attr-defined]
    return compiled
