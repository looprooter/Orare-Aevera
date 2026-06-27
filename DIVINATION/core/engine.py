"""Divination engine interface (Phase 8 skeleton)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

from DIVINATION.core.state import DivinationState

if TYPE_CHECKING:
    from CALENDAR.core.state import CalendarState
    from COSMOLOGY.core.state import CosmicState


class DivinationEngine(ABC):
    """
    Pluggable meaning layer.

    Multiple engines may coexist (Western, Vedic, native symbolic, scientific)
    on the same CosmicState + CalendarState.
    """

    @property
    @abstractmethod
    def system_id(self) -> str:
        ...

    @abstractmethod
    def interpret(
        self,
        cosmic: CosmicState,
        calendar: CalendarState | None = None,
    ) -> DivinationState:
        ...
