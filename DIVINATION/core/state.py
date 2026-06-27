"""Divination state placeholder (Phase 8)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class DivinationState:
    """
    Human-facing meaning derived from CosmicState + CalendarState.

    Examples (future): Sun in Gemini, Moon Full, node crossing,
    Venus approaching perihelion, seasonal themes, symbolic labels.
    """

    system_id: str
    labels: tuple[str, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)
    placeholder: bool = True
