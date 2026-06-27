"""Phase 8C grid stability — fixed columns, overflow, indexer-sourced labels."""

from __future__ import annotations

import pytest

from CALENDAR.api import CalendarQueryAPI
from CALENDAR.specifier import LUNAR_WEEK_ANCHOR_PHASES

_ROW_MAX = 8


@pytest.fixture(scope="module")
def api() -> CalendarQueryAPI:
    return CalendarQueryAPI()


def _real_cells(week: dict) -> list[dict]:
    return [day for day in week["days"] if not day.get("is_padding")]


def test_every_row_has_eight_columns(api):
    for index in range(len(api.registry.zodiac_windows)):
        panel = api.month_panel(index)
        for week in panel["lunar_weeks"]:
            assert week["week_length"] == _ROW_MAX
            assert len(week["days"]) == _ROW_MAX
            assert [day["lunar_week_day_index"] for day in week["days"]] == list(
                range(1, _ROW_MAX + 1)
            )


def test_column_index_from_indexer(api):
    for index in range(min(100, len(api.registry.zodiac_windows))):
        panel = api.month_panel(index)
        for week in panel["lunar_weeks"]:
            real = _real_cells(week)
            for day in real:
                assert 1 <= day["lunar_week_day_index"] <= _ROW_MAX
            if len(real) >= 2:
                for left, right in zip(real, real[1:]):
                    assert left["start_mayan_atomic_s"] <= right["start_mayan_atomic_s"]


def test_overflow_days_rendered_in_rows(api):
    """Adjacent-month days in the same lunar-week span appear as overflow cells."""
    found = False
    for index in range(1, len(api.registry.zodiac_windows)):
        panel = api.month_panel(index)
        overflow = [
            day
            for week in panel["lunar_weeks"]
            for day in week["days"]
            if day.get("is_overflow") and not day.get("is_padding")
        ]
        if overflow:
            found = True
            assert all(day["start_mayan_atomic_s"] is not None for day in overflow)
            break
    assert found, "expected at least one panel with overflow context cells"


def test_lunar_phase_label_only_on_cells(api):
    for index in range(len(api.registry.zodiac_windows)):
        panel = api.month_panel(index)
        for week in panel["lunar_weeks"]:
            assert "row_phase" not in week
            for day in week["days"]:
                if day.get("is_padding"):
                    assert day.get("lunar_phase_label") is None
                    continue
                col = day["lunar_week_day_index"]
                label = day.get("lunar_phase_label")
                if col != 1 and label in LUNAR_WEEK_ANCHOR_PHASES:
                    pytest.fail(
                        f"panel {index} week {week['week_index']} col {col}: "
                        f"quarter label {label!r} outside column 1"
                    )


def test_in_month_ordinal_coverage_preserved(api):
    for index in range(len(api.registry.zodiac_windows)):
        panel = api.month_panel(index)
        duration = panel["window"]["duration_days"]
        in_month = sorted(
            (
                day
                for week in panel["lunar_weeks"]
                for day in week["days"]
                if day.get("in_month") and not day.get("is_padding")
            ),
            key=lambda d: d["start_mayan_atomic_s"],
        )
        ordinals = [day["day_ordinal"] for day in in_month]
        assert ordinals == list(range(1, duration + 1)), f"window {index}"
