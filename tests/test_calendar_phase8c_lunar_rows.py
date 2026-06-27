"""Phase 8C — lunar phase label semantics from indexer (no UI row headers)."""

from __future__ import annotations

import pytest

from CALENDAR.api import CalendarQueryAPI
from CALENDAR.specifier import (
    LUNAR_WEEK_ANCHOR_PHASES,
    illumination_label_for_column,
)

_ROW_MAX = 8


@pytest.fixture(scope="module")
def api() -> CalendarQueryAPI:
    return CalendarQueryAPI()


def _in_month_cells(panel: dict) -> list[dict]:
    return sorted(
        (
            day
            for week in panel["lunar_weeks"]
            for day in week["days"]
            if day["in_month"]
        ),
        key=lambda d: d["start_mayan_atomic_s"],
    )


def test_no_row_phase_metadata(api):
    for index in range(len(api.registry.zodiac_windows)):
        panel = api.month_panel(index)
        for week in panel["lunar_weeks"]:
            assert "row_phase" not in week
            assert "segment_start_mayan_atomic_s" not in week


def test_column_one_is_quarter_anchor_when_present(api):
    """Structural position 1 (indexer) must carry quarter anchor labels."""
    cal = api.cache.calendar_registry
    for day in cal.calendar_days:
        if day.lunar_week_index < 0 or day.lunar_week_day_index != 1:
            continue
        label = day.lunar_phase_label
        if label is not None:
            assert label in LUNAR_WEEK_ANCHOR_PHASES


def test_columns_two_to_nine_are_illumination_only(api):
    illumination_labels = {
        "Waxing Crescent",
        "Waxing Gibbous",
        "Waning Crescent",
        "Waning Gibbous",
    }
    cal = api.cache.calendar_registry
    for day in cal.calendar_days:
        if day.lunar_week_index < 0 or day.lunar_week_day_index <= 1:
            continue
        label = day.lunar_phase_label
        if label is not None:
            assert label in illumination_labels
            assert label not in LUNAR_WEEK_ANCHOR_PHASES


def test_new_moon_overflow_and_in_month_same_row(api):
    """Overflow and in-month days from the same lunar-week span share one row."""
    panel = api.month_panel(10)
    mixed = [
        week
        for week in panel["lunar_weeks"]
        if any(d["in_month"] and not d.get("is_padding") for d in week["days"])
        and any(d.get("is_overflow") and not d.get("is_padding") for d in week["days"])
    ]
    assert len(mixed) >= 1
    week = mixed[0]
    real = [d for d in week["days"] if not d.get("is_padding")]
    assert real[0]["is_overflow"]
    assert real[-1]["in_month"] or any(d["in_month"] for d in real)


def test_ordinal_coverage_preserved_after_layout(api):
    """Phase 8B strict in-month ordinal coverage must remain intact."""
    count = len(api.registry.zodiac_windows)
    for index in range(count):
        panel = api.month_panel(index)
        duration = panel["window"]["duration_days"]
        ordinals = [d["day_ordinal"] for d in _in_month_cells(panel)]
        assert ordinals == list(range(1, duration + 1)), f"window {index}"


def test_illumination_mapping_unit():
    assert illumination_label_for_column("New Moon", 1) == "New Moon"
    assert illumination_label_for_column("New Moon", 2) == "Waxing Crescent"
    assert illumination_label_for_column("New Moon", 5) == "Waxing Crescent"
    assert illumination_label_for_column("New Moon", 9) == "Waxing Crescent"
    assert illumination_label_for_column("Full Moon", 3) == "Waning Gibbous"
    assert illumination_label_for_column("Last Quarter", 7) == "Waning Crescent"
    assert illumination_label_for_column("Last Quarter", 9) == "Waning Crescent"
    assert illumination_label_for_column("Last Quarter", 10) is None


def test_nine_day_weeks_have_no_null_phase_labels_in_panels(api):
    """Phase 16B — structural position 9 must appear labeled in month panels."""
    from collections import defaultdict

    cal = api.cache.calendar_registry
    by_week: dict[int, list] = defaultdict(list)
    for day in cal.calendar_days:
        if day.lunar_week_index >= 0:
            by_week[day.lunar_week_index].append(day)
    nine_day = {wid for wid, days in by_week.items() if len(days) == 9}
    assert len(nine_day) == 49
    for index in range(len(api.registry.zodiac_windows)):
        panel = api.month_panel(index)
        for week in panel["lunar_weeks"]:
            for day in week["days"]:
                if day.get("is_padding"):
                    continue
                zw = day.get("zodiac_window_index")
                ord_ = day.get("day_ordinal")
                if zw is None or ord_ is None:
                    continue
                inst = next(
                    (
                        d
                        for d in cal.calendar_days
                        if d.zodiac_window_index == zw and d.day_ordinal == ord_
                    ),
                    None,
                )
                if inst is None or inst.lunar_week_index not in nine_day:
                    continue
                if inst.lunar_week_day_index == 9:
                    assert day.get("lunar_phase_label") is not None
