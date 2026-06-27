"""Calendar registry validation and policy-leakage guardrails."""

from __future__ import annotations

import ast
from pathlib import Path

from CALENDAR.indexer.calendar.instances import CalendarDayInstance, CalendarRegistry
from CALENDAR.specifier import CalendarSpecification
from CALENDAR.specifier.ALIGNMENT_SPECIFIER.enforcement import (
    CalendarAlignmentError,
    validate_alignment,
)

FORBIDDEN_DYNAMIC_INDEXER_KEYWORDS = frozenset(
    {"week", "panel", "overflow", "column", "grid"}
)


class CalendarStructureError(ValueError):
    """Raised when calendar structure violates CALENDAR_SPECIFIER rules."""


FORBIDDEN_INDEXER_PROJECTION_FIELDS = frozenset(
    {"panel_membership", "is_overflow_prev", "is_overflow_next"}
)


def assert_indexer_has_no_projection_fields(calendar_registry: CalendarRegistry) -> None:
    """Phase 11.9 — indexed days must not carry synthesizer/UI projection metadata."""
    for day in calendar_registry.calendar_days:
        if day.panel_membership:
            raise CalendarStructureError(
                f"indexer assigned panel_membership on "
                f"({day.zodiac_window_index},{day.day_ordinal})"
            )
        if day.is_overflow_prev or day.is_overflow_next:
            raise CalendarStructureError(
                f"indexer assigned overflow flags on "
                f"({day.zodiac_window_index},{day.day_ordinal})"
            )


def validate_calendar_structure(
    calendar_registry: CalendarRegistry,
    spec: CalendarSpecification,
) -> None:
    """Validate ordinal sequencing and lunar-week invariants."""
    violations: list[str] = []

    by_window: dict[int, list[CalendarDayInstance]] = {}
    for day in calendar_registry.calendar_days:
        by_window.setdefault(day.zodiac_window_index, []).append(day)

    for window_index, days in by_window.items():
        sorted_days = sorted(days, key=lambda d: d.start_mayan_atomic_s)
        ordinals = [d.day_ordinal for d in sorted_days]
        n = len(ordinals)
        if ordinals != list(range(1, n + 1)):
            violations.append(f"window {window_index}: ordinals not 1..{n}")

    for day in calendar_registry.calendar_days:
        if day.lunar_week_index >= 0 and day.lunar_week_day_index < 1:
            violations.append(
                f"day ({day.zodiac_window_index},{day.day_ordinal}): "
                f"invalid lunar_week_day_index {day.lunar_week_day_index}"
            )

    if violations:
        raise CalendarStructureError(
            f"structure validation failed ({len(violations)}): {violations[0]}"
        )

    try:
        validate_alignment(calendar_registry, spec=spec)
    except CalendarAlignmentError as exc:
        raise CalendarStructureError(str(exc)) from exc

    assert_indexer_has_no_projection_fields(calendar_registry)


def assert_no_policy_leakage(source_module_path: Path) -> None:
    """
    Fail if DYNAMIC_CYCLE_INDEXER source contains calendar layout keywords.

    Phase 10 separation guardrail.
    """
    text = source_module_path.read_text(encoding="utf-8")
    tree = ast.parse(text)
    docstring = ast.get_docstring(tree) or ""
    searchable = text
    for token in FORBIDDEN_DYNAMIC_INDEXER_KEYWORDS:
        if token in docstring.lower():
            raise CalendarStructureError(
                f"policy leakage in {source_module_path.name} docstring: {token!r}"
            )
        if _token_in_identifiers_or_strings(tree, token):
            raise CalendarStructureError(
                f"policy leakage in {source_module_path.name}: forbidden {token!r}"
            )
        if token in searchable.lower() and token not in docstring.lower():
            if _count_outside_docstring(text, token, docstring) > 0:
                raise CalendarStructureError(
                    f"policy leakage in {source_module_path.name}: forbidden {token!r}"
                )


def _token_in_identifiers_or_strings(tree: ast.AST, token: str) -> bool:
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and token in node.id.lower():
            return True
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            if token in node.value.lower():
                return True
        if isinstance(node, ast.Attribute) and token in node.attr.lower():
            return True
    return False


def _count_outside_docstring(full_text: str, token: str, docstring: str) -> int:
    body = full_text
    if docstring and docstring in full_text:
        body = full_text.replace(docstring, "", 1)
    return body.lower().count(token)
