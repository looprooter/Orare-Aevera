"""Precomputed calendar horizon cache — read-only views over EVENT_GRAPHS."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, TYPE_CHECKING

from CALENDAR.indexer.calendar.instances import CalendarRegistry
from CALENDAR.projection.dynamic_projector import CalendarStructure
from CALENDAR.indexer.dynamic.instances import DynamicCycleRegistry
from CALENDAR.events.resolver.event_definition import BoundaryEvent

if TYPE_CHECKING:
    from CALENDAR.state.compiled_cache import CompiledCalendarCache


@dataclass
class CalendarCache:
    """
    In-memory cache of event graphs, indexed registry, and projected structure.
    """

    calendar_model_id: str
    cosmology_version: str
    event_graphs: dict[str, tuple[BoundaryEvent, ...]] = field(default_factory=dict)
    dynamic_registry: DynamicCycleRegistry | None = None
    calendar_registry: CalendarRegistry | None = None
    structure: CalendarStructure | None = None
    compiled: CompiledCalendarCache | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "calendar_model_id": self.calendar_model_id,
            "cosmology_version": self.cosmology_version,
            "cycle_ids": sorted(self.event_graphs.keys()),
            "event_counts": {k: len(v) for k, v in self.event_graphs.items()},
            "has_dynamic_registry": self.dynamic_registry is not None,
            "has_calendar_registry": self.calendar_registry is not None,
            "has_structure": self.structure is not None,
            "has_compiled": self.compiled is not None,
        }
