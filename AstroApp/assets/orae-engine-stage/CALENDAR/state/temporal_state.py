"""Final calendar output — no physics, no inference."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from CALENDAR.projection.dynamic_projector import CalendarStructure


@dataclass(frozen=True)
class TemporalPosition:
    """Current position within derived calendar structure at one instant."""

    mayan_atomic_s: float
    calendar_model_id: str
    cosmology_version: str
    active_solar_sign: str | None = None
    active_season: str | None = None
    lunar_phase_label: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class TemporalState:
    """UI-ready calendar snapshot at a query instant."""

    position: TemporalPosition
    structure: CalendarStructure
    placeholder: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "position": {
                "mayan_atomic_s": self.position.mayan_atomic_s,
                "calendar_model_id": self.position.calendar_model_id,
                "cosmology_version": self.position.cosmology_version,
                "active_solar_sign": self.position.active_solar_sign,
                "active_season": self.position.active_season,
                "lunar_phase_label": self.position.lunar_phase_label,
                "metadata": self.position.metadata,
            },
            "structure": self.structure.to_dict(),
            "placeholder": self.placeholder,
        }
