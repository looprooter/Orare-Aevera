"""
API-layer header enrichment — NOT part of UI canon.

Adds astronomical context labels to renderer output for backward-compatible API responses.
"""

from __future__ import annotations

from typing import Any

from CALENDAR.api.phase_event_enrichment import enrich_lunar_phase_event_timestamps
from CALENDAR.events.cycles.solar_zodiac import SIGN_NAMES
from CALENDAR.indexer.calendar.instances import CalendarRegistry
from CALENDAR.indexer.dynamic.instances import DynamicCycleRegistry
from CALENDAR.indexer.dynamic.lookup import calendar_solar_year_index_at


def _solar_year_month_number(sign: str) -> int:
    return SIGN_NAMES.index(sign.lower()) + 1


def enrich_month_panel(
    panel: dict[str, Any],
    dynamic_registry: DynamicCycleRegistry,
    calendar_registry: CalendarRegistry,
) -> dict[str, Any]:
    """Attach solar-year header and per-cell year index without altering grid structure."""
    idx = panel["zodiac_window_index"]
    if idx < 0 or idx >= len(dynamic_registry.zodiac_windows):
        return panel

    window = dynamic_registry.zodiac_windows[idx]
    start_s = panel["window"].get("start_mayan_atomic_s")
    if start_s is None:
        start_s = window.start.mayan_atomic_s

    year_index = calendar_solar_year_index_at(
        dynamic_registry,
        start_s,
        calendar_registry=calendar_registry,
    )
    sign = panel["window"].get("sign") or window.sign
    month_number = _solar_year_month_number(sign)
    sign_title = sign.capitalize()

    panel = dict(panel)
    panel["header"] = {
        **panel["header"],
        "calendar_solar_year_index": year_index,
        "solar_year_label": (
            f"Solar Year {year_index}" if year_index is not None else "Solar Year —"
        ),
        "month_number": month_number,
        "month_label": f"Month {month_number}",
        "zodiac_sign": sign,
        "zodiac_label": f"Zodiac {sign_title}",
    }
    panel["window"] = {
        **panel["window"],
        "cycle_index": window.cycle_index,
        "sign": sign,
        "start_mayan_atomic_s": window.start.mayan_atomic_s,
        "end_mayan_atomic_s": window.end.mayan_atomic_s,
    }

    enriched_weeks: list[dict] = []
    for week in panel["lunar_weeks"]:
        enriched_days = []
        for cell in week["days"]:
            if cell.get("is_padding"):
                enriched_days.append(cell)
                continue
            start = cell.get("start_mayan_atomic_s")
            cell = dict(cell)
            if start is not None:
                cell["calendar_solar_year_index"] = calendar_solar_year_index_at(
                    dynamic_registry,
                    start,
                    calendar_registry=calendar_registry,
                )
            enriched_days.append(cell)
        enriched_weeks.append({**week, "days": enriched_days})
    panel["lunar_weeks"] = enriched_weeks
    return enrich_lunar_phase_event_timestamps(panel, calendar_registry)
