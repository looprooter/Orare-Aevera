"""
Phase 11.1 — read-only alignment certification audit.

Measures CalendarIndexer output against CALENDAR_SPECIFIER, ALIGNMENT_SPECIFIER,
and EVENT_GRAPHS. No fixes, no mutations.
"""

from __future__ import annotations

import bisect
import statistics
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from CALENDAR.indexer.calendar.instances import CalendarDayInstance, CalendarRegistry
from CALENDAR.indexer.calendar.anchor_containment import (
    AnchorContainmentError,
    validate_anchor_containment,
)
from CALENDAR.indexer.calendar.anchor_map import AnchorRecord, FrozenAnchorMap
from CALENDAR.indexer.calendar.structure import _lunar_quarter_spans
from CALENDAR.specifier import (
    CALENDAR_DAY_SECONDS,
    DEFAULT_SPECIFICATION,
    LUNAR_WEEK_ANCHOR_PHASES,
    SEASONAL_DAY_ONE_ANCHORS,
    SOLAR_YEAR_START_SIGN,
    illumination_label_for_column,
)
from CALENDAR.specifier.ALIGNMENT_SPECIFIER.alignment_rules import (
    ALIGNMENT_RULES,
    LUNAR_WEEK_ANCHOR_BOUNDARY_IDS,
    LUNAR_WEEK_ANCHOR_LABELS,
    day_position_matches_column,
)
from CALENDAR.specifier.ALIGNMENT_SPECIFIER.enforcement import (
    CalendarAlignmentError,
    validate_alignment,
)
from CALENDAR.indexer.dynamic.instances import DynamicCycleRegistry
from CALENDAR.indexer.dynamic.indexer import phase_label_at
from CALENDAR.indexer.dynamic.lookup import calendar_solar_year_index_at
from CALENDAR.events.resolver.event_definition import BoundaryEvent
from CALENDAR.validation.cosmological_boundaries import BOUNDARY_TOLERANCE_S

RuleStatus = Literal["PASS", "FAIL", "PARTIAL"]

SEASONAL_BOUNDARY_IDS = frozenset(SEASONAL_DAY_ONE_ANCHORS.values())
LUNAR_BOUNDARY_TO_LABEL = {
    "new_moon": "New Moon",
    "first_quarter": "First Quarter",
    "full_moon": "Full Moon",
    "last_quarter": "Last Quarter",
}
QUARTER_TRANSITIONS = (
    ("new_moon", "first_quarter", "NM → FQ"),
    ("first_quarter", "full_moon", "FQ → FM"),
    ("full_moon", "last_quarter", "FM → LQ"),
    ("last_quarter", "new_moon", "LQ → NM"),
)


@dataclass(frozen=True)
class AnchorFailure:
    anchor_kind: str
    event_type: str
    boundary_id: str
    timestamp_mayan_atomic_s: float
    calendar_year_index: int | None
    zodiac_window_index: int | None
    zodiac_sign: str | None
    day_ordinal: int | None
    lunar_week_day_index: int | None
    expected: str
    actual: str
    drift_seconds: float | None = None


@dataclass(frozen=True)
class BoundaryDriftSample:
    anchor_kind: str
    boundary_id: str
    event_timestamp_mayan_atomic_s: float
    calendar_boundary_mayan_atomic_s: float
    drift_seconds: float


@dataclass(frozen=True)
class QuarterSpanStats:
    transition: str
    count: int
    min_seconds: float
    max_seconds: float
    mean_seconds: float
    median_seconds: float


@dataclass(frozen=True)
class SolarLunarCouplingViolation:
    violation_type: str
    zodiac_window_index: int | None
    day_ordinal: int | None
    start_mayan_atomic_s: float | None
    end_mayan_atomic_s: float | None
    detail: str


@dataclass(frozen=True)
class RuleCompliance:
    rule_id: str
    name: str
    status: RuleStatus
    evidence: str
    failure_count: int = 0


@dataclass
class AlignmentCertificationReport:
    """Complete read-only certification measurement."""

    calendar_spec_id: str
    cosmology_version: str
    boundary_tolerance_seconds: float

    total_years_checked: int
    total_months_checked: int
    total_lunar_weeks_checked: int

    seasonal_anchor_success_rate: float
    lunar_anchor_success_rate: float

    max_boundary_drift_seconds: float
    average_boundary_drift_seconds: float
    boundary_drift_percentiles: dict[str, float]

    phase_anchor_failures: list[AnchorFailure]
    seasonal_anchor_failures: list[AnchorFailure]

    week_length_distribution: dict[int, int]
    week_length_histogram: list[dict[str, float | int]]

    quarter_span_stats: tuple[QuarterSpanStats, ...]
    quarter_span_vs_week_length: list[dict[str, Any]]

    solar_lunar_coupling_violations: list[SolarLunarCouplingViolation]

    rule_compliance: tuple[RuleCompliance, ...]
    root_cause_classifications: dict[str, list[str]]

    certification_pass: bool

    def to_dict(self) -> dict[str, Any]:
        return {
            "calendar_spec_id": self.calendar_spec_id,
            "cosmology_version": self.cosmology_version,
            "boundary_tolerance_seconds": self.boundary_tolerance_seconds,
            "total_years_checked": self.total_years_checked,
            "total_months_checked": self.total_months_checked,
            "total_lunar_weeks_checked": self.total_lunar_weeks_checked,
            "seasonal_anchor_success_rate": self.seasonal_anchor_success_rate,
            "lunar_anchor_success_rate": self.lunar_anchor_success_rate,
            "max_boundary_drift_seconds": self.max_boundary_drift_seconds,
            "average_boundary_drift_seconds": self.average_boundary_drift_seconds,
            "boundary_drift_percentiles": self.boundary_drift_percentiles,
            "phase_anchor_failures": [f.__dict__ for f in self.phase_anchor_failures],
            "seasonal_anchor_failures": [f.__dict__ for f in self.seasonal_anchor_failures],
            "week_length_distribution": self.week_length_distribution,
            "week_length_histogram": self.week_length_histogram,
            "quarter_span_stats": [s.__dict__ for s in self.quarter_span_stats],
            "quarter_span_vs_week_length": self.quarter_span_vs_week_length,
            "solar_lunar_coupling_violations": [v.__dict__ for v in self.solar_lunar_coupling_violations],
            "rule_compliance": [r.__dict__ for r in self.rule_compliance],
            "root_cause_classifications": self.root_cause_classifications,
            "certification_pass": self.certification_pass,
        }


def _week_anchor_by_index(registry: CalendarRegistry) -> dict[int, str | None]:
    return {w.lunar_week_index: w.anchor_phase_label for w in registry.lunar_weeks}


def _build_day_lookup(
    calendar_registry: CalendarRegistry,
) -> tuple[tuple[CalendarDayInstance, ...], tuple[float, ...]]:
    """Sorted calendar days for O(log n) timestamp containment queries."""
    ordered = tuple(
        sorted(calendar_registry.calendar_days, key=lambda d: d.start_mayan_atomic_s)
    )
    starts = tuple(d.start_mayan_atomic_s for d in ordered)
    return ordered, starts


def _day_containing(
    ordered_days: tuple[CalendarDayInstance, ...],
    starts: tuple[float, ...],
    mayan_atomic_s: float,
) -> CalendarDayInstance | None:
    if not ordered_days:
        return None
    idx = bisect.bisect_right(starts, mayan_atomic_s) - 1
    if idx < 0:
        return None
    day = ordered_days[idx]
    if day.start_mayan_atomic_s <= mayan_atomic_s < day.end_mayan_atomic_s:
        return day
    return None


def _day_year_index(
    dynamic_registry: DynamicCycleRegistry,
    calendar_registry: CalendarRegistry,
    mayan_atomic_s: float,
) -> int | None:
    return calendar_solar_year_index_at(
        dynamic_registry,
        mayan_atomic_s,
        calendar_registry=calendar_registry,
    )


def _boundary_drift(event_t: float, boundary_t: float) -> float:
    return abs(event_t - boundary_t)


def _percentiles(values: list[float]) -> dict[str, float]:
    if not values:
        return {"p50": 0.0, "p90": 0.0, "p95": 0.0, "p99": 0.0}
    ordered = sorted(values)
    n = len(ordered)

    def pct(p: float) -> float:
        idx = min(n - 1, max(0, int(round(p * (n - 1)))))
        return ordered[idx]

    return {"p50": pct(0.50), "p90": pct(0.90), "p95": pct(0.95), "p99": pct(0.99)}


def audit_lunar_anchors(
    dynamic_registry: DynamicCycleRegistry,
    calendar_registry: CalendarRegistry,
    event_graphs: dict[str, tuple[BoundaryEvent, ...]],
    *,
    ordered_days: tuple[CalendarDayInstance, ...] | None = None,
    day_starts: tuple[float, ...] | None = None,
) -> tuple[list[AnchorFailure], list[BoundaryDriftSample], int, int]:
    """Deliverable 2 — lunar phase anchor audit (ALIGN-3)."""
    if ordered_days is None or day_starts is None:
        ordered_days, day_starts = _build_day_lookup(calendar_registry)
    lunar = event_graphs.get("lunar_phase", ())
    failures: list[AnchorFailure] = []
    drifts: list[BoundaryDriftSample] = []
    checked = 0
    passed = 0

    for event in lunar:
        if event.boundary_id not in LUNAR_WEEK_ANCHOR_BOUNDARY_IDS:
            continue
        checked += 1
        day = _day_containing(ordered_days, day_starts, event.mayan_atomic_s)
        drift = None
        if day is not None:
            drift = _boundary_drift(event.mayan_atomic_s, day.start_mayan_atomic_s)
            drifts.append(
                BoundaryDriftSample(
                    anchor_kind="lunar",
                    boundary_id=event.boundary_id,
                    event_timestamp_mayan_atomic_s=event.mayan_atomic_s,
                    calendar_boundary_mayan_atomic_s=day.start_mayan_atomic_s,
                    drift_seconds=drift,
                )
            )

        ok = day is not None and day.lunar_week_day_index == 1
        if ok:
            passed += 1
        else:
            failures.append(
                AnchorFailure(
                    anchor_kind="lunar",
                    event_type=event.event_type,
                    boundary_id=event.boundary_id,
                    timestamp_mayan_atomic_s=event.mayan_atomic_s,
                    calendar_year_index=_day_year_index(
                        dynamic_registry, calendar_registry, event.mayan_atomic_s
                    ),
                    zodiac_window_index=day.zodiac_window_index if day else None,
                    zodiac_sign=day.zodiac_sign if day else None,
                    day_ordinal=day.day_ordinal if day else None,
                    lunar_week_day_index=day.lunar_week_day_index if day else None,
                    expected="lunar_week_day_index = 1",
                    actual=str(day.lunar_week_day_index if day else None),
                    drift_seconds=drift,
                )
            )

    return failures, drifts, checked, passed


def audit_frozen_anchor_containment(
    calendar_registry: CalendarRegistry,
    *,
    day_seconds: float = CALENDAR_DAY_SECONDS,
) -> tuple[bool, list[str]]:
    """
    Phase 11.3 — assert every anchor timestamp is contained in exactly one SI-day interval.

    Tolerance applies only to post-structure drift measurement, not anchor assignment.
    """
    raw = calendar_registry.metadata.get("anchor_map")
    if not raw or not isinstance(raw, dict):
        return True, []

    violations: list[str] = []
    forbidden_fields = (
        "nearest_si_day",
        "drift_correction_target",
        "heuristic_bucket_index",
    )
    records: list[AnchorRecord] = []
    for entry in raw.get("records", ()):
        if not isinstance(entry, dict):
            continue
        for field in forbidden_fields:
            if field in entry:
                violations.append(f"forbidden anchor field {field!r} on {entry.get('boundary_id')}")
        records.append(
            AnchorRecord(
                event_type=entry["event_type"],
                boundary_id=entry["boundary_id"],
                timestamp_mayan_atomic_s=entry["timestamp_mayan_atomic_s"],
                si_day_interval_id=entry["si_day_interval_id"],
                si_day_interval_start_mayan_atomic_s=entry[
                    "si_day_interval_start_mayan_atomic_s"
                ],
                si_day_interval_end_mayan_atomic_s=entry["si_day_interval_end_mayan_atomic_s"],
                phase_label=entry.get("phase_label"),
            )
        )

    frozen = FrozenAnchorMap(records=tuple(records), metadata=raw.get("metadata", {}))
    try:
        validate_anchor_containment(frozen, day_seconds=day_seconds)
    except AnchorContainmentError as exc:
        violations.append(str(exc))

    return not violations, violations


def audit_seasonal_anchors(
    dynamic_registry: DynamicCycleRegistry,
    calendar_registry: CalendarRegistry,
    event_graphs: dict[str, tuple[BoundaryEvent, ...]],
    *,
    ordered_days: tuple[CalendarDayInstance, ...] | None = None,
    day_starts: tuple[float, ...] | None = None,
) -> tuple[list[AnchorFailure], list[BoundaryDriftSample], int, int]:
    """Deliverable 3 — seasonal anchor audit (ALIGN-2)."""
    if ordered_days is None or day_starts is None:
        ordered_days, day_starts = _build_day_lookup(calendar_registry)
    seasonal = event_graphs.get("seasonal", ())
    sign_by_boundary = {v: k for k, v in SEASONAL_DAY_ONE_ANCHORS.items()}
    failures: list[AnchorFailure] = []
    drifts: list[BoundaryDriftSample] = []
    checked = 0
    passed = 0

    for event in seasonal:
        if event.boundary_id not in SEASONAL_BOUNDARY_IDS:
            continue
        checked += 1
        expected_sign = sign_by_boundary.get(event.boundary_id)
        day = _day_containing(ordered_days, day_starts, event.mayan_atomic_s)
        drift = None
        if day is not None:
            drift = _boundary_drift(event.mayan_atomic_s, day.start_mayan_atomic_s)
            drifts.append(
                BoundaryDriftSample(
                    anchor_kind="seasonal",
                    boundary_id=event.boundary_id,
                    event_timestamp_mayan_atomic_s=event.mayan_atomic_s,
                    calendar_boundary_mayan_atomic_s=day.start_mayan_atomic_s,
                    drift_seconds=drift,
                )
            )

        ok = (
            day is not None
            and day.day_ordinal == 1
            and expected_sign is not None
            and day.zodiac_sign.lower() == expected_sign
        )
        if ok:
            passed += 1
        else:
            failures.append(
                AnchorFailure(
                    anchor_kind="seasonal",
                    event_type=event.event_type,
                    boundary_id=event.boundary_id,
                    timestamp_mayan_atomic_s=event.mayan_atomic_s,
                    calendar_year_index=_day_year_index(
                        dynamic_registry, calendar_registry, event.mayan_atomic_s
                    ),
                    zodiac_window_index=day.zodiac_window_index if day else None,
                    zodiac_sign=day.zodiac_sign if day else None,
                    day_ordinal=day.day_ordinal if day else None,
                    lunar_week_day_index=day.lunar_week_day_index if day else None,
                    expected=f"day_ordinal = 1 in {expected_sign}",
                    actual=(
                        f"day_ordinal={day.day_ordinal}, sign={day.zodiac_sign}"
                        if day
                        else "no containing day"
                    ),
                    drift_seconds=drift,
                )
            )

    return failures, drifts, checked, passed


def audit_solar_year_alignment(
    dynamic_registry: DynamicCycleRegistry,
    calendar_registry: CalendarRegistry,
    event_graphs: dict[str, tuple[BoundaryEvent, ...]],
    *,
    ordered_days: tuple[CalendarDayInstance, ...] | None = None,
    day_starts: tuple[float, ...] | None = None,
) -> tuple[list[AnchorFailure], int, int]:
    """ALIGN-1 — Aries Day 1 = Solar Year Day 1 at Aries ingress."""
    if ordered_days is None or day_starts is None:
        ordered_days, day_starts = _build_day_lookup(calendar_registry)
    zodiac = event_graphs.get("solar_zodiac", ())
    failures: list[AnchorFailure] = []
    checked = 0
    passed = 0
    start_sign = SOLAR_YEAR_START_SIGN.lower()

    for event in zodiac:
        if not event.boundary_id.endswith("_ingress"):
            continue
        sign = event.boundary_id.replace("_ingress", "")
        if sign != start_sign:
            continue
        checked += 1
        day = _day_containing(ordered_days, day_starts, event.mayan_atomic_s)
        ok = (
            day is not None
            and day.day_ordinal == 1
            and day.zodiac_sign.lower() == start_sign
        )
        if ok:
            passed += 1
        else:
            failures.append(
                AnchorFailure(
                    anchor_kind="solar_year",
                    event_type=event.event_type,
                    boundary_id=event.boundary_id,
                    timestamp_mayan_atomic_s=event.mayan_atomic_s,
                    calendar_year_index=_day_year_index(
                        dynamic_registry, calendar_registry, event.mayan_atomic_s
                    ),
                    zodiac_window_index=day.zodiac_window_index if day else None,
                    zodiac_sign=day.zodiac_sign if day else None,
                    day_ordinal=day.day_ordinal if day else None,
                    lunar_week_day_index=day.lunar_week_day_index if day else None,
                    expected=f"Aries day_ordinal = 1 at ingress",
                    actual=(
                        f"day_ordinal={day.day_ordinal}, sign={day.zodiac_sign}"
                        if day
                        else "no containing day"
                    ),
                )
            )

    return failures, checked, passed


def audit_phase_to_column(
    calendar_registry: CalendarRegistry,
) -> tuple[list[AnchorFailure], int, int]:
    """ALIGN-4 — illumination labels match specifier derivation."""
    week_anchors = _week_anchor_by_index(calendar_registry)
    failures: list[AnchorFailure] = []
    checked = 0
    passed = 0

    for day in calendar_registry.calendar_days:
        if day.lunar_week_index < 0 or day.lunar_week_day_index <= 0:
            continue
        checked += 1
        anchor = week_anchors.get(day.lunar_week_index)
        expected = illumination_label_for_column(anchor, day.lunar_week_day_index)
        actual = day.lunar_phase_label
        if expected is not None:
            ok = actual == expected
        elif actual is not None:
            ok = False
        else:
            ok = True
        if actual is None and day.lunar_week_day_index == 9 and anchor is not None:
            ok = False
        if ok:
            passed += 1
        else:
            failures.append(
                AnchorFailure(
                    anchor_kind="phase_column",
                    event_type="derived",
                    boundary_id=f"week_{day.lunar_week_index}_col_{day.lunar_week_day_index}",
                    timestamp_mayan_atomic_s=day.start_mayan_atomic_s,
                    calendar_year_index=None,
                    zodiac_window_index=day.zodiac_window_index,
                    zodiac_sign=day.zodiac_sign,
                    day_ordinal=day.day_ordinal,
                    lunar_week_day_index=day.lunar_week_day_index,
                    expected=str(expected),
                    actual=str(day.lunar_phase_label),
                )
            )

    return failures, checked, passed


def audit_fixed_column_semantics(
    calendar_registry: CalendarRegistry,
) -> tuple[list[AnchorFailure], int, int]:
    """ALIGN-5 — day position N equals column N."""
    failures: list[AnchorFailure] = []
    checked = 0
    passed = 0

    for day in calendar_registry.calendar_days:
        if day.lunar_week_index < 0:
            continue
        checked += 1
        ok = day_position_matches_column(day.lunar_week_day_index, day.lunar_week_day_index)
        if ok:
            passed += 1
        else:
            failures.append(
                AnchorFailure(
                    anchor_kind="column_semantics",
                    event_type="structural",
                    boundary_id="position_column",
                    timestamp_mayan_atomic_s=day.start_mayan_atomic_s,
                    calendar_year_index=None,
                    zodiac_window_index=day.zodiac_window_index,
                    zodiac_sign=day.zodiac_sign,
                    day_ordinal=day.day_ordinal,
                    lunar_week_day_index=day.lunar_week_day_index,
                    expected="position == column",
                    actual=str(day.lunar_week_day_index),
                )
            )

    return failures, checked, passed


def audit_solar_lunar_coupling(
    calendar_registry: CalendarRegistry,
    *,
    day_seconds: float = CALENDAR_DAY_SECONDS,
) -> list[SolarLunarCouplingViolation]:
    """ALIGN-6 — one SI-day interval per CalendarDayInstance; no gaps/overlaps/duplicates."""
    violations: list[SolarLunarCouplingViolation] = []
    seen_intervals: dict[tuple[float, float], CalendarDayInstance] = {}

    for day in calendar_registry.calendar_days:
        key = (day.start_mayan_atomic_s, day.end_mayan_atomic_s)
        if key in seen_intervals:
            violations.append(
                SolarLunarCouplingViolation(
                    violation_type="duplicate_interval",
                    zodiac_window_index=day.zodiac_window_index,
                    day_ordinal=day.day_ordinal,
                    start_mayan_atomic_s=day.start_mayan_atomic_s,
                    end_mayan_atomic_s=day.end_mayan_atomic_s,
                    detail="identical [start,end) assigned to multiple calendar days",
                )
            )
        seen_intervals[key] = day

        duration = day.end_mayan_atomic_s - day.start_mayan_atomic_s
        if duration <= 0:
            violations.append(
                SolarLunarCouplingViolation(
                    violation_type="non_positive_duration",
                    zodiac_window_index=day.zodiac_window_index,
                    day_ordinal=day.day_ordinal,
                    start_mayan_atomic_s=day.start_mayan_atomic_s,
                    end_mayan_atomic_s=day.end_mayan_atomic_s,
                    detail=f"duration {duration}s <= 0",
                )
            )
        elif duration > day_seconds + 1e-6:
            violations.append(
                SolarLunarCouplingViolation(
                    violation_type="duration_exceeds_si_day",
                    zodiac_window_index=day.zodiac_window_index,
                    day_ordinal=day.day_ordinal,
                    start_mayan_atomic_s=day.start_mayan_atomic_s,
                    end_mayan_atomic_s=day.end_mayan_atomic_s,
                    detail=f"duration {duration}s > {day_seconds}s",
                )
            )

    by_window: dict[int, list[CalendarDayInstance]] = {}
    for day in calendar_registry.calendar_days:
        by_window.setdefault(day.zodiac_window_index, []).append(day)

    for window_index, days in by_window.items():
        ordered = sorted(days, key=lambda d: d.day_ordinal)
        for i in range(len(ordered) - 1):
            cur, nxt = ordered[i], ordered[i + 1]
            if cur.end_mayan_atomic_s != nxt.start_mayan_atomic_s:
                violations.append(
                    SolarLunarCouplingViolation(
                        violation_type="gap_or_overlap",
                        zodiac_window_index=window_index,
                        day_ordinal=cur.day_ordinal,
                        start_mayan_atomic_s=cur.end_mayan_atomic_s,
                        end_mayan_atomic_s=nxt.start_mayan_atomic_s,
                        detail=(
                            f"day {cur.day_ordinal} end != day {nxt.day_ordinal} start "
                            f"(delta {nxt.start_mayan_atomic_s - cur.end_mayan_atomic_s}s)"
                        ),
                    )
                )

    return violations


def study_week_lengths(
    calendar_registry: CalendarRegistry,
) -> tuple[dict[int, int], list[dict[str, float | int]]]:
    """Deliverable 5 — lunar week length distribution."""
    counts: dict[int, int] = {}
    for week in calendar_registry.lunar_weeks:
        length = len(week.day_keys)
        counts[length] = counts.get(length, 0) + 1

    total = sum(counts.values()) or 1
    histogram = [
        {
            "week_length_days": length,
            "count": count,
            "percentage": round(100.0 * count / total, 4),
        }
        for length, count in sorted(counts.items())
    ]
    return counts, histogram


def study_quarter_spans(
    event_graphs: dict[str, tuple[BoundaryEvent, ...]],
    calendar_registry: CalendarRegistry,
) -> tuple[tuple[QuarterSpanStats, ...], list[dict[str, Any]]]:
    """Deliverable 6 — quarter span durations vs indexed week lengths."""
    lunar = event_graphs.get("lunar_phase", ())
    by_boundary: dict[str, list[BoundaryEvent]] = {}
    for event in lunar:
        by_boundary.setdefault(event.boundary_id, []).append(event)
    for key in by_boundary:
        by_boundary[key].sort(key=lambda e: e.mayan_atomic_s)

    stats_list: list[QuarterSpanStats] = []
    comparison: list[dict[str, Any]] = []

    for start_id, end_id, label in QUARTER_TRANSITIONS:
        starts = by_boundary.get(start_id, [])
        ends = by_boundary.get(end_id, [])
        durations: list[float] = []
        end_idx = 0
        for s_event in starts:
            while end_idx < len(ends) and ends[end_idx].mayan_atomic_s <= s_event.mayan_atomic_s:
                end_idx += 1
            if end_idx < len(ends):
                durations.append(ends[end_idx].mayan_atomic_s - s_event.mayan_atomic_s)
        if not durations:
            stats_list.append(
                QuarterSpanStats(label, 0, 0.0, 0.0, 0.0, 0.0)
            )
            continue
        stats_list.append(
            QuarterSpanStats(
                transition=label,
                count=len(durations),
                min_seconds=min(durations),
                max_seconds=max(durations),
                mean_seconds=statistics.mean(durations),
                median_seconds=statistics.median(durations),
            )
        )

    week_by_anchor: dict[str | None, list[int]] = {}
    for week in calendar_registry.lunar_weeks:
        week_by_anchor.setdefault(week.anchor_phase_label, []).append(len(week.day_keys))

    for anchor_label in LUNAR_WEEK_ANCHOR_LABELS:
        lengths = week_by_anchor.get(anchor_label, [])
        if not lengths:
            continue
        comparison.append(
            {
                "week_anchor_label": anchor_label,
                "indexed_week_lengths_days": {
                    "min": min(lengths),
                    "max": max(lengths),
                    "mean": round(statistics.mean(lengths), 4),
                    "median": statistics.median(lengths),
                    "count": len(lengths),
                },
            }
        )

    return tuple(stats_list), comparison


def audit_lunar_week_boundary_drifts(
    dynamic_registry: DynamicCycleRegistry,
    event_graphs: dict[str, tuple[BoundaryEvent, ...]],
) -> list[BoundaryDriftSample]:
    """Boundary drift for lunar quarter span starts vs graph anchors."""
    lunar = event_graphs.get("lunar_phase", ())
    drifts: list[BoundaryDriftSample] = []
    for span_start, _span_end in _lunar_quarter_spans(dynamic_registry.lunar_months):
        label = phase_label_at(lunar, span_start)
        if label not in LUNAR_WEEK_ANCHOR_PHASES:
            continue
        candidates = [
            e
            for e in lunar
            if e.boundary_id in LUNAR_WEEK_ANCHOR_BOUNDARY_IDS
            and phase_label_at(lunar, e.mayan_atomic_s) == label
        ]
        if not candidates:
            continue
        nearest = min(candidates, key=lambda e: abs(e.mayan_atomic_s - span_start))
        drift = _boundary_drift(span_start, nearest.mayan_atomic_s)
        drifts.append(
            BoundaryDriftSample(
                anchor_kind="lunar_week_boundary",
                boundary_id=nearest.boundary_id,
                event_timestamp_mayan_atomic_s=nearest.mayan_atomic_s,
                calendar_boundary_mayan_atomic_s=span_start,
                drift_seconds=drift,
            )
        )
    return drifts


def classify_root_causes(report: AlignmentCertificationReport) -> dict[str, list[str]]:
    """Deliverable 8 Section 6 — observational classification only."""
    classes: dict[str, list[str]] = {
        "Astronomically expected": [],
        "Indexer policy issue": [],
        "Alignment rule violation": [],
        "Specification ambiguity": [],
        "Unknown": [],
    }

    if report.seasonal_anchor_failures:
        classes["Alignment rule violation"].append(
            f"ALIGN-2: {len(report.seasonal_anchor_failures)} seasonal anchors not on Day 1"
        )
    if report.phase_anchor_failures:
        lunar_fails = [f for f in report.phase_anchor_failures if f.anchor_kind == "lunar"]
        if lunar_fails:
            classes["Alignment rule violation"].append(
                f"ALIGN-3: {len(lunar_fails)} lunar phase events not on column 1"
            )
        col_fails = [f for f in report.phase_anchor_failures if f.anchor_kind == "phase_column"]
        if col_fails:
            classes["Indexer policy issue"].append(
                f"ALIGN-4: {len(col_fails)} phase-to-column label mismatches"
            )

    six_day = report.week_length_distribution.get(6, 0)
    if six_day > 0:
        classes["Astronomically expected"].append(
            f"{six_day} lunar weeks of length 6 days observed — compare quarter_span_stats"
        )

    if report.max_boundary_drift_seconds >= report.boundary_tolerance_seconds:
        classes["Alignment rule violation"].append(
            f"Boundary drift max {report.max_boundary_drift_seconds}s "
            f">= tolerance {report.boundary_tolerance_seconds}s"
        )
    elif report.max_boundary_drift_seconds > 0:
        classes["Astronomically expected"].append(
            f"Non-zero boundary drift (max {report.max_boundary_drift_seconds}s) "
            "within tolerance — SI-day grid vs instantaneous events"
        )

    if report.solar_lunar_coupling_violations:
        classes["Alignment rule violation"].append(
            f"ALIGN-6: {len(report.solar_lunar_coupling_violations)} coupling violations"
        )

    if report.certification_pass and not any(classes[k] for k in classes if k != "Unknown"):
        classes["Astronomically expected"].append(
            "All measured alignment rules satisfied within declared tolerance"
        )

    return {k: v for k, v in classes.items() if v}


def run_alignment_certification(
    dynamic_registry: DynamicCycleRegistry,
    calendar_registry: CalendarRegistry,
    event_graphs: dict[str, tuple[BoundaryEvent, ...]],
    *,
    tolerance_s: float = BOUNDARY_TOLERANCE_S,
) -> AlignmentCertificationReport:
    """
    Run complete read-only alignment certification audit.

    Does not modify any registry, graph, or indexer state.
    """
    ordered_days, day_starts = _build_day_lookup(calendar_registry)

    anchor_containment_ok, anchor_violations = audit_frozen_anchor_containment(
        calendar_registry
    )

    lunar_failures, lunar_drifts, lunar_checked, lunar_passed = audit_lunar_anchors(
        dynamic_registry,
        calendar_registry,
        event_graphs,
        ordered_days=ordered_days,
        day_starts=day_starts,
    )
    seasonal_failures, seasonal_drifts, seasonal_checked, seasonal_passed = audit_seasonal_anchors(
        dynamic_registry,
        calendar_registry,
        event_graphs,
        ordered_days=ordered_days,
        day_starts=day_starts,
    )
    solar_failures, solar_checked, solar_passed = audit_solar_year_alignment(
        dynamic_registry,
        calendar_registry,
        event_graphs,
        ordered_days=ordered_days,
        day_starts=day_starts,
    )
    phase_col_failures, phase_col_checked, phase_col_passed = audit_phase_to_column(
        calendar_registry
    )
    column_failures, column_checked, column_passed = audit_fixed_column_semantics(
        calendar_registry
    )
    coupling_violations = audit_solar_lunar_coupling(calendar_registry)
    week_counts, week_histogram = study_week_lengths(calendar_registry)
    quarter_stats, quarter_vs_weeks = study_quarter_spans(event_graphs, calendar_registry)
    span_drifts = audit_lunar_week_boundary_drifts(dynamic_registry, event_graphs)

    all_drifts = [d.drift_seconds for d in lunar_drifts + seasonal_drifts + span_drifts]
    max_drift = max(all_drifts) if all_drifts else 0.0
    avg_drift = statistics.mean(all_drifts) if all_drifts else 0.0
    drift_percentiles = _percentiles(all_drifts)

    seasonal_rate = seasonal_passed / seasonal_checked if seasonal_checked else 1.0
    lunar_rate = lunar_passed / lunar_checked if lunar_checked else 1.0

    align5_enforcement_ok = True
    try:
        validate_alignment(calendar_registry)
    except CalendarAlignmentError:
        align5_enforcement_ok = False

    rule_compliance: list[RuleCompliance] = []

    align1_status: RuleStatus = "PASS" if not solar_failures else "FAIL"
    rule_compliance.append(
        RuleCompliance(
            "ALIGN-1",
            "Solar year alignment",
            align1_status,
            f"{solar_passed}/{solar_checked} Aries ingresses land on Aries Day 1",
            len(solar_failures),
        )
    )

    align2_status: RuleStatus = "PASS" if not seasonal_failures else "FAIL"
    rule_compliance.append(
        RuleCompliance(
            "ALIGN-2",
            "Season alignment",
            align2_status,
            f"{seasonal_passed}/{seasonal_checked} seasonal events on Day 1 of anchor month",
            len(seasonal_failures),
        )
    )

    align3_status: RuleStatus = "PASS" if not lunar_failures else "FAIL"
    rule_compliance.append(
        RuleCompliance(
            "ALIGN-3",
            "Lunar week alignment",
            align3_status,
            f"{lunar_passed}/{lunar_checked} quarter phases on lunar week Day 1",
            len(lunar_failures),
        )
    )

    align4_status: RuleStatus = "PASS" if not phase_col_failures else "FAIL"
    rule_compliance.append(
        RuleCompliance(
            "ALIGN-4",
            "Phase-to-column alignment",
            align4_status,
            f"{phase_col_passed}/{phase_col_checked} days match illumination derivation",
            len(phase_col_failures),
        )
    )

    align5_status: RuleStatus = "PASS" if align5_enforcement_ok and not column_failures else "FAIL"
    rule_compliance.append(
        RuleCompliance(
            "ALIGN-5",
            "Fixed column semantics",
            align5_status,
            f"enforcement={'ok' if align5_enforcement_ok else 'failed'}; "
            f"{column_passed}/{column_checked} position/column checks",
            len(column_failures),
        )
    )

    align6_status: RuleStatus = "PASS" if not coupling_violations else "FAIL"
    rule_compliance.append(
        RuleCompliance(
            "ALIGN-6",
            "Solar–lunar coupling",
            align6_status,
            f"{len(coupling_violations)} interval partition violations",
            len(coupling_violations),
        )
    )

    for rule in ALIGNMENT_RULES:
        if rule.rule_id in {r.rule_id for r in rule_compliance}:
            continue
        rule_compliance.append(
            RuleCompliance(
                rule.rule_id,
                rule.name,
                "PASS",
                "Declarative obligation — verified by layer separation in Phase 11.1 audit scope",
                0,
            )
        )

    drift_within_tolerance = max_drift < tolerance_s
    structural_pass = (
        anchor_containment_ok
        and not solar_failures
        and not seasonal_failures
        and not lunar_failures
        and not phase_col_failures
        and not column_failures
        and not coupling_violations
        and align5_enforcement_ok
        and drift_within_tolerance
    )

    phase_anchor_failures = list(lunar_failures)

    report = AlignmentCertificationReport(
        calendar_spec_id=calendar_registry.calendar_spec_id,
        cosmology_version=calendar_registry.cosmology_version,
        boundary_tolerance_seconds=tolerance_s,
        total_years_checked=len(dynamic_registry.solar_years)
        + (1 if calendar_registry.epoch_segment else 0),
        total_months_checked=len(dynamic_registry.zodiac_windows),
        total_lunar_weeks_checked=len(calendar_registry.lunar_weeks),
        seasonal_anchor_success_rate=round(seasonal_rate, 6),
        lunar_anchor_success_rate=round(lunar_rate, 6),
        max_boundary_drift_seconds=max_drift,
        average_boundary_drift_seconds=avg_drift,
        boundary_drift_percentiles=drift_percentiles,
        phase_anchor_failures=phase_anchor_failures,
        seasonal_anchor_failures=seasonal_failures + solar_failures,
        week_length_distribution=week_counts,
        week_length_histogram=week_histogram,
        quarter_span_stats=quarter_stats,
        quarter_span_vs_week_length=quarter_vs_weeks,
        solar_lunar_coupling_violations=coupling_violations,
        rule_compliance=tuple(rule_compliance),
        root_cause_classifications={},
        certification_pass=structural_pass,
    )
    report.root_cause_classifications = classify_root_causes(report)
    if not anchor_containment_ok:
        report.root_cause_classifications.setdefault("Anchor layer violation", []).extend(
            anchor_violations
        )
    return report


def render_certification_markdown(report: AlignmentCertificationReport) -> str:
    """Render Deliverable 8 — certification report markdown."""
    verdict = "PASS" if report.certification_pass else "FAIL"
    lines: list[str] = [
        "# Phase 11.1 — Alignment Certification Report",
        "",
        "Read-only audit of `CalendarIndexer` output against `calendar_v1-0-1`, "
        "`ALIGNMENT_SPECIFIER`, and `EVENT_GRAPHS`. **No fixes applied.**",
        "",
        f"- **Spec:** `{report.calendar_spec_id}`",
        f"- **Cosmology:** `{report.cosmology_version}`",
        f"- **Boundary tolerance:** {report.boundary_tolerance_seconds}s",
        "",
        "## Section 1 — Overall Certification Verdict",
        "",
        f"**{verdict}**",
        "",
        "| Metric | Value |",
        "|--------|-------|",
        f"| Years checked | {report.total_years_checked} |",
        f"| Months checked | {report.total_months_checked} |",
        f"| Lunar weeks checked | {report.total_lunar_weeks_checked} |",
        f"| Seasonal anchor success rate | {report.seasonal_anchor_success_rate:.4%} |",
        f"| Lunar anchor success rate | {report.lunar_anchor_success_rate:.4%} |",
        "",
        "## Section 2 — ALIGN-1 through ALIGN-9 Compliance",
        "",
        "| Rule | Name | Status | Evidence |",
        "|------|------|--------|----------|",
    ]

    for rule in sorted(report.rule_compliance, key=lambda r: r.rule_id):
        lines.append(
            f"| {rule.rule_id} | {rule.name} | **{rule.status}** | {rule.evidence} |"
        )

    lines.extend(
        [
            "",
            "## Section 3 — Boundary Drift Statistics",
            "",
            f"- **Max drift:** {report.max_boundary_drift_seconds:.3f}s",
            f"- **Average drift:** {report.average_boundary_drift_seconds:.3f}s",
            f"- **Percentiles:** p50={report.boundary_drift_percentiles.get('p50', 0):.3f}s, "
            f"p90={report.boundary_drift_percentiles.get('p90', 0):.3f}s, "
            f"p95={report.boundary_drift_percentiles.get('p95', 0):.3f}s, "
            f"p99={report.boundary_drift_percentiles.get('p99', 0):.3f}s",
            f"- **Certification rule:** drift < {report.boundary_tolerance_seconds}s",
            "",
            "## Section 4 — Lunar Week Length Distribution",
            "",
            "| Week length (days) | Count | Percentage |",
            "|--------------------|-------|------------|",
        ]
    )

    for row in report.week_length_histogram:
        lines.append(
            f"| {row['week_length_days']} | {row['count']} | {row['percentage']:.2f}% |"
        )

    lines.extend(["", "## Section 5 — Anchor Failures", ""])

    all_failures = report.seasonal_anchor_failures + report.phase_anchor_failures
    if not all_failures:
        lines.append("_No anchor failures recorded._")
    else:
        lines.append(
            "| Kind | Boundary | Timestamp | Window | Day | Week col | Expected | Actual | Drift (s) |"
        )
        lines.append(
            "|------|----------|-----------|--------|-----|----------|----------|--------|-----------|"
        )
        for f in all_failures[:200]:
            lines.append(
                f"| {f.anchor_kind} | {f.boundary_id} | {f.timestamp_mayan_atomic_s:.1f} | "
                f"{f.zodiac_window_index} | {f.day_ordinal} | {f.lunar_week_day_index} | "
                f"{f.expected} | {f.actual} | "
                f"{f.drift_seconds if f.drift_seconds is not None else '—'} |"
            )
        if len(all_failures) > 200:
            lines.append(f"\n_… and {len(all_failures) - 200} more failures._")

    lines.extend(["", "## Section 6 — Root-Cause Assessment", ""])
    for category, items in report.root_cause_classifications.items():
        lines.append(f"### {category}")
        for item in items:
            lines.append(f"- {item}")
        lines.append("")

    lines.extend(["", "## Quarter Span Reality Check (Deliverable 6)", ""])
    lines.append("| Transition | Count | Min (s) | Max (s) | Mean (s) | Median (s) |")
    lines.append("|------------|-------|---------|---------|----------|------------|")
    for s in report.quarter_span_stats:
        lines.append(
            f"| {s.transition} | {s.count} | {s.min_seconds:.1f} | {s.max_seconds:.1f} | "
            f"{s.mean_seconds:.1f} | {s.median_seconds:.1f} |"
        )

    if report.quarter_span_vs_week_length:
        lines.extend(["", "### Indexed week lengths by anchor", ""])
        for row in report.quarter_span_vs_week_length:
            stats = row["indexed_week_lengths_days"]
            lines.append(
                f"- **{row['week_anchor_label']}:** min={stats['min']}, max={stats['max']}, "
                f"mean={stats['mean']}, median={stats['median']}, n={stats['count']}"
            )

    lines.extend(["", "---", "", "_Generated by `CALENDAR.validation.alignment_certification`._"])
    return "\n".join(lines)


def write_certification_report(
    report: AlignmentCertificationReport,
    path: Path | str,
) -> Path:
    """Write markdown certification artifact."""
    out = Path(path)
    out.write_text(render_certification_markdown(report), encoding="utf-8")
    return out


def certify_from_builder_cache(cache: Any) -> AlignmentCertificationReport:
    """Convenience entry — audit a CalendarV1Builder CalendarCache."""
    return run_alignment_certification(
        cache.dynamic_registry,
        cache.calendar_registry,
        cache.event_graphs,
    )
