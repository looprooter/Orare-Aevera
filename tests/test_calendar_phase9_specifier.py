"""Phase 9 — CALENDAR_SPECIFIER and CALENDAR_INDEXER foundation."""

from __future__ import annotations

import pytest

from CALENDAR.indexer.calendar import CalendarIndexer
from CALENDAR.specifier import (
    CALENDAR_DAY_SECONDS,
    CALENDAR_SPEC_ID,
    CALENDAR_V1_0_0,
    CALENDAR_V1_0_1,
    DEFAULT_SPECIFICATION,
    LEGACY_CALENDAR_MODEL_ID,
    LUNAR_WEEK_ANCHOR_PHASES,
    LUNAR_WEEK_MAX_COLUMNS,
    illumination_label_for_column,
    parse_spec_id,
)


def test_spec_id_parses():
    version = parse_spec_id(CALENDAR_SPEC_ID)
    assert version.engine == 1
    assert version.event_graph == 0
    assert version.spec == 1
    assert version.spec_id == "calendar_v1-0-1"

    legacy = parse_spec_id("calendar_v1-0-0")
    assert legacy.spec == 0


def test_default_specification_matches_version():
    assert DEFAULT_SPECIFICATION.spec_id == CALENDAR_SPEC_ID
    assert DEFAULT_SPECIFICATION.legacy_model_id == LEGACY_CALENDAR_MODEL_ID
    assert DEFAULT_SPECIFICATION.calendar_day_seconds == 86400.0


def test_month_panel_illumination_rules():
    assert illumination_label_for_column("New Moon", 1) == "New Moon"
    assert illumination_label_for_column("New Moon", 2) == "Waxing Crescent"
    assert illumination_label_for_column("First Quarter", 5) == "Waxing Gibbous"
    assert illumination_label_for_column("Full Moon", 3) == "Waning Gibbous"
    assert illumination_label_for_column("Last Quarter", 8) == "Waning Crescent"
    assert illumination_label_for_column("Last Quarter", 9) == "Waning Crescent"
    assert illumination_label_for_column("New Moon", 9) == "Waxing Crescent"
    assert illumination_label_for_column("New Moon", 10) is None


def test_lunar_week_anchor_phases():
    assert LUNAR_WEEK_ANCHOR_PHASES == frozenset(
        {"New Moon", "First Quarter", "Full Moon", "Last Quarter"}
    )
    assert LUNAR_WEEK_MAX_COLUMNS == 9


def test_nine_day_structural_weeks_have_column_nine_labels():
    from collections import defaultdict

    from CALENDAR.provider import create_calendar_provider

    live = create_calendar_provider(mode="live")
    cal = live.cache.calendar_registry
    by_week: dict[int, list] = defaultdict(list)
    for day in cal.calendar_days:
        if day.lunar_week_index >= 0:
            by_week[day.lunar_week_index].append(day)
    nine_day_weeks = [wid for wid, days in by_week.items() if len(days) == 9]
    assert len(nine_day_weeks) == 49
    for week_id in nine_day_weeks:
        pos9 = next(d for d in by_week[week_id] if d.lunar_week_day_index == 9)
        assert pos9.lunar_phase_label is not None
        anchor = next(
            d for d in by_week[week_id] if d.lunar_week_day_index == 1
        ).lunar_phase_label
        assert pos9.lunar_phase_label == illumination_label_for_column(anchor, 9)


def test_solar_month_number():
    assert CALENDAR_V1_0_0.solar_month_number("aries") == 1
    assert CALENDAR_V1_0_0.solar_month_number("Pisces") == 12


def test_calendar_indexer_produces_valid_registry():
    from CALENDAR.api import CalendarQueryAPI

    api = CalendarQueryAPI()
    assert api.calendar_registry.calendar_spec_id == CALENDAR_SPEC_ID
    assert api.calendar_registry.metadata.get("indexer") == CalendarIndexer.INDEXER_ID
    assert len(api.calendar_registry.calendar_days) > 0


def test_dynamic_indexer_does_not_import_calendar_indexer():
    import CALENDAR.indexer.dynamic.indexer as dynamic_indexer

    source = dynamic_indexer.__file__
    assert source is not None
    text = open(source, encoding="utf-8").read()
    assert "from CALENDAR.indexer.calendar" not in text
    assert "import CALENDAR_INDEXER" not in text
