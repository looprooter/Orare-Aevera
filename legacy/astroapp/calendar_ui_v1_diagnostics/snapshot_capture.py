"""Capture canonical and API pipeline snapshots — no transformation."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from CALENDAR.api import CalendarQueryAPI
from CALENDAR.api.month_panel import build_month_panel
from CALENDAR.api.panel_enrichment import enrich_month_panel
from CALENDAR.panel_renderer.renderer import render_month_panel

DEFAULT_WINDOW_INDEX = 42
STRUCTURAL_CELL_KEYS = (
    "day_ordinal",
    "lunar_week_index",
    "lunar_week_day_index",
    "zodiac_window_index",
    "is_padding",
    "is_overflow",
    "is_overflow_prev",
    "is_overflow_next",
    "lunar_phase_label",
    "in_month",
    "start_mayan_atomic_s",
)


def _extract_cell(cell: dict[str, Any]) -> dict[str, Any]:
    return {k: cell.get(k) for k in STRUCTURAL_CELL_KEYS}


def _extract_grid(panel: dict[str, Any]) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    for week in panel.get("lunar_weeks", []):
        rows.append(
            {
                "week_index": week.get("week_index"),
                "lunar_week_index": week.get("lunar_week_index"),
                "week_length": week.get("week_length"),
                "cells": [_extract_cell(c) for c in week.get("days", [])],
            }
        )
    return {
        "zodiac_window_index": panel.get("zodiac_window_index"),
        "row_count": len(rows),
        "rows": rows,
    }


def capture_canonical_snapshot(
    calendar_registry,
    event_graphs,
    *,
    zodiac_window_index: int = DEFAULT_WINDOW_INDEX,
) -> dict[str, Any]:
    """Pure UI canon output from calendar_ui_v1.renderer only."""
    panel = render_month_panel(calendar_registry, zodiac_window_index, event_graphs)
    return {
        "source": "calendar_ui_v1.renderer.render_month_panel",
        "zodiac_window_index": zodiac_window_index,
        "grid": _extract_grid(panel),
        "raw_panel": panel,
    }


def capture_api_snapshot(
    api: CalendarQueryAPI,
    *,
    zodiac_window_index: int = DEFAULT_WINDOW_INDEX,
) -> dict[str, Any]:
    """Full API month_panel response (canon + enrichment path)."""
    panel = api.month_panel(zodiac_window_index)
    return {
        "source": "CalendarQueryAPI.month_panel",
        "zodiac_window_index": zodiac_window_index,
        "grid": _extract_grid(panel),
        "raw_panel": panel,
    }


def capture_pipeline_layers(
    api: CalendarQueryAPI,
    *,
    zodiac_window_index: int = DEFAULT_WINDOW_INDEX,
) -> dict[str, dict[str, Any]]:
    """Capture each intermediate layer for trace analysis."""
    dynamic = api.registry
    calendar = api.calendar_registry
    canon = render_month_panel(calendar, zodiac_window_index, api.cache.event_graphs)
    enriched = enrich_month_panel(canon, dynamic, calendar)
    full = build_month_panel(dynamic, calendar, api.cache.event_graphs, zodiac_window_index)
    return {
        "canon": {"source": "render_month_panel", "grid": _extract_grid(canon)},
        "enriched": {"source": "enrich_month_panel", "grid": _extract_grid(enriched)},
        "month_panel": {"source": "build_month_panel", "grid": _extract_grid(full)},
        "api": {"source": "CalendarQueryAPI.month_panel", "grid": _extract_grid(full)},
    }


def write_snapshots(
    output_dir: Path,
    *,
    zodiac_window_index: int = DEFAULT_WINDOW_INDEX,
) -> dict[str, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    api = CalendarQueryAPI()

    canonical = capture_canonical_snapshot(
        api.calendar_registry,
        zodiac_window_index=zodiac_window_index,
    )
    api_snap = capture_api_snapshot(api, zodiac_window_index=zodiac_window_index)
    layers = capture_pipeline_layers(api, zodiac_window_index=zodiac_window_index)

    paths: dict[str, Path] = {}
    canonical_path = output_dir / "canonical_snapshot.json"
    api_path = output_dir / "api_snapshot.json"
    layers_path = output_dir / "pipeline_layers.json"

    canonical_path.write_text(
        json.dumps(canonical, indent=2, sort_keys=True),
        encoding="utf-8",
    )
    api_path.write_text(
        json.dumps(api_snap, indent=2, sort_keys=True),
        encoding="utf-8",
    )
    layers_path.write_text(
        json.dumps(layers, indent=2, sort_keys=True),
        encoding="utf-8",
    )
    paths["canonical"] = canonical_path
    paths["api"] = api_path
    paths["layers"] = layers_path
    return paths
