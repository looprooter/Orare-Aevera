"""
Structure rule definitions for calendar_v1-0-1 (Phase 10).

Plain-English authority: CALENDAR_SPECIFIER/README.md and ALIGNMENT_SPECIFIER/README.md.
This module holds constants and mapping definitions only — no indexing, no timestamps.
"""

from __future__ import annotations

# SI-day partition (Rule 7 / Rule 8).
CALENDAR_DAY_SECONDS = 86400.0

# Lunar-week construction chunk (legacy Phase 10 ontology — not a structural cap post-11.9).
LUNAR_WEEK_CONSTRUCTION_CHUNK_SIZE = 8
# Illumination label lattice spans columns 1–9 (Phase 16B).
LUNAR_WEEK_MAX_COLUMNS = 9

# Column mapping: day position N maps to column N (ALIGN Rule 5).
COLUMN_POSITION_IS_DAY_ORDINAL_IN_WEEK = True

# Overflow: days from adjacent zodiac windows cohabiting a lunar week row remain visible
# (Month Panel Rule E). Membership is derived from lunar-week cohabitation, not time overlap.
OVERFLOW_DEFINITION = (
    "A day from zodiac window W appears as overflow on panel P when it shares "
    "lunar_week_index with an in-month day for P and W != P."
)

# Solar ↔ lunar coupling (Rule 5 / ALIGN-6): one CalendarDayInstance interval per SI day;
# solar day_ordinal is the displayed month-cell label only.
SOLAR_LUNAR_COUPLING_ONE_TO_ONE = True
SOLAR_ORDINAL_DISPLAY_ONLY = True

# Illumination labels for columns 2–9 are defined in specification.ILLUMINATION_BY_WEEK_ANCHOR.
