"""AnchorMap — frozen SI-day containment assignments (Phase 11.3)."""

from __future__ import annotations

from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Literal

AnchorEventType = Literal["solar", "seasonal", "lunar"]


@dataclass(frozen=True)
class AnchorRecord:
    """
    One cosmological event resolved to an SI-day interval by containment only.

    Anchor layer fields only — no proximity-match or structural optimization metadata.
    """

    event_type: AnchorEventType
    boundary_id: str
    timestamp_mayan_atomic_s: float
    si_day_interval_id: int
    si_day_interval_start_mayan_atomic_s: float
    si_day_interval_end_mayan_atomic_s: float
    phase_label: str | None = None


@dataclass(frozen=True)
class FrozenAnchorMap:
    """Immutable anchor assignments — read-only input to the structural layer."""

    records: tuple[AnchorRecord, ...] = ()
    metadata: MappingProxyType[str, Any] = field(
        default_factory=lambda: MappingProxyType({})
    )

    def __post_init__(self) -> None:
        if not isinstance(self.metadata, MappingProxyType):
            object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))

    @property
    def seasonal_records(self) -> tuple[AnchorRecord, ...]:
        return tuple(r for r in self.records if r.event_type == "seasonal")

    @property
    def lunar_records(self) -> tuple[AnchorRecord, ...]:
        return tuple(r for r in self.records if r.event_type == "lunar")

    @property
    def solar_records(self) -> tuple[AnchorRecord, ...]:
        return tuple(r for r in self.records if r.event_type == "solar")

    def to_dict(self) -> dict[str, Any]:
        return {
            "metadata": dict(self.metadata),
            "records": [r.__dict__ for r in self.records],
            "frozen": True,
        }


# Backward-compatible alias
AnchorMap = FrozenAnchorMap
