"""
AST calendar date resolution — public CALENDAR query surface (Phase 18D.4).

Resolves Aevaran day/month/year at a Mayan Atomic instant without exposing
registry or indexer types to COSMOLOGY consumers.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from CALENDAR.events.cycles.solar_zodiac import SIGN_NAMES
from CALENDAR.indexer.calendar.lookup import calendar_day_containing
from CALENDAR.indexer.dynamic.lookup import calendar_solar_year_index_at

if TYPE_CHECKING:
    from CALENDAR.provider.artifact_loader import FrozenArtifactBundle
    from CALENDAR.state.cache import CalendarCache


@dataclass(frozen=True)
class AstCalendarDate:
    day: int
    month: int
    year: int

    def to_dict(self) -> dict[str, int]:
        return {"day": self.day, "month": self.month, "year": self.year}


def _month_from_sign(sign: str | None) -> int | None:
    if not sign:
        return None
    try:
        return SIGN_NAMES.index(sign.lower()) + 1
    except ValueError:
        return None


def resolve_ast_calendar_live(
    cache: CalendarCache,
    mayan_atomic_s: float,
) -> AstCalendarDate | None:
    """Live pipeline — indexer registries via CalendarCache (CALENDAR-internal)."""
    calendar = cache.calendar_registry
    dynamic = cache.dynamic_registry
    if calendar is None or dynamic is None:
        return None

    day = calendar_day_containing(calendar, mayan_atomic_s)
    if day is None:
        return None

    month = _month_from_sign(day.zodiac_sign)
    if month is None:
        return None

    year = calendar_solar_year_index_at(
        dynamic,
        mayan_atomic_s,
        calendar_registry=calendar,
    )
    if year is None:
        return None

    return AstCalendarDate(day=day.day_ordinal, month=month, year=year)


def _cell_containing_in_panel(
    panel: dict[str, Any],
    mayan_atomic_s: float,
) -> dict[str, Any] | None:
    for week in panel.get("lunar_weeks", []):
        for cell in week.get("days", []):
            if cell.get("is_padding"):
                continue
            start = cell.get("start_mayan_atomic_s")
            end = cell.get("end_mayan_atomic_s")
            if start is None or end is None:
                continue
            if start <= mayan_atomic_s < end:
                return cell
    return None


def _cell_containing_in_panels(
    month_panels: dict[int, dict[str, Any]],
    mayan_atomic_s: float,
) -> dict[str, Any] | None:
    for zw in sorted(month_panels):
        cell = _cell_containing_in_panel(month_panels[zw], mayan_atomic_s)
        if cell is not None:
            return cell
    return None


def resolve_ast_calendar_frozen(
    bundle: FrozenArtifactBundle,
    mayan_atomic_s: float,
) -> AstCalendarDate | None:
    """Artifact pipeline — frozen temporal index + month panel cells only."""
    from CALENDAR.provider.artifact_loader import frozen_graph_lookup

    lookup = frozen_graph_lookup(
        bundle.temporal_index,
        bundle.event_graphs(),
        mayan_atomic_s,
    )
    year = lookup.get("calendar_solar_year_index")
    if year is None:
        return None

    cell = _cell_containing_in_panels(bundle.month_panels, mayan_atomic_s)
    if cell is None:
        return None

    day_ordinal = cell.get("day_ordinal")
    if day_ordinal is None:
        return None

    sign = cell.get("zodiac_sign") or lookup.get("zodiac_sign")
    month = _month_from_sign(sign)
    if month is None:
        return None

    return AstCalendarDate(day=int(day_ordinal), month=month, year=int(year))
