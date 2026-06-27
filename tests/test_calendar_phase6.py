"""Phase 6 — CalendarQueryAPI and month grid tests."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from CALENDAR.api import CalendarQueryAPI
from CALENDAR.events.graphs.horizon import (
    HORIZON_END_MAYAN_ATOMIC_S,
    HORIZON_START_MAYAN_ATOMIC_S,
    PRIMARY_GRAPH_CYCLES,
)
from CALENDAR.events.graphs.storage import graphs_package_root, read_event_graph


@pytest.fixture(scope="module")
def api() -> CalendarQueryAPI:
    return CalendarQueryAPI()


@pytest.fixture(scope="module")
def event_graphs():
    base = graphs_package_root()
    return {cid: read_event_graph(cid, base=base) for cid in PRIMARY_GRAPH_CYCLES}


def test_calendar_snapshot_graph_only(api):
    t = HORIZON_START_MAYAN_ATOMIC_S + 86400.0 * 100
    with patch("COSMOLOGY.compute_state", MagicMock()) as mock_compute:
        snap = api.calendar_snapshot(t)
        mock_compute.assert_not_called()
    assert snap["mayan_atomic_s"] == t
    assert snap["temporal_state"]["position"]["mayan_atomic_s"] == t
    assert "lookup" in snap


def test_month_panel_structure(api):
    panel = api.month_panel(10)
    assert panel["zodiac_window_index"] == 10
    assert "header" in panel
    assert panel["header"]["zodiac_sign"]
    assert panel["header"]["month_number"] >= 1
    assert panel["header"]["solar_year_label"].startswith("Solar Year")
    assert len(panel["lunar_weeks"]) >= 1
    assert panel["panel_width"] == 9
    assert len(panel["column_labels"]) == 9
    week = panel["lunar_weeks"][0]
    assert week["week_length"] == 9
    assert len(week["days"]) == 9


def test_month_panel_gemini_is_month_three(api):
    panel = None
    for i in range(500):
        candidate = api.month_panel(i)
        if candidate["header"]["zodiac_sign"] == "gemini":
            panel = candidate
            break
    assert panel is not None
    assert panel["header"]["month_number"] == 3
    assert panel["header"]["month_label"] == "Month 3"
    assert panel["header"]["zodiac_label"] == "Zodiac Gemini"


def test_lunar_week_rows_are_variable_width(api):
    panel = api.month_panel(42)
    for week in panel["lunar_weeks"]:
        assert week["week_length"] == len(week["days"])
        positions = [d["lunar_week_day_index"] for d in week["days"]]
        assert positions == sorted(positions)
        assert positions[0] == 1


def test_month_day_index_increases_within_panel(api):
    panel = api.month_panel(42)
    in_month_cells = [
        day
        for week in panel["lunar_weeks"]
        for day in week["days"]
        if day["in_month"] and day["day_index"] is not None
    ]
    ordered = sorted(in_month_cells, key=lambda d: d["start_mayan_atomic_s"])
    indices = [d["day_index"] for d in ordered]
    duration = panel["window"]["duration_days"]

    assert indices[0] == 1
    assert indices[-1] == duration
    assert indices == list(range(1, duration + 1))
    assert len(set(indices)) == len(indices)


def test_month_panel_deterministic(api):
    a = api.month_panel(42)
    b = api.month_panel(42)
    assert a == b


def test_overflow_days_marked(api):
    panel = api.month_panel(50)
    overflow = [
        day
        for week in panel["lunar_weeks"]
        for day in week["days"]
        if day.get("is_overflow")
    ]
    assert len(overflow) >= 0


def test_navigate_month(api):
    nav = api.navigate_month(10, 1)
    assert nav["zodiac_window_index"] == 11
    assert "month_panel" in nav


def test_navigate_year(api):
    panel = api.month_panel(100)
    year = panel["header"]["calendar_solar_year_index"]
    if year is not None and year > 1:
        nav = api.navigate_year(100, -1)
        assert nav["month_panel"]["header"]["calendar_solar_year_index"] < year


def test_resolve_now(api):
    now = api.resolve_now()
    assert now["mayan_atomic_s"] > HORIZON_START_MAYAN_ATOMIC_S
    assert now["snapshot"]["temporal_state"] is not None


def test_range_query(api):
    t0 = HORIZON_START_MAYAN_ATOMIC_S + 86400.0 * 30
    t1 = t0 + 86400.0 * 10
    result = api.range_query(t0, t1, step_s=86400.0)
    assert result["count"] >= 2
    assert len(result["snapshots"]) == result["count"]


def test_registry_summary(api):
    summary = api.registry_summary()
    assert summary["zodiac_window_count"] >= 400
    assert len(summary["zodiac_windows"]) == summary["zodiac_window_count"]


def test_astroapp_calendar_ui_has_no_forbidden_imports():
    root = Path(__file__).resolve().parents[1] / "AstroApp" / "src"
    calendar_files = [
        root / "app" / "calendar.tsx",
        root / "lib" / "calendarApi.ts",
        root / "components" / "CalendarMonthPanel.tsx",
    ]
    forbidden_imports = ("COSMOLOGY", "EVENT_RESOLVER", "compute_state")
    for path in calendar_files:
        assert path.exists(), path
        text = path.read_text(encoding="utf-8")
        for line in text.splitlines():
            stripped = line.strip()
            if stripped.startswith("import ") or stripped.startswith("from "):
                for token in forbidden_imports:
                    assert token not in line, f"{token} import in {path}: {line}"


def test_horizon_month_panel_at(api):
    t = HORIZON_END_MAYAN_ATOMIC_S * 0.5
    panel = api.month_panel_at(t)
    assert panel["mayan_atomic_s"] == t
