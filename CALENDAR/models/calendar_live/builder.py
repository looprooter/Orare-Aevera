"""
calendar_live — dev-mode calendar engine (Phase 12).

Recomputes indexer + SWAS + projection on demand. Used for development and
artifact compilation. Production UI may load frozen artifacts instead.
"""

from __future__ import annotations

from pathlib import Path
from typing import Callable

from CALENDAR.indexer.calendar import CalendarIndexer
from CALENDAR.indexer.dynamic import DynamicCycleIndexer
from CALENDAR.events.graphs.storage import (
    graphs_package_root,
    read_event_graph,
    write_event_graph,
    write_registry,
)
from CALENDAR.events.resolver.event_definition import BoundaryEvent
from CALENDAR.events.resolver.resolver import EventResolver, default_state_fn
from CALENDAR.models.versioning import (
    COSMOLOGY_ENGINE_ID,
    LEGACY_CALENDAR_MODEL_ID,
)
from CALENDAR.projection.dynamic_projector import CalendarProjector
from CALENDAR.state.cache import CalendarCache
from CALENDAR.state.compiled_cache import build_compiled_cache
from CALENDAR.state.graph_position import temporal_position_from_cache
from CALENDAR.state.temporal_state import TemporalState
from COSMOLOGY.core.state import CosmicState

CALENDAR_MODEL_ID = LEGACY_CALENDAR_MODEL_ID
COSMOLOGY_VERSION = COSMOLOGY_ENGINE_ID
PRIMARY_CYCLES = ("seasonal", "lunar_phase", "solar_zodiac")

_SOLVE_EPSILON_S = 1.0


class CalendarLiveEngine:
    """
    Live calendar engine — full pipeline recomputation.

    EVENT_GRAPHS → DynamicCycleIndexer → CalendarIndexer → (lazy) SWAS compile
    """

    def __init__(
        self,
        state_at: Callable[[float], CosmicState] | None = None,
        *,
        graphs_base: Path | None = None,
        event_graph_id: str | None = None,
    ) -> None:
        self._state_at = state_at or default_state_fn()
        self._resolver = EventResolver(self._state_at)
        self._indexer = DynamicCycleIndexer()
        self._calendar_indexer = CalendarIndexer()
        self._graphs_base = graphs_base
        self._event_graph_id = event_graph_id
        self._projector = CalendarProjector()

    def _resolved_event_graph_id(self) -> str:
        if self._event_graph_id is not None:
            return self._event_graph_id
        from CALENDAR.events.graphs.lifecycle import resolve_current_event_graph_id

        return resolve_current_event_graph_id(
            base=self._graphs_base or graphs_package_root()
        )

    def solve_next_event(
        self,
        cycle_id: str,
        boundary_id: str,
        t_after: float,
        *,
        direction: float = 1.0,
    ) -> BoundaryEvent:
        return self._resolver.solve_next_event(
            cycle_id, boundary_id, t_after, direction=direction
        )

    def resolve_events(
        self,
        cycle_id: str,
        boundary_id: str,
        t_start: float,
        count: int,
        *,
        direction: float = 1.0,
    ) -> tuple[BoundaryEvent, ...]:
        events: list[BoundaryEvent] = []
        t_cursor = t_start
        for _ in range(count):
            ev = self._resolver.solve_next_event(
                cycle_id,
                boundary_id,
                t_cursor,
                direction=direction,
            )
            events.append(ev)
            t_cursor = ev.mayan_atomic_s + _SOLVE_EPSILON_S * direction
        return tuple(events)

    def persist_graph(
        self,
        cycle_id: str,
        events: tuple[BoundaryEvent, ...],
    ) -> Path:
        base = self._graphs_base or graphs_package_root()
        return write_event_graph(
            cycle_id,
            events,
            base=base,
            calendar_model_id=CALENDAR_MODEL_ID,
        )

    def load_graph(self, cycle_id: str) -> tuple[BoundaryEvent, ...]:
        base = self._graphs_base or graphs_package_root()
        return read_event_graph(
            cycle_id,
            base=base,
            event_graph_id=self._resolved_event_graph_id(),
        )

    def load_primary_graphs(self) -> dict[str, tuple[BoundaryEvent, ...]]:
        return {cid: self.load_graph(cid) for cid in PRIMARY_CYCLES}

    def load_cache_from_graphs(
        self,
        event_graphs: dict[str, tuple[BoundaryEvent, ...]] | None = None,
        *,
        precompile_swas: bool = False,
    ) -> CalendarCache:
        graphs = event_graphs if event_graphs is not None else self.load_primary_graphs()
        return self.build_cache(graphs, precompile_swas=precompile_swas)

    def load_or_resolve(
        self,
        cycle_id: str,
        boundary_id: str,
        t_start: float,
        count: int,
        *,
        use_cache: bool = True,
    ) -> tuple[BoundaryEvent, ...]:
        base = self._graphs_base or graphs_package_root()
        graph_id = self._resolved_event_graph_id()
        if use_cache:
            try:
                return read_event_graph(
                    cycle_id,
                    base=base,
                    event_graph_id=graph_id,
                )
            except FileNotFoundError:
                pass
        events = self.resolve_events(cycle_id, boundary_id, t_start, count)
        self.persist_graph(cycle_id, events)
        return events

    def build_cache(
        self,
        event_graphs: dict[str, tuple[BoundaryEvent, ...]],
        *,
        precompile_swas: bool = False,
    ) -> CalendarCache:
        dynamic_registry = self._indexer.index(
            event_graphs,
            cosmology_version=COSMOLOGY_VERSION,
            calendar_model_id=CALENDAR_MODEL_ID,
        )
        calendar_registry = self._calendar_indexer.index(dynamic_registry, event_graphs)
        structure = self._projector.project(dynamic_registry)
        cache = CalendarCache(
            calendar_model_id=CALENDAR_MODEL_ID,
            cosmology_version=COSMOLOGY_VERSION,
            event_graphs=event_graphs,
            dynamic_registry=dynamic_registry,
            calendar_registry=calendar_registry,
            structure=structure,
        )
        if precompile_swas:
            cache.compiled = build_compiled_cache(calendar_registry, event_graphs)
        return cache

    def temporal_state_at(
        self,
        cache: CalendarCache,
        mayan_atomic_s: float,
    ) -> TemporalState:
        assert cache.structure is not None
        assert cache.dynamic_registry is not None
        position = temporal_position_from_cache(cache, mayan_atomic_s)
        return TemporalState(position=position, structure=cache.structure)

    def finalize_registry(self, cycle_ids: tuple[str, ...]) -> Path:
        base = self._graphs_base or graphs_package_root()
        return write_registry(
            cycle_ids,
            base=base,
            calendar_model_id=CALENDAR_MODEL_ID,
        )


# Backward-compatible alias (Phase 3–11 tests and metadata)
CalendarV1Builder = CalendarLiveEngine
