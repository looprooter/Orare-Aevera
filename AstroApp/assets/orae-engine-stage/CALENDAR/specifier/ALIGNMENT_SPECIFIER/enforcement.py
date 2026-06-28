"""Alignment validation — constraint checks only; no structure mutation."""

from __future__ import annotations

from CALENDAR.indexer.calendar.instances import CalendarDayInstance, CalendarRegistry
from CALENDAR.specifier.specification import (
    CalendarSpecification,
    illumination_label_for_column,
)
from CALENDAR.specifier.ALIGNMENT_SPECIFIER.alignment_rules import (
    ANCHOR_COLUMN_INDEX,
    LUNAR_WEEK_ANCHOR_LABELS,
    LUNAR_WEEK_COLUMNS,
    day_position_matches_column,
    is_valid_lunar_week_anchor_label,
)


class CalendarAlignmentError(ValueError):
    """Raised when indexed calendar structure violates alignment constraints."""


def validate_alignment(
    calendar_registry: CalendarRegistry,
    *,
    spec: CalendarSpecification | None = None,
) -> None:
    """
    Enforce ALIGNMENT_SPECIFIER invariants on an indexed CalendarRegistry.

    Raises CalendarAlignmentError on any violation.
    """
    del spec
    violations: list[str] = []

    for day in calendar_registry.calendar_days:
        if day.lunar_week_index < 0:
            continue
        if day.lunar_week_day_index < 1:
            violations.append(
                f"day ({day.zodiac_window_index},{day.day_ordinal}): "
                f"lunar_week_day_index {day.lunar_week_day_index} invalid"
            )
            continue
        if not day_position_matches_column(day.lunar_week_day_index, day.lunar_week_day_index):
            violations.append(
                f"day ({day.zodiac_window_index},{day.day_ordinal}): "
                "position/column mismatch"
            )
        if day.lunar_week_day_index == ANCHOR_COLUMN_INDEX:
            label = day.lunar_phase_label
            if label is not None and not is_valid_lunar_week_anchor_label(label):
                violations.append(
                    f"day ({day.zodiac_window_index},{day.day_ordinal}): "
                    f"column 1 label {label!r} is not a quarter anchor"
                )
        elif (
            day.lunar_week_day_index <= LUNAR_WEEK_COLUMNS
            and day.lunar_phase_label in LUNAR_WEEK_ANCHOR_LABELS
        ):
            violations.append(
                f"day ({day.zodiac_window_index},{day.day_ordinal}): "
                f"quarter anchor {day.lunar_phase_label!r} outside column 1"
            )

    _validate_week_row_integrity(calendar_registry.calendar_days, violations)
    _validate_no_duplicate_columns_per_week(calendar_registry.calendar_days, violations)

    if violations:
        sample = "; ".join(violations[:5])
        raise CalendarAlignmentError(
            f"alignment validation failed ({len(violations)} issues): {sample}"
        )


def validate_misaligned_example_fails() -> None:
    """Sanity helper for tests — deliberately misaligned day must fail."""
    bad = CalendarDayInstance(
        zodiac_window_index=0,
        day_ordinal=1,
        start_mayan_atomic_s=0.0,
        end_mayan_atomic_s=86400.0,
        zodiac_sign="aries",
        lunar_week_index=0,
        lunar_week_day_index=2,
        lunar_phase_label="New Moon",
    )
    registry = CalendarRegistry(
        calendar_spec_id="test",
        cosmology_version="cosmology_v1",
        legacy_calendar_model_id="calendar_v1.0",
        calendar_days=(bad,),
    )
    try:
        validate_alignment(registry)
    except CalendarAlignmentError:
        return
    raise AssertionError("expected CalendarAlignmentError for misaligned structure")


def _validate_week_row_integrity(
    days: tuple[CalendarDayInstance, ...],
    violations: list[str],
) -> None:
    by_week: dict[int, list[CalendarDayInstance]] = {}
    for day in days:
        if day.lunar_week_index < 0:
            continue
        by_week.setdefault(day.lunar_week_index, []).append(day)

    for week_index, week_days in by_week.items():
        columns = [d.lunar_week_day_index for d in week_days]
        if len(columns) != len(set(columns)):
            violations.append(f"lunar week {week_index}: duplicate column assignment")


def _validate_no_duplicate_columns_per_week(
    days: tuple[CalendarDayInstance, ...],
    violations: list[str],
) -> None:
    by_week: dict[int, dict[int, CalendarDayInstance]] = {}
    for day in days:
        if day.lunar_week_index < 0:
            continue
        week = by_week.setdefault(day.lunar_week_index, {})
        col = day.lunar_week_day_index
        if col in week:
            violations.append(
                f"lunar week {day.lunar_week_index}: column {col} assigned twice"
            )
        week[col] = day


def expected_phase_label_for_day(
    day: CalendarDayInstance,
    week_anchor: str | None,
) -> str | None:
    """Derive expected illumination label from anchor + column (Rule 4)."""
    if day.lunar_week_day_index <= 0:
        return None
    return illumination_label_for_column(week_anchor, day.lunar_week_day_index)
