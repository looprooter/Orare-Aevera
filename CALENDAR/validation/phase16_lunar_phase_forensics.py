"""
Phase 16A — read-only lunar phase forensics (no fixes).

Traces lunar phase data through authority chain for affected dates and global sweep.
"""

from __future__ import annotations

import json
from dataclasses import asdict
from typing import Any

from CALENDAR.api.CalendarQueryAPI import CalendarQueryAPI
from CALENDAR.api.month_panel import build_month_panel
from CALENDAR.events.cycles.solar_zodiac import SIGN_NAMES
from CALENDAR.indexer.dynamic.lookup import calendar_solar_year_index_at
from CALENDAR.provider import create_calendar_provider
from CALENDAR.provider.artifact_disk import ArtifactDiskBackend
from CALENDAR.provider.memory_cache import MemoryCacheBackend
from CALENDAR.state.compiled_cache import get_compiled_cache

AFFECTED = (
    (14, 11, 17),
    (14, 5, 7),
    (12, 8, 10),
)

VALID_PHASE_PREFIXES = (
    "new_moon",
    "waxing_crescent",
    "first_quarter",
    "waxing_gibbous",
    "full_moon",
    "waning_gibbous",
    "last_quarter",
    "waning_crescent",
)


def _month_number(sign: str) -> int:
    return SIGN_NAMES.index(sign.lower()) + 1


def _find_day_coords(
    live: MemoryCacheBackend,
    *,
    solar_year: int,
    month: int,
    day_ordinal: int,
) -> tuple[int, int] | None:
    cache = live.cache
    dynamic = cache.dynamic_registry
    calendar = cache.calendar_registry
    assert dynamic is not None and calendar is not None
    for zw in range(len(dynamic.zodiac_windows)):
        window = dynamic.zodiac_windows[zw]
        start_s = window.start.mayan_atomic_s
        year = calendar_solar_year_index_at(
            dynamic, start_s, calendar_registry=calendar
        )
        sign = window.sign
        mn = _month_number(sign)
        if year != solar_year or mn != month:
            continue
        for day in calendar.calendar_days:
            if day.zodiac_window_index == zw and day.day_ordinal == day_ordinal:
                return zw, day_ordinal
    return None


def _indexer_day(live: MemoryCacheBackend, zw: int, ordinal: int):
    cal = live.cache.calendar_registry
    assert cal is not None
    for day in cal.calendar_days:
        if day.zodiac_window_index == zw and day.day_ordinal == ordinal:
            return day
    return None


def _swas_for_day(live: MemoryCacheBackend, zw: int, ordinal: int) -> dict[str, Any]:
    compiled = get_compiled_cache(live.cache)
    swas = compiled.swas_model
    key = (zw, ordinal)
    week_id = swas.day_to_week_id.get(key)
    position = swas.day_positions.get(key)
    week = next((w for w in swas.weeks if w.week_id == week_id), None) if week_id is not None else None
    member = None
    if week is not None:
        for d in week.si_day_members:
            if d.zodiac_window_index == zw and d.day_ordinal == ordinal:
                member = d
                break
    return {
        "week_id": week_id,
        "day_position": position,
        "member_lunar_phase_label": member.lunar_phase_label if member else None,
        "member_lunar_week_index": member.lunar_week_index if member else None,
        "member_lunar_week_day_index": member.lunar_week_day_index if member else None,
        "same_object_as_indexer": member is _indexer_day(live, zw, ordinal),
    }


def _panel_cell(panel: dict, zw: int, ordinal: int) -> dict | None:
    for week in panel.get("lunar_weeks", []):
        for cell in week.get("days", []):
            if cell.get("is_padding"):
                continue
            if cell.get("zodiac_window_index") == zw and cell.get("day_ordinal") == ordinal:
                return cell
    return None


def _layer_trace(live: MemoryCacheBackend, artifact: ArtifactDiskBackend, zw: int, ordinal: int) -> dict:
    idx_day = _indexer_day(live, zw, ordinal)
    swas_info = _swas_for_day(live, zw, ordinal)
    compiled = get_compiled_cache(live.cache)
    proj = compiled.panel_projection
    proj_entry = proj.by_day_key.get((zw, ordinal))

    live_panel = live.get_month_panel(zw)
    art_panel = artifact.get_month_panel(zw)
    live_api = CalendarQueryAPI(provider=live).month_panel(zw)
    art_api = CalendarQueryAPI(provider=artifact).month_panel(zw)

    live_cell = _panel_cell(live_panel, zw, ordinal)
    art_cell = _panel_cell(art_panel, zw, ordinal)

    layer_a_pass = bool(idx_day and idx_day.lunar_phase_label)
    layer_b_ref_pass = swas_info["same_object_as_indexer"]
    layer_b_alter_pass = swas_info["member_lunar_phase_label"] == (
        idx_day.lunar_phase_label if idx_day else None
    )
    layer_c_pass = bool(live_cell and live_cell.get("lunar_phase_label"))
    layer_d_live_pass = bool(live_cell and live_cell.get("lunar_phase_label"))
    layer_d_art_pass = bool(art_cell and art_cell.get("lunar_phase_label"))
    layer_e_live_pass = bool(_panel_cell(live_api, zw, ordinal) and _panel_cell(live_api, zw, ordinal).get("lunar_phase_label"))
    layer_e_art_pass = bool(_panel_cell(art_api, zw, ordinal) and _panel_cell(art_api, zw, ordinal).get("lunar_phase_label"))
    layer_f_receive_pass = layer_e_live_pass
    layer_f_render_pass = layer_f_receive_pass  # UI renders if label truthy

    return {
        "zodiac_window_index": zw,
        "day_ordinal": ordinal,
        "layer_a_indexer": {
            "pass": layer_a_pass,
            "day_id": (zw, ordinal),
            "zodiac_sign": idx_day.zodiac_sign if idx_day else None,
            "lunar_week_index": idx_day.lunar_week_index if idx_day else None,
            "lunar_week_day_index": idx_day.lunar_week_day_index if idx_day else None,
            "lunar_phase_label": idx_day.lunar_phase_label if idx_day else None,
        },
        "layer_b_swas": {
            "reference_preserved": layer_b_ref_pass,
            "phase_unaltered": layer_b_alter_pass,
            **swas_info,
        },
        "layer_c_projection": {
            "pass": layer_c_pass,
            "live_cell_lunar_phase_label": live_cell.get("lunar_phase_label") if live_cell else None,
            "live_cell_lunar_week_day_index": live_cell.get("lunar_week_day_index") if live_cell else None,
            "panel_projection_membership": list(proj_entry.panel_membership) if proj_entry else None,
        },
        "layer_d_provider": {
            "live_pass": layer_d_live_pass,
            "artifact_pass": layer_d_art_pass,
            "live_cell": {k: live_cell.get(k) for k in ("day_ordinal", "lunar_phase_label", "lunar_week_index", "lunar_week_day_index")} if live_cell else None,
            "artifact_cell": {k: art_cell.get(k) for k in ("day_ordinal", "lunar_phase_label", "lunar_week_index", "lunar_week_day_index")} if art_cell else None,
        },
        "layer_e_api": {
            "live_pass": layer_e_live_pass,
            "artifact_pass": layer_e_art_pass,
        },
        "layer_f_ui": {
            "receives_phase": layer_f_receive_pass,
            "would_render": layer_f_render_pass,
            "note": "CalendarCellView renders phase only when lunar_phase_label is truthy",
        },
        "live_vs_artifact": {
            "identical": (
                live_cell.get("lunar_phase_label") if live_cell else None
            )
            == (art_cell.get("lunar_phase_label") if art_cell else None)
            and (live_cell.get("lunar_week_index") if live_cell else None)
            == (art_cell.get("lunar_week_index") if art_cell else None),
            "live_phase": live_cell.get("lunar_phase_label") if live_cell else None,
            "artifact_phase": art_cell.get("lunar_phase_label") if art_cell else None,
        },
    }


def global_sweep(live: MemoryCacheBackend) -> dict[str, Any]:
    cal = live.cache.calendar_registry
    assert cal is not None
    days = cal.calendar_days
    total = len(days)
    null_phase = []
    empty_phase = []
    invalid_phase = []
    has_lunar_week_no_phase = []

    for day in days:
        label = day.lunar_phase_label
        if label is None:
            null_phase.append((day.zodiac_window_index, day.day_ordinal, day.zodiac_sign))
        elif label == "":
            empty_phase.append((day.zodiac_window_index, day.day_ordinal))
        elif not any(label.startswith(p) or p in label for p in VALID_PHASE_PREFIXES):
            invalid_phase.append((day.zodiac_window_index, day.day_ordinal, label))
        if day.lunar_week_index >= 0 and not label:
            has_lunar_week_no_phase.append(
                (day.zodiac_window_index, day.day_ordinal, day.lunar_week_index, day.lunar_week_day_index)
            )

    dynamic = live.cache.dynamic_registry
    calendar = live.cache.calendar_registry
    assert dynamic is not None and calendar is not None

    def solar_label(zw: int, ordinal: int) -> str:
        day = next(
            d for d in days if d.zodiac_window_index == zw and d.day_ordinal == ordinal
        )
        w = dynamic.zodiac_windows[zw]
        yr = calendar_solar_year_index_at(
            dynamic, day.start_mayan_atomic_s, calendar_registry=calendar
        )
        mn = _month_number(w.sign)
        return f"Y{yr} M{mn} D{ordinal}"

    affected_in_sweep = []
    for y, m, d in AFFECTED:
        coords = _find_day_coords(live, solar_year=y, month=m, day_ordinal=d)
        if coords:
            zw, ord_ = coords
            day = _indexer_day(live, zw, ord_)
            affected_in_sweep.append(
                {
                    "requested": f"Y{y} M{m} D{d}",
                    "coords": coords,
                    "solar_label_at_coords": solar_label(zw, ord_),
                    "lunar_phase_label": day.lunar_phase_label if day else None,
                    "lunar_week_index": day.lunar_week_index if day else None,
                }
            )

    return {
        "total_zodiac_days": total,
        "null_lunar_phase_count": len(null_phase),
        "empty_lunar_phase_count": len(empty_phase),
        "invalid_lunar_phase_count": len(invalid_phase),
        "lunar_week_assigned_but_no_phase_count": len(has_lunar_week_no_phase),
        "null_phase_sample": null_phase[:30],
        "empty_phase_sample": empty_phase[:10],
        "invalid_phase_sample": invalid_phase[:10],
        "lunar_week_no_phase_sample": has_lunar_week_no_phase[:30],
        "affected_date_resolution": affected_in_sweep,
    }


def run_forensics() -> dict[str, Any]:
    live = create_calendar_provider(mode="live")
    artifact = create_calendar_provider(mode="artifact")
    assert isinstance(live, MemoryCacheBackend)
    assert isinstance(artifact, ArtifactDiskBackend)

    traces = []
    for y, m, d in AFFECTED:
        coords = _find_day_coords(live, solar_year=y, month=m, day_ordinal=d)
        if coords is None:
            traces.append({"requested": f"Y{y} M{m} D{d}", "error": "coordinates not found"})
            continue
        zw, ordinal = coords
        traces.append(
            {
                "requested": f"Y{y} M{m} D{d}",
                **_layer_trace(live, artifact, zw, ordinal),
            }
        )

    sweep = global_sweep(live)

    # Root cause hint
    if sweep["null_lunar_phase_count"] > 0 or sweep["lunar_week_assigned_but_no_phase_count"] > 0:
        classification = "A. Indexer defect"
        if sweep["null_lunar_phase_count"] == 0 and sweep["lunar_week_assigned_but_no_phase_count"] > 0:
            classification = "A. Indexer defect (partial assignment)"
    else:
        classification = "E. UI defect or downstream (indexer has all phases)"

    return {
        "traces": traces,
        "global_sweep": sweep,
        "root_cause_classification": classification,
    }


def main() -> None:
    report = run_forensics()
    print(json.dumps(report, indent=2, default=str))


if __name__ == "__main__":
    main()
