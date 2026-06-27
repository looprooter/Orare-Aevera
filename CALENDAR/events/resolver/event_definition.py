"""Boundary event record — output of EVENT_RESOLVER only."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

RESOLVER_VERSION = "1.0.0"


@dataclass(frozen=True)
class BoundaryEvent:
    """Exact timestamp where a static cycle boundary condition is satisfied."""

    event_type: str
    cycle_id: str
    boundary_id: str
    mayan_atomic_s: float
    residual_error: float
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "event_type": self.event_type,
            "cycle_id": self.cycle_id,
            "boundary_id": self.boundary_id,
            "mayan_atomic_s": self.mayan_atomic_s,
            "residual_error": self.residual_error,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> BoundaryEvent:
        return cls(
            event_type=str(data["event_type"]),
            cycle_id=str(data["cycle_id"]),
            boundary_id=str(data["boundary_id"]),
            mayan_atomic_s=float(data["mayan_atomic_s"]),
            residual_error=float(data.get("residual_error", 0.0)),
            metadata=dict(data.get("metadata") or {}),
        )
