"""Machine-readable calendar_v1-0-0 policy — English README is authoritative."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping

from CALENDAR.specifier.version import (
    CALENDAR_SPEC_ID,
    CALENDAR_SPEC_REVISION,
    COSMOLOGY_ENGINE_ID,
    CURRENT_SPEC_VERSION,
    EVENT_GRAPH_ID,
    EVENT_GRAPH_REVISION,
    LEGACY_CALENDAR_MODEL_ID,
    PREVIOUS_CALENDAR_SPEC_ID,
)

# Rule 7 / Rule 8 — SI-day length in Mayan atomic seconds; leap seconds excluded.
CALENDAR_DAY_SECONDS = 86400.0

# Month panel Rules A–B — maximum illumination label columns per lunar week row.
LUNAR_WEEK_MAX_COLUMNS = 9

# Rule 3 / Month panel Rule A — quarter anchors that begin a lunar week.
LUNAR_WEEK_ANCHOR_PHASES = frozenset(
    {"New Moon", "First Quarter", "Full Moon", "Last Quarter"}
)

# Rule 4 — synodic lunar month boundaries.
LUNAR_MONTH_START_BOUNDARY = "new_moon"
LUNAR_MONTH_END_BOUNDARY = "new_moon"

# Rule 1 — tropical solar year anchor sign.
SOLAR_YEAR_START_SIGN = "aries"

# Rule 2 — seasonal event on Day 1 of named zodiac months.
SEASONAL_DAY_ONE_ANCHORS: Mapping[str, str] = {
    "aries": "vernal_equinox",
    "cancer": "summer_solstice",
    "libra": "autumnal_equinox",
    "capricorn": "winter_solstice",
}

# Tropical month numbering within the solar year (Aries = 1 … Pisces = 12).
SOLAR_MONTH_ORDER = (
    "aries",
    "taurus",
    "gemini",
    "cancer",
    "leo",
    "virgo",
    "libra",
    "scorpio",
    "sagittarius",
    "capricorn",
    "aquarius",
    "pisces",
)

# Month panel Rule D — illumination labels for columns 2–9 by week anchor.
# Column 9 continues the column-8 transitional phase (Phase 16B — 9-day week completion).
ILLUMINATION_BY_WEEK_ANCHOR: Mapping[str, tuple[str, ...]] = {
    "New Moon": ("Waxing Crescent",) * 8,
    "First Quarter": ("Waxing Gibbous",) * 8,
    "Full Moon": ("Waning Gibbous",) * 8,
    "Last Quarter": ("Waning Crescent",) * 8,
}

WAXING_WEEK_ANCHORS = frozenset({"New Moon", "First Quarter"})


def illumination_label_for_column(week_anchor_phase: str | None, column: int) -> str | None:
    """
    Month panel Rules C–D.

    Column 1 = quarter anchor label. Columns 2–9 = specifier illumination map.
    Column 9 mirrors column 8 (stable extension for valid 9-day structural weeks).
    Returns None when anchor or column is out of range.
    """
    if week_anchor_phase is None or column < 1:
        return None
    if column == 1:
        return week_anchor_phase
    labels = ILLUMINATION_BY_WEEK_ANCHOR.get(week_anchor_phase)
    if labels is None or column > LUNAR_WEEK_MAX_COLUMNS:
        return None
    return labels[column - 2]


@dataclass(frozen=True)
class CalendarSpecification:
    """
    Frozen policy bundle for one calendar specification revision.

    Contains rules only — no timestamps, no graph data, no indexed instances.
    """

    spec_id: str
    cosmology_engine_id: str
    event_graph_revision: str
    calendar_spec_revision: str
    legacy_model_id: str
    calendar_day_seconds: float = CALENDAR_DAY_SECONDS
    lunar_week_max_columns: int = LUNAR_WEEK_MAX_COLUMNS
    lunar_week_anchor_phases: frozenset[str] = LUNAR_WEEK_ANCHOR_PHASES
    solar_year_start_sign: str = SOLAR_YEAR_START_SIGN
    seasonal_day_one_anchors: Mapping[str, str] = field(
        default_factory=lambda: dict(SEASONAL_DAY_ONE_ANCHORS)
    )
    solar_month_order: tuple[str, ...] = SOLAR_MONTH_ORDER
    illumination_by_week_anchor: Mapping[str, tuple[str, ...]] = field(
        default_factory=lambda: dict(ILLUMINATION_BY_WEEK_ANCHOR)
    )

    def solar_month_number(self, sign: str) -> int:
        """Rule 1 extension — Aries=1 … Pisces=12."""
        normalized = sign.lower()
        try:
            return SOLAR_MONTH_ORDER.index(normalized) + 1
        except ValueError as exc:
            raise KeyError(f"unknown zodiac sign: {sign!r}") from exc


CALENDAR_V1_0_0 = CalendarSpecification(
    spec_id=PREVIOUS_CALENDAR_SPEC_ID,
    cosmology_engine_id=COSMOLOGY_ENGINE_ID,
    event_graph_revision=EVENT_GRAPH_REVISION,
    calendar_spec_revision="0",
    legacy_model_id=LEGACY_CALENDAR_MODEL_ID,
)

CALENDAR_V1_0_1 = CalendarSpecification(
    spec_id=CALENDAR_SPEC_ID,
    cosmology_engine_id=COSMOLOGY_ENGINE_ID,
    event_graph_revision=EVENT_GRAPH_REVISION,
    calendar_spec_revision=CALENDAR_SPEC_REVISION,
    legacy_model_id=LEGACY_CALENDAR_MODEL_ID,
)

DEFAULT_SPECIFICATION = CALENDAR_V1_0_1
