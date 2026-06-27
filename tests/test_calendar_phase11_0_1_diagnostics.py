"""Phase 11.0.1 — read-only UI pipeline drift audit tests."""

from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]
_LEGACY_ASTROAPP = _REPO_ROOT / "legacy" / "astroapp"
if str(_LEGACY_ASTROAPP) not in sys.path:
    sys.path.insert(0, str(_LEGACY_ASTROAPP))

from calendar_ui_v1_diagnostics.compare_pipeline import compare_pipeline_layers
from calendar_ui_v1_diagnostics.snapshot_capture import (
    DEFAULT_WINDOW_INDEX,
    capture_api_snapshot,
    capture_canonical_snapshot,
    capture_pipeline_layers,
)
from CALENDAR.api import CalendarQueryAPI


def test_canonical_snapshot_reproducible():
    api = CalendarQueryAPI()
    graphs = api.cache.event_graphs
    a = capture_canonical_snapshot(
        api.calendar_registry, graphs, zodiac_window_index=DEFAULT_WINDOW_INDEX
    )
    b = capture_canonical_snapshot(
        api.calendar_registry, graphs, zodiac_window_index=DEFAULT_WINDOW_INDEX
    )
    assert a["grid"] == b["grid"]


def test_api_pipeline_preserves_canon_structure():
    api = CalendarQueryAPI()
    layers = capture_pipeline_layers(api, zodiac_window_index=DEFAULT_WINDOW_INDEX)
    results = compare_pipeline_layers(layers)
    assert results["api"].passed, results["api"].findings


def test_snapshots_and_report_exist():
    base = _LEGACY_ASTROAPP / "calendar_ui_v1_diagnostics"
    assert (base / "diff_report.md").exists()
    assert (base / "snapshots" / "canonical_snapshot.json").exists()
    assert (base / "snapshots" / "api_snapshot.json").exists()
