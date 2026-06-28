"""
Alignment constraint rules for calendar_v1-0-1 (Phase 9.5).

ALIGNMENT_SPECIFIER defines WHAT MUST BE TRUE — not structure, indexing, or layout.

Rules:
  1. Solar year alignment — Aries ingress; Aries Day 1 = Solar Year Day 1
  2. Season alignment — equinoxes/solstices on Day 1 of named solar months
  3. Lunar week alignment — quarter phases anchor Day 1 of each lunar week
  4. Phase-to-column alignment — column 1 = anchor phase; columns 2–9 = derived illumination
  5. Column position is semantically fixed — day position N MUST equal column N (1..9)
  6. Solar–lunar coupling — 1:1 temporal intervals; solar ordinal displayed only
  7. Alignment is not structure — no rows/panels/padding/overflow/grid in this module
  8. Indexer must respect alignment — alignment overrides derived grouping
  9. Synthesizer must not re-align — group only; never shift or reorder for aesthetics
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

# ---------------------------------------------------------------------------
# Rule 1 — Solar year alignment
# ---------------------------------------------------------------------------
SOLAR_YEAR_START_SIGN = "ARIES"

# ---------------------------------------------------------------------------
# Rule 2 — Season alignment (Day 1 of solar month)
# ---------------------------------------------------------------------------
SEASONAL_MONTH_1_ANCHOR_BY_SIGN: Mapping[str, str] = {
    "ARIES": "VERNAL_EQUINOX",
    "CANCER": "SUMMER_SOLSTICE",
    "LIBRA": "AUTUMNAL_EQUINOX",
    "CAPRICORN": "WINTER_SOLSTICE",
}

SEASONAL_MONTH_1_ANCHOR_BOUNDARY_IDS: Mapping[str, str] = {
    "aries": "vernal_equinox",
    "cancer": "summer_solstice",
    "libra": "autumnal_equinox",
    "capricorn": "winter_solstice",
}

# Convenience alias (Rule 2 primary anchor name)
SEASONAL_MONTH_1_ANCHOR = "VERNAL_EQUINOX"

# ---------------------------------------------------------------------------
# Rule 3 — Lunar week alignment (Day 1 anchors)
# ---------------------------------------------------------------------------
LUNAR_WEEK_ANCHORS: tuple[str, ...] = (
    "NEW_MOON",
    "FIRST_QUARTER",
    "FULL_MOON",
    "LAST_QUARTER",
)

LUNAR_WEEK_ANCHOR_BOUNDARY_IDS: frozenset[str] = frozenset(
    {
        "new_moon",
        "first_quarter",
        "full_moon",
        "last_quarter",
    }
)

LUNAR_WEEK_ANCHOR_LABELS: frozenset[str] = frozenset(
    {
        "New Moon",
        "First Quarter",
        "Full Moon",
        "Last Quarter",
    }
)

# ---------------------------------------------------------------------------
# Rules 4–5 — Phase-to-column and fixed column semantics
# ---------------------------------------------------------------------------
LUNAR_WEEK_COLUMNS = 9
ANCHOR_COLUMN_INDEX = 1
DERIVED_ILLUMINATION_COLUMN_START = 2
DERIVED_ILLUMINATION_COLUMN_END = 9

# ---------------------------------------------------------------------------
# Rules 8–9 — Layer obligations (declarative; not enforced at runtime in 9.5)
# ---------------------------------------------------------------------------
INDEXER_MUST_RESPECT_ALIGNMENT = True
SYNTHESIZER_MUST_NOT_REALIGN = True

PROHIBITED_ALIGNMENT_MUTATION_LAYERS: frozenset[str] = frozenset(
    {
        "UI",
        "API",
        "CALENDAR_SYNTHESIZER",
    }
)

RESPONSIBLE_ALIGNMENT_VALIDATION_LAYERS: frozenset[str] = frozenset(
    {
        "CALENDAR_INDEXER",
        "DYNAMIC_CYCLE_INDEXER",
    }
)


@dataclass(frozen=True)
class AlignmentRule:
    """Declarative alignment constraint — no timestamps, no structure."""

    rule_id: str
    name: str
    summary: str
    authoritative_layer: str = "ALIGNMENT_SPECIFIER"
    consumed_by: tuple[str, ...] = ("CALENDAR_INDEXER",)
    prohibited_from_defining: tuple[str, ...] = (
        "UI",
        "API",
        "CALENDAR_SYNTHESIZER",
    )


ALIGNMENT_RULES: tuple[AlignmentRule, ...] = (
    AlignmentRule(
        rule_id="ALIGN-1",
        name="Solar year alignment",
        summary="Solar year begins at Aries ingress; Aries Day 1 = Solar Year Day 1.",
    ),
    AlignmentRule(
        rule_id="ALIGN-2",
        name="Season alignment",
        summary="Equinoxes and solstices occur on Day 1 of Aries, Cancer, Libra, Capricorn.",
    ),
    AlignmentRule(
        rule_id="ALIGN-3",
        name="Lunar week alignment",
        summary="New/First Quarter/Full/Last Moon each anchor Day 1 of a lunar week.",
    ),
    AlignmentRule(
        rule_id="ALIGN-4",
        name="Phase-to-column alignment",
        summary="Column 1 = anchor phase day; columns 2–9 = derived illumination progression.",
    ),
    AlignmentRule(
        rule_id="ALIGN-5",
        name="Fixed column semantics",
        summary="Lunar week day position N MUST equal column index N (1..9); no reflow.",
    ),
    AlignmentRule(
        rule_id="ALIGN-6",
        name="Solar–lunar coupling",
        summary="Solar and lunar month days share identical [start,end); display solar ordinal only.",
    ),
    AlignmentRule(
        rule_id="ALIGN-7",
        name="Alignment is not structure",
        summary="Alignment does not define rows, panels, padding, overflow, or grid layout.",
    ),
    AlignmentRule(
        rule_id="ALIGN-8",
        name="Indexer respects alignment",
        summary="If grouping conflicts with alignment, alignment wins.",
        consumed_by=("CALENDAR_INDEXER", "DYNAMIC_CYCLE_INDEXER"),
    ),
    AlignmentRule(
        rule_id="ALIGN-9",
        name="Synthesizer must not re-align",
        summary="Synthesizer may group only; never shift, reinterpret, or reorder anchors.",
        consumed_by=("CALENDAR_SYNTHESIZER",),
        prohibited_from_defining=("CALENDAR_SYNTHESIZER", "UI", "API"),
    ),
)


def day_position_matches_column(day_position: int, column_index: int) -> bool:
    """Rule 5 — day position in lunar week must equal column index."""
    return day_position == column_index


def is_anchor_column(column_index: int) -> bool:
    """Rule 4 — column 1 is the anchor phase day."""
    return column_index == ANCHOR_COLUMN_INDEX


def is_derived_illumination_column(column_index: int) -> bool:
    """Rule 4 — columns 2–9 carry derived illumination progression."""
    return DERIVED_ILLUMINATION_COLUMN_START <= column_index <= DERIVED_ILLUMINATION_COLUMN_END


def is_valid_lunar_week_anchor_boundary(boundary_id: str) -> bool:
    """Rule 3 — only quarter phase boundaries may anchor lunar weeks."""
    return boundary_id.lower() in LUNAR_WEEK_ANCHOR_BOUNDARY_IDS


def is_valid_lunar_week_anchor_label(label: str) -> bool:
    """Rule 3 — human-readable phase labels for anchors."""
    return label in LUNAR_WEEK_ANCHOR_LABELS


def season_anchor_for_sign(sign: str) -> str | None:
    """Rule 2 — boundary_id for seasonal anchor on Day 1, if defined."""
    return SEASONAL_MONTH_1_ANCHOR_BOUNDARY_IDS.get(sign.lower())


def validate_lunar_week_column_assignment(
    *,
    lunar_week_day_index: int,
    column_index: int,
) -> bool:
    """Rule 5 — indexed day position must match assigned column (no fixed width cap)."""
    if lunar_week_day_index < 1 or column_index < 1:
        return False
    return day_position_matches_column(lunar_week_day_index, column_index)


def validate_anchor_on_column_one(
    *,
    column_index: int,
    is_phase_transition_day: bool,
) -> bool:
    """Rule 3/4 — phase transition days must occupy column 1 when present as anchor."""
    if not is_phase_transition_day:
        return True
    return column_index == ANCHOR_COLUMN_INDEX
