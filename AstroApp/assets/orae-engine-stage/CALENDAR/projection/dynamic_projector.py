"""Project indexed cycles into presentation structure — never calls COSMOLOGY."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from CALENDAR.indexer.dynamic.instances import DynamicCycleRegistry, LunarCycleInstance
from CALENDAR.indexer.dynamic.instances import EventInterval


@dataclass(frozen=True)
class CalendarStructure:
    """Presentation-ready calendar partitions from DynamicCycleRegistry."""

    calendar_model_id: str
    cosmology_version: str
    intervals: dict[str, tuple[EventInterval, ...]]
    lunar_months: tuple[LunarCycleInstance, ...]
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "calendar_model_id": self.calendar_model_id,
            "cosmology_version": self.cosmology_version,
            "intervals": {
                k: [i.to_dict() for i in v] for k, v in self.intervals.items()
            },
            "lunar_month_count": len(self.lunar_months),
            "metadata": self.metadata,
        }


class CalendarProjector:
    """Map DynamicCycleRegistry to CalendarStructure for UI/state layers."""

    def project(self, registry: DynamicCycleRegistry) -> CalendarStructure:
        return CalendarStructure(
            calendar_model_id=registry.calendar_model_id,
            cosmology_version=registry.cosmology_version,
            intervals=registry.intervals,
            lunar_months=registry.lunar_months,
            metadata={
                "source": "DYNAMIC_CYCLE_INDEXER",
                "solar_year_count": len(registry.solar_years),
                "zodiac_window_count": len(registry.zodiac_windows),
            },
        )
