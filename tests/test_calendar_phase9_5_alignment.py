"""Phase 9.5 — ALIGNMENT_SPECIFIER constraint contract."""

from __future__ import annotations

from CALENDAR.specifier import (
    ALIGNMENT_RULES,
    CALENDAR_SPEC_ID,
    CALENDAR_V1_0_0,
    CALENDAR_V1_0_1,
    DEFAULT_SPECIFICATION,
    EVENT_GRAPH_ID,
    PREVIOUS_CALENDAR_SPEC_ID,
    day_position_matches_column,
    parse_event_graph_id,
    parse_spec_id,
    validate_lunar_week_column_assignment,
)
from CALENDAR.specifier.ALIGNMENT_SPECIFIER import (
    LUNAR_WEEK_ANCHORS,
    LUNAR_WEEK_COLUMNS,
    SOLAR_YEAR_START_SIGN,
    is_valid_lunar_week_anchor_boundary,
    season_anchor_for_sign,
)


def test_current_spec_is_v1_0_1():
    assert CALENDAR_SPEC_ID == "calendar_v1-0-1"
    assert DEFAULT_SPECIFICATION is CALENDAR_V1_0_1
    assert CALENDAR_V1_0_0.spec_id == PREVIOUS_CALENDAR_SPEC_ID


def test_three_axis_version_parsing():
    spec = parse_spec_id("calendar_v1-0-1")
    assert spec.engine == 1
    assert spec.event_graph == 0
    assert spec.spec == 1

    graph = parse_event_graph_id(EVENT_GRAPH_ID)
    assert graph.engine == 1
    assert graph.graph == 0
    assert graph.graph_id == "event_graph_v1-0"


def test_nine_alignment_rules_defined():
    assert len(ALIGNMENT_RULES) == 9
    ids = {rule.rule_id for rule in ALIGNMENT_RULES}
    assert ids == {f"ALIGN-{i}" for i in range(1, 10)}


def test_rule_1_solar_year_sign():
    assert SOLAR_YEAR_START_SIGN == "ARIES"


def test_rule_2_season_anchors():
    assert season_anchor_for_sign("aries") == "vernal_equinox"
    assert season_anchor_for_sign("cancer") == "summer_solstice"
    assert season_anchor_for_sign("libra") == "autumnal_equinox"
    assert season_anchor_for_sign("capricorn") == "winter_solstice"


def test_rule_3_lunar_week_anchors():
    assert LUNAR_WEEK_ANCHORS == (
        "NEW_MOON",
        "FIRST_QUARTER",
        "FULL_MOON",
        "LAST_QUARTER",
    )
    assert is_valid_lunar_week_anchor_boundary("new_moon")
    assert not is_valid_lunar_week_anchor_boundary("solar_eclipse")


def test_rule_5_column_semantics_validators():
    assert day_position_matches_column(3, 3)
    assert not day_position_matches_column(3, 4)
    assert validate_lunar_week_column_assignment(lunar_week_day_index=5, column_index=5)
    assert not validate_lunar_week_column_assignment(lunar_week_day_index=5, column_index=6)
    assert validate_lunar_week_column_assignment(lunar_week_day_index=9, column_index=9)
    assert LUNAR_WEEK_COLUMNS == 9  # illumination map span; not a structural width cap


def test_alignment_module_does_not_import_indexer():
    import CALENDAR.specifier.ALIGNMENT_SPECIFIER.alignment_rules as rules

    source = rules.__file__
    assert source is not None
    text = open(source, encoding="utf-8").read()
    assert "from CALENDAR.indexer.dynamic" not in text
    assert "from CALENDAR.indexer.calendar" not in text
    assert "import month_grid" not in text
