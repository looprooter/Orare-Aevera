"""
Phase 17 — lunar phase event timestamp passthrough (API / projection boundary).

Maps frozen anchor-map event timestamps onto month-panel cells for Day Inspector.
Does not modify indexer, SWAS, or event graphs.
"""

from __future__ import annotations

from typing import Any

from CALENDAR.indexer.calendar.anchor_map import AnchorRecord, FrozenAnchorMap
from CALENDAR.indexer.calendar.instances import CalendarRegistry
from CALENDAR.specifier.ALIGNMENT_SPECIFIER.alignment_rules import (
    LUNAR_WEEK_ANCHOR_BOUNDARY_IDS,
    LUNAR_WEEK_ANCHOR_LABELS,
)

_BOUNDARY_TO_LABEL: dict[str, str] = {
    "new_moon": "New Moon",
    "first_quarter": "First Quarter",
    "full_moon": "Full Moon",
    "last_quarter": "Last Quarter",
}


def load_frozen_anchor_map(calendar_registry: CalendarRegistry) -> FrozenAnchorMap:
    raw = calendar_registry.metadata.get("anchor_map")
    if not raw or not isinstance(raw, dict):
        return FrozenAnchorMap()
    records = tuple(
        AnchorRecord(
            event_type=entry["event_type"],
            boundary_id=entry["boundary_id"],
            timestamp_mayan_atomic_s=entry["timestamp_mayan_atomic_s"],
            si_day_interval_id=entry["si_day_interval_id"],
            si_day_interval_start_mayan_atomic_s=entry[
                "si_day_interval_start_mayan_atomic_s"
            ],
            si_day_interval_end_mayan_atomic_s=entry[
                "si_day_interval_end_mayan_atomic_s"
            ],
            phase_label=entry.get("phase_label"),
        )
        for entry in raw.get("records", ())
        if isinstance(entry, dict) and entry.get("event_type") == "lunar"
    )
    return FrozenAnchorMap(records=records, metadata=raw.get("metadata", {}))


def _record_phase_label(record: AnchorRecord) -> str | None:
    if record.phase_label:
        return record.phase_label
    return _BOUNDARY_TO_LABEL.get(record.boundary_id)


def lunar_phase_event_timestamp_for_cell(
    cell: dict[str, Any],
    lunar_records: tuple[AnchorRecord, ...],
) -> float | None:
    """
    Event-graph timestamp for a quarter-phase label on this SI-day cell.

    Match: anchor label on cell + event timestamp contained in [start, end).
    """
    label = cell.get("lunar_phase_label")
    if not label or label not in LUNAR_WEEK_ANCHOR_LABELS:
        return None
    start = cell.get("start_mayan_atomic_s")
    end = cell.get("end_mayan_atomic_s")
    if start is None or end is None:
        return None
    for record in lunar_records:
        if record.boundary_id not in LUNAR_WEEK_ANCHOR_BOUNDARY_IDS:
            continue
        if _record_phase_label(record) != label:
            continue
        ts = record.timestamp_mayan_atomic_s
        if start <= ts < end:
            return ts
    return None


def enrich_lunar_phase_event_timestamps(
    panel: dict[str, Any],
    calendar_registry: CalendarRegistry,
) -> dict[str, Any]:
    """Attach lunar_phase_event_mayan_atomic_s to each non-padding cell."""
    frozen = load_frozen_anchor_map(calendar_registry)
    lunar_records = frozen.lunar_records
    if not lunar_records:
        return panel

    enriched_weeks: list[dict[str, Any]] = []
    for week in panel["lunar_weeks"]:
        enriched_days = []
        for cell in week["days"]:
            if cell.get("is_padding"):
                enriched_days.append(cell)
                continue
            cell = dict(cell)
            if cell.get("lunar_phase_event_mayan_atomic_s") is None:
                ts = lunar_phase_event_timestamp_for_cell(cell, lunar_records)
                if ts is not None:
                    cell["lunar_phase_event_mayan_atomic_s"] = ts
            enriched_days.append(cell)
        enriched_weeks.append({**week, "days": enriched_days})

    panel = dict(panel)
    panel["lunar_weeks"] = enriched_weeks
    return panel
