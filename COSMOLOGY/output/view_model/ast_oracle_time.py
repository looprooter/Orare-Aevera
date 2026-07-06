"""
AST calendar date curation for Observatory — presentation only (Phase 18A.1 / 18D.4).

Resolves Aevaran calendar day/month/year at the same Mayan Atomic instant as the
cosmology pipeline. Clock formatting remains client-side from ast_mayan_atomic_s.

Phase 18D.4: calendar resolution is delegated to CalendarQueryAPI.ast_calendar_at —
COSMOLOGY does not access registry, cache, or indexer modules.

Phase 18D.5B: acquires CalendarQueryAPI via CALENDAR.runtime.get_calendar_api.
Phase 5F: Pyodide runtime omits CALENDAR — resolver returns None unless injected.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

AstCalendarPayload = dict[str, int]
AstCalendarResolver = Callable[[float], AstCalendarPayload | None]

_calendar_resolver: AstCalendarResolver | None = None


@dataclass(frozen=True)
class AstOracleCalendar:
    day: int
    month: int
    year: int

    def to_dict(self) -> dict[str, int]:
        return {"day": self.day, "month": self.month, "year": self.year}


def set_ast_calendar_resolver(resolver: AstCalendarResolver | None) -> None:
    """Inject WASM calendar.ast snapshot resolver for Pyodide live output."""
    global _calendar_resolver
    _calendar_resolver = resolver


def _resolve_calendar_payload(mayan_atomic_s: float) -> AstCalendarPayload | None:
    if _calendar_resolver is not None:
        return _calendar_resolver(mayan_atomic_s)
    try:
        from CALENDAR.runtime import get_calendar_api
    except ImportError:
        return None
    return get_calendar_api().ast_calendar_at(mayan_atomic_s)


def resolve_ast_oracle_calendar(mayan_atomic_s: float) -> AstOracleCalendar | None:
    """Aevaran calendar d/m/y components for a Mayan Atomic instant."""
    payload = _resolve_calendar_payload(mayan_atomic_s)
    if payload is None:
        return None
    return AstOracleCalendar(
        day=payload["day"],
        month=payload["month"],
        year=payload["year"],
    )
