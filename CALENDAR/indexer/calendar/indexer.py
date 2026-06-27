"""CALENDAR_INDEXER — assign calendar structure from astronomical registry + specifier."""

from __future__ import annotations

from CALENDAR.indexer.calendar.anchor_map import FrozenAnchorMap
from CALENDAR.indexer.calendar.instances import CalendarRegistry
from CALENDAR.indexer.calendar.structure import (
    build_calendar_structure_anchor_first,
    build_epoch_segment,
)
from CALENDAR.indexer.calendar.validation import validate_calendar_structure
from CALENDAR.specifier import CalendarSpecification, DEFAULT_SPECIFICATION
from CALENDAR.indexer.dynamic.instances import DynamicCycleRegistry
from CALENDAR.events.resolver.event_definition import BoundaryEvent


class CalendarIndexer:
    """
    Sole calendar structure builder — anchor containment pipeline (Phase 11.3).

    Phase 1: SI-day containment → frozen AnchorMap
    Phase 2: phase-interval lunar week truth (read-only AnchorMap; no display splitting)
    """

    INDEXER_ID = "calendar_indexer_v6_truth_layer"

    def __init__(self, specification: CalendarSpecification | None = None) -> None:
        self._spec = specification or DEFAULT_SPECIFICATION
        self._last_anchor_map: FrozenAnchorMap | None = None

    @property
    def specification(self) -> CalendarSpecification:
        return self._spec

    @property
    def last_anchor_map(self) -> FrozenAnchorMap | None:
        """Frozen AnchorMap from the most recent index() call."""
        return self._last_anchor_map

    def index(
        self,
        dynamic_registry: DynamicCycleRegistry,
        event_graphs: dict[str, tuple[BoundaryEvent, ...]],
        *,
        specification: CalendarSpecification | None = None,
    ) -> CalendarRegistry:
        spec = specification or self._spec
        seasonal = event_graphs.get("seasonal", ())

        calendar_days, lunar_weeks, frozen_map = build_calendar_structure_anchor_first(
            dynamic_registry.zodiac_windows,
            event_graphs,
            spec,
        )
        self._last_anchor_map = frozen_map

        from CALENDAR.indexer.calendar.anchor_first import measure_structural_compliance

        compliance = measure_structural_compliance(calendar_days, frozen_map)

        registry = CalendarRegistry(
            calendar_spec_id=spec.spec_id,
            cosmology_version=dynamic_registry.cosmology_version,
            legacy_calendar_model_id=dynamic_registry.calendar_model_id,
            calendar_days=calendar_days,
            lunar_weeks=lunar_weeks,
            epoch_segment=build_epoch_segment(seasonal) if seasonal else None,
            metadata={
                "indexer": self.INDEXER_ID,
                "spec_id": spec.spec_id,
                "anchor_map": frozen_map.to_dict(),
                "seasonal_anchor_compliance": compliance["seasonal_anchor_compliance"],
                "lunar_anchor_compliance": compliance["lunar_anchor_compliance"],
            },
        )

        validate_calendar_structure(registry, spec)
        return registry
