"""Phase 17 — lunar phase event timestamp passthrough on month panel cells."""

from __future__ import annotations

from CALENDAR.api.phase_event_enrichment import (
    enrich_lunar_phase_event_timestamps,
    lunar_phase_event_timestamp_for_cell,
    load_frozen_anchor_map,
)
from CALENDAR.provider import create_calendar_provider
from CALENDAR.specifier.ALIGNMENT_SPECIFIER.alignment_rules import LUNAR_WEEK_ANCHOR_LABELS
from CALENDAR.models.calendar_version import CalendarVersion
from CALENDAR.models.versioning import DEFAULT_ARTIFACT_ID


def _live_provider():
    return create_calendar_provider(
        mode="live",
        version=CalendarVersion.from_artifact_id(DEFAULT_ARTIFACT_ID),
    )


def _artifact_provider():
    return create_calendar_provider(
        mode="artifact",
        version=CalendarVersion.from_artifact_id(DEFAULT_ARTIFACT_ID),
    )


def _cells_with_anchor_phases(panel: dict) -> list[dict]:
    out = []
    for week in panel["lunar_weeks"]:
        for cell in week["days"]:
            label = cell.get("lunar_phase_label")
            if label in LUNAR_WEEK_ANCHOR_LABELS and not cell.get("is_padding"):
                out.append(cell)
    return out


def test_live_panel_includes_phase_event_timestamp_on_quarter_labels():
    live = _live_provider()
    panel = live.get_month_panel(42)
    anchors = _cells_with_anchor_phases(panel)
    assert anchors, "expected quarter-phase cells in panel 42"
    with_ts = [c for c in anchors if c.get("lunar_phase_event_mayan_atomic_s") is not None]
    assert with_ts, "live panel must attach event-graph timestamps to quarter phases"
    for cell in with_ts:
        start = cell["start_mayan_atomic_s"]
        end = cell["end_mayan_atomic_s"]
        ts = cell["lunar_phase_event_mayan_atomic_s"]
        assert start <= ts < end


def test_artifact_and_live_phase_event_timestamps_match():
    live = _live_provider()
    art = _artifact_provider()
    zw = 42
    live_panel = live.get_month_panel(zw)
    art_panel = art.get_month_panel(zw)

    def ts_map(panel: dict) -> dict[tuple, float | None]:
        m: dict[tuple, float | None] = {}
        for week in panel["lunar_weeks"]:
            for cell in week["days"]:
                if cell.get("is_padding"):
                    continue
                key = (cell.get("day_ordinal"), cell.get("start_mayan_atomic_s"))
                m[key] = cell.get("lunar_phase_event_mayan_atomic_s")
        return m

    assert ts_map(live_panel) == ts_map(art_panel)


def test_enrichment_uses_frozen_anchor_map_not_si_day_start():
    live = _live_provider()
    cal = live.cache.calendar_registry
    assert cal is not None
    frozen = load_frozen_anchor_map(cal)
    assert frozen.lunar_records

    # Full Moon on cancer panel: event ts != SI day start when phase falls mid-interval.
    panel = live.get_month_panel(42)
    full_moon_cells = [
        c
        for c in _cells_with_anchor_phases(panel)
        if c.get("lunar_phase_label") == "Full Moon"
        and c.get("lunar_phase_event_mayan_atomic_s") is not None
    ]
    assert full_moon_cells
    cell = full_moon_cells[0]
    ts = cell["lunar_phase_event_mayan_atomic_s"]
    assert ts != cell["start_mayan_atomic_s"]

    bare = {k: cell[k] for k in cell if k != "lunar_phase_event_mayan_atomic_s"}
    bare["lunar_phase_event_mayan_atomic_s"] = None
    resolved = lunar_phase_event_timestamp_for_cell(bare, frozen.lunar_records)
    assert resolved == ts
