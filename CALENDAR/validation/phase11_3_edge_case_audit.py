"""
Phase 11.3 — read-only edge-case alignment audit.

Diagnostic only: reveals where implicit structural decisions diverge from
declared anchor / containment rules. Does not modify indexer behavior.
"""

from __future__ import annotations

import json
import statistics
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Literal

from CALENDAR.indexer.calendar.anchor_containment import (
    si_interval_containing,
)
from CALENDAR.indexer.calendar.anchor_map import AnchorRecord, FrozenAnchorMap
from CALENDAR.indexer.calendar.instances import CalendarDayInstance, CalendarRegistry
from CALENDAR.indexer.calendar.lookup import calendar_days_for_window
from CALENDAR.specifier import (
    CALENDAR_DAY_SECONDS,
    SEASONAL_DAY_ONE_ANCHORS,
)
from CALENDAR.specifier.ALIGNMENT_SPECIFIER.alignment_rules import (
    LUNAR_WEEK_ANCHOR_BOUNDARY_IDS,
)
from CALENDAR.indexer.dynamic.instances import DynamicCycleRegistry
from CALENDAR.indexer.dynamic.indexer import phase_label_at
from CALENDAR.events.resolver.event_definition import BoundaryEvent
from CALENDAR.validation.alignment_certification import (
    _build_day_lookup,
    _day_containing,
    _day_year_index,
    audit_lunar_anchors,
    audit_seasonal_anchors,
)
from CALENDAR.validation.cosmological_boundaries import BOUNDARY_TOLERANCE_S

DriftClass = Literal[
    "within_si_day",
    "near_boundary",
    "boundary_crossing",
    "beyond_horizon",
]
FailureClass = Literal[
    "anchor_misplacement",
    "structural_grouping_ambiguity",
    "boundary_transition_artifact",
    "lattice_optimization_conflict",
    "horizon_truncation",
    "no_containing_day",
]
WeekFlagClass = Literal["anchor_driven", "drift_driven", "structural_artifact"]
PriorityRule = Literal[
    "anchor_placement",
    "si_day_containment",
    "drift_tolerance",
    "structural_lattice",
]


@dataclass(frozen=True)
class SiDayTruth:
    timestamp_mayan_atomic_s: float
    si_day_interval_id: int
    si_day_interval_start_mayan_atomic_s: float
    si_day_interval_end_mayan_atomic_s: float
    si_day_center_mayan_atomic_s: float
    delta_seconds_from_center: float
    drift_classification: DriftClass


@dataclass(frozen=True)
class StructuralPlacement:
    lunar_week_index: int | None
    lunar_week_day_index: int | None
    zodiac_window_index: int | None
    zodiac_sign: str | None
    month_day_ordinal: int | None
    calendar_year_index: int | None
    panel_membership: tuple[tuple[int, str], ...] = ()


@dataclass(frozen=True)
class PriorityEvaluation:
    dominant_priority_applied: PriorityRule
    priority_violated: PriorityRule | None
    violation_mode: Literal["explicit", "emergent", "none"]
    rationale: str


@dataclass(frozen=True)
class AnchorEventTrace:
    anchor_kind: str
    boundary_id: str
    phase_label: str | None
    align_rule: str
    si_truth: SiDayTruth
    frozen_anchor: dict[str, Any] | None
    structural: StructuralPlacement
    structural_at_si_start: StructuralPlacement | None
    anchor_structural_divergence: bool
    drift_seconds_to_calendar_boundary: float | None
    align_pass: bool
    failure_class: FailureClass | None
    priority: PriorityEvaluation


@dataclass(frozen=True)
class Align3FailureTrace:
    boundary_id: str
    phase_label: str | None
    timestamp_mayan_atomic_s: float
    si_truth: SiDayTruth
    expected_lunar_week_day_index: int
    actual_lunar_week_day_index: int | None
    expected_week_assignment: str
    actual_week_assignment: str
    drift_seconds: float | None
    failure_class: FailureClass
    priority: PriorityEvaluation
    structural: StructuralPlacement
    frozen_anchor_si_start: float | None
    day_at_si_start: StructuralPlacement | None


@dataclass(frozen=True)
class FlaggedLunarWeek:
    lunar_week_index: int
    week_length_days: int
    anchor_phase_label: str | None
    anchor_events_in_week: tuple[str, ...]
    gap_to_next_anchor_si_days: float | None
    classification: WeekFlagClass
    rationale: str


@dataclass(frozen=True)
class MonthBoundaryTrace:
    zodiac_window_index: int
    zodiac_sign: str
    month_length_days: int
    first_day_start_mayan_atomic_s: float
    last_day_end_mayan_atomic_s: float
    seasonal_anchor_boundary_id: str | None
    anchor_si_start: float | None
    anchor_structural_match: bool | None
    deviation_from_29_31_band: str
    boundary_note: str


@dataclass
class EdgeCaseAuditReport:
    """Complete Phase 11.3 diagnostic audit."""

    indexer_id: str
    calendar_spec_id: str
    boundary_tolerance_seconds: float
    day_seconds: float

    align2_checked: int
    align2_passed: int
    align3_checked: int
    align3_passed: int

    anchor_event_traces: tuple[AnchorEventTrace, ...]
    align3_failure_traces: tuple[Align3FailureTrace, ...]
    flagged_lunar_weeks: tuple[FlaggedLunarWeek, ...]
    month_boundary_traces: tuple[MonthBoundaryTrace, ...]

    failure_type_counts: dict[str, int] = field(default_factory=dict)
    drift_classification_counts: dict[str, int] = field(default_factory=dict)
    week_length_distribution: dict[int, int] = field(default_factory=dict)
    priority_consistency_summary: dict[str, Any] = field(default_factory=dict)
    diagnostic_summary: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return _serialize(self)


def _serialize(obj: Any) -> Any:
    if hasattr(obj, "__dataclass_fields__"):
        return {k: _serialize(v) for k, v in asdict(obj).items()}
    if isinstance(obj, tuple):
        return [_serialize(v) for v in obj]
    if isinstance(obj, dict):
        return {str(k): _serialize(v) for k, v in obj.items()}
    return obj


def _drift_class(
    timestamp: float,
    si_start: float,
    si_end: float,
    *,
    tolerance_s: float,
    has_containing_day: bool,
) -> DriftClass:
    if not has_containing_day:
        return "beyond_horizon"
    center = (si_start + si_end) * 0.5
    delta = abs(timestamp - center)
    if si_start <= timestamp < si_end:
        if delta <= tolerance_s * 0.5:
            return "within_si_day"
        return "near_boundary"
    return "boundary_crossing"


def _si_truth(timestamp: float, day_seconds: float, *, has_day: bool) -> SiDayTruth:
    interval = si_interval_containing(timestamp, day_seconds)
    center = (interval.start_mayan_atomic_s + interval.end_mayan_atomic_s) * 0.5
    delta = abs(timestamp - center)
    return SiDayTruth(
        timestamp_mayan_atomic_s=timestamp,
        si_day_interval_id=interval.interval_id,
        si_day_interval_start_mayan_atomic_s=interval.start_mayan_atomic_s,
        si_day_interval_end_mayan_atomic_s=interval.end_mayan_atomic_s,
        si_day_center_mayan_atomic_s=center,
        delta_seconds_from_center=delta,
        drift_classification=_drift_class(
            timestamp,
            interval.start_mayan_atomic_s,
            interval.end_mayan_atomic_s,
            tolerance_s=BOUNDARY_TOLERANCE_S,
            has_containing_day=has_day,
        ),
    )


def _placement_from_day(
    day: CalendarDayInstance | None,
    *,
    dynamic_registry: DynamicCycleRegistry,
    calendar_registry: CalendarRegistry,
    timestamp: float,
) -> StructuralPlacement:
    if day is None:
        return StructuralPlacement(
            lunar_week_index=None,
            lunar_week_day_index=None,
            zodiac_window_index=None,
            zodiac_sign=None,
            month_day_ordinal=None,
            calendar_year_index=_day_year_index(
                dynamic_registry, calendar_registry, timestamp
            ),
        )
    return StructuralPlacement(
        lunar_week_index=day.lunar_week_index if day.lunar_week_index >= 0 else None,
        lunar_week_day_index=day.lunar_week_day_index or None,
        zodiac_window_index=day.zodiac_window_index,
        zodiac_sign=day.zodiac_sign,
        month_day_ordinal=day.day_ordinal,
        calendar_year_index=_day_year_index(
            dynamic_registry, calendar_registry, timestamp
        ),
        panel_membership=day.panel_membership,
    )


def _frozen_record_lookup(
    frozen_map: FrozenAnchorMap | None,
    *,
    event_type: str,
    boundary_id: str,
    timestamp: float,
) -> AnchorRecord | None:
    if frozen_map is None:
        return None
    for record in frozen_map.records:
        if (
            record.event_type == event_type
            and record.boundary_id == boundary_id
            and abs(record.timestamp_mayan_atomic_s - timestamp) < 1e-6
        ):
            return record
    return None


def _evaluate_priority(
    *,
    anchor_kind: str,
    align_pass: bool,
    anchor_structural_divergence: bool,
    drift_seconds: float | None,
    failure_class: FailureClass | None,
    tolerance_s: float,
) -> PriorityEvaluation:
    if failure_class == "horizon_truncation" or failure_class == "no_containing_day":
        return PriorityEvaluation(
            dominant_priority_applied="structural_lattice",
            priority_violated="anchor_placement",
            violation_mode="emergent",
            rationale=(
                "Event graph extends beyond emitted calendar grid; structural horizon "
                "ends before anchor events — anchor truth exists but no calendar day "
                "was emitted."
            ),
        )
    if anchor_structural_divergence and not align_pass:
        return PriorityEvaluation(
            dominant_priority_applied="structural_lattice",
            priority_violated="anchor_placement",
            violation_mode="explicit",
            rationale=(
                "Frozen SI-day anchor interval exists but structural layer assigned "
                "a different week/month slot — lattice optimization overrode anchor "
                "column-1 expectation."
            ),
        )
    if drift_seconds is not None and drift_seconds >= tolerance_s:
        return PriorityEvaluation(
            dominant_priority_applied="drift_tolerance",
            priority_violated="si_day_containment",
            violation_mode="emergent",
            rationale=(
                f"Drift {drift_seconds:.1f}s exceeds tolerance {tolerance_s}s — "
                "event not on SI-day start despite containment assignment."
            ),
        )
    if not align_pass and failure_class == "lattice_optimization_conflict":
        return PriorityEvaluation(
            dominant_priority_applied="structural_lattice",
            priority_violated="anchor_placement",
            violation_mode="explicit",
            rationale="Week chunking placed anchor SI-day on non-column-1.",
        )
    if align_pass:
        return PriorityEvaluation(
            dominant_priority_applied="anchor_placement",
            priority_violated=None,
            violation_mode="none",
            rationale="Anchor placement and structural assignment agree.",
        )
    return PriorityEvaluation(
        dominant_priority_applied="structural_lattice",
        priority_violated="anchor_placement",
        violation_mode="emergent",
        rationale="Structural grouping did not preserve column-1 anchor semantics.",
    )


def _classify_lunar_failure(
    *,
    day: CalendarDayInstance | None,
    day_at_si: CalendarDayInstance | None,
    frozen_record: AnchorRecord | None,
    drift_seconds: float | None,
) -> FailureClass:
    if day is None:
        return "horizon_truncation" if frozen_record else "no_containing_day"
    if day_at_si is not None and day_at_si.lunar_week_day_index != 1:
        if day_at_si.start_mayan_atomic_s != day.start_mayan_atomic_s:
            return "structural_grouping_ambiguity"
        return "lattice_optimization_conflict"
    if drift_seconds is not None and drift_seconds >= BOUNDARY_TOLERANCE_S:
        return "boundary_transition_artifact"
    if frozen_record and day.lunar_week_day_index != 1:
        return "lattice_optimization_conflict"
    return "structural_grouping_ambiguity"


def _classify_week(
    week_length: int,
    anchor_label: str | None,
    anchor_events: tuple[str, ...],
) -> tuple[WeekFlagClass, str]:
    if week_length == 7:
        return "anchor_driven", "Nominal 7-day week — no flag."
    if week_length == 8:
        if anchor_label:
            return (
                "anchor_driven",
                "8-day week at quarter anchor — structural max-column preference.",
            )
        return "structural_artifact", "8-day week without explicit quarter anchor label."
    if week_length == 6:
        if anchor_events:
            return (
                "drift_driven",
                "6-day week compresses span between anchors — likely lattice balancing.",
            )
        return "structural_artifact", "6-day week with no in-week anchor events."
    if week_length == 1:
        return "structural_artifact", "Single-day week — horizon or gap filler."
    return "structural_artifact", f"Irregular week length {week_length}."


def _load_frozen_map(calendar_registry: CalendarRegistry) -> FrozenAnchorMap | None:
    raw = calendar_registry.metadata.get("anchor_map")
    if not raw or not isinstance(raw, dict):
        return None
    records = tuple(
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
        for entry in raw.get("records", ())
        if isinstance(entry, dict)
    )
    return FrozenAnchorMap(records=records, metadata=raw.get("metadata", {}))


def run_phase11_3_edge_case_audit(
    dynamic_registry: DynamicCycleRegistry,
    calendar_registry: CalendarRegistry,
    event_graphs: dict[str, tuple[BoundaryEvent, ...]],
    *,
    tolerance_s: float = BOUNDARY_TOLERANCE_S,
    day_seconds: float = CALENDAR_DAY_SECONDS,
) -> EdgeCaseAuditReport:
    """Run complete read-only Phase 11.3 edge-case audit."""
    ordered_days, day_starts = _build_day_lookup(calendar_registry)
    day_by_start = {d.start_mayan_atomic_s: d for d in ordered_days}
    frozen_map = _load_frozen_map(calendar_registry)

    lunar_failures, _, lunar_checked, lunar_passed = audit_lunar_anchors(
        dynamic_registry,
        calendar_registry,
        event_graphs,
        ordered_days=ordered_days,
        day_starts=day_starts,
    )
    seasonal_failures, _, seasonal_checked, seasonal_passed = audit_seasonal_anchors(
        dynamic_registry,
        calendar_registry,
        event_graphs,
        ordered_days=ordered_days,
        day_starts=day_starts,
    )
    failure_by_ts = {
        (f.boundary_id, f.timestamp_mayan_atomic_s): f for f in lunar_failures
    }

    anchor_traces: list[AnchorEventTrace] = []
    drift_counts: dict[str, int] = {}

    def process_event(
        event: BoundaryEvent,
        *,
        anchor_kind: str,
        align_rule: str,
        align_pass: bool,
        expected_lunar_col: int | None = None,
    ) -> None:
        day = _day_containing(ordered_days, day_starts, event.mayan_atomic_s)
        si = _si_truth(
            event.mayan_atomic_s,
            day_seconds,
            has_day=day is not None,
        )
        drift_counts[si.drift_classification] = (
            drift_counts.get(si.drift_classification, 0) + 1
        )
        frozen = _frozen_record_lookup(
            frozen_map,
            event_type=anchor_kind if anchor_kind != "seasonal" else "seasonal",
            boundary_id=event.boundary_id,
            timestamp=event.mayan_atomic_s,
        )
        if frozen is None and anchor_kind == "lunar":
            frozen = _frozen_record_lookup(
                frozen_map,
                event_type="lunar",
                boundary_id=event.boundary_id,
                timestamp=event.mayan_atomic_s,
            )

        day_at_si = day_by_start.get(si.si_day_interval_start_mayan_atomic_s)
        structural = _placement_from_day(
            day,
            dynamic_registry=dynamic_registry,
            calendar_registry=calendar_registry,
            timestamp=event.mayan_atomic_s,
        )
        structural_si = _placement_from_day(
            day_at_si,
            dynamic_registry=dynamic_registry,
            calendar_registry=calendar_registry,
            timestamp=si.si_day_interval_start_mayan_atomic_s,
        )
        drift_to_boundary = (
            abs(event.mayan_atomic_s - day.start_mayan_atomic_s) if day else None
        )
        divergence = False
        if anchor_kind == "lunar" and frozen is not None:
            if day_at_si is None or day_at_si.lunar_week_day_index != 1:
                divergence = True
        if anchor_kind == "seasonal" and frozen is not None:
            sign = {v: k for k, v in SEASONAL_DAY_ONE_ANCHORS.items()}.get(
                event.boundary_id
            )
            if (
                day_at_si is None
                or day_at_si.day_ordinal != 1
                or (sign and day_at_si.zodiac_sign.lower() != sign)
            ):
                divergence = True

        failure_class: FailureClass | None = None
        if not align_pass:
            if anchor_kind == "lunar":
                failure_class = _classify_lunar_failure(
                    day=day,
                    day_at_si=day_at_si,
                    frozen_record=frozen,
                    drift_seconds=drift_to_boundary,
                )
            else:
                failure_class = (
                    "horizon_truncation"
                    if day is None
                    else "boundary_transition_artifact"
                )

        priority = _evaluate_priority(
            anchor_kind=anchor_kind,
            align_pass=align_pass,
            anchor_structural_divergence=divergence,
            drift_seconds=drift_to_boundary,
            failure_class=failure_class,
            tolerance_s=tolerance_s,
        )

        phase = None
        if anchor_kind == "lunar":
            phase = phase_label_at(event_graphs.get("lunar_phase", ()), event.mayan_atomic_s)

        anchor_traces.append(
            AnchorEventTrace(
                anchor_kind=anchor_kind,
                boundary_id=event.boundary_id,
                phase_label=phase,
                align_rule=align_rule,
                si_truth=si,
                frozen_anchor=frozen.__dict__ if frozen else None,
                structural=structural,
                structural_at_si_start=structural_si,
                anchor_structural_divergence=divergence,
                drift_seconds_to_calendar_boundary=drift_to_boundary,
                align_pass=align_pass,
                failure_class=failure_class,
                priority=priority,
            )
        )

    lunar = event_graphs.get("lunar_phase", ())
    for event in lunar:
        if event.boundary_id not in LUNAR_WEEK_ANCHOR_BOUNDARY_IDS:
            continue
        key = (event.boundary_id, event.mayan_atomic_s)
        process_event(
            event,
            anchor_kind="lunar",
            align_rule="ALIGN-3",
            align_pass=key not in failure_by_ts,
        )

    seasonal = event_graphs.get("seasonal", ())
    seasonal_fail_set = {
        (f.boundary_id, f.timestamp_mayan_atomic_s) for f in seasonal_failures
    }
    sign_boundaries = set(SEASONAL_DAY_ONE_ANCHORS.values())
    for event in seasonal:
        if event.boundary_id not in sign_boundaries:
            continue
        key = (event.boundary_id, event.mayan_atomic_s)
        process_event(
            event,
            anchor_kind="seasonal",
            align_rule="ALIGN-2",
            align_pass=key not in seasonal_fail_set,
        )

    align3_traces: list[Align3FailureTrace] = []
    for failure in lunar_failures:
        si = _si_truth(
            failure.timestamp_mayan_atomic_s,
            day_seconds,
            has_day=failure.zodiac_sign is not None,
        )
        frozen = _frozen_record_lookup(
            frozen_map,
            event_type="lunar",
            boundary_id=failure.boundary_id,
            timestamp=failure.timestamp_mayan_atomic_s,
        )
        day_at_si = (
            day_by_start.get(frozen.si_day_interval_start_mayan_atomic_s)
            if frozen
            else None
        )
        fc = _classify_lunar_failure(
            day=_day_containing(ordered_days, day_starts, failure.timestamp_mayan_atomic_s),
            day_at_si=day_at_si,
            frozen_record=frozen,
            drift_seconds=failure.drift_seconds,
        )
        priority = _evaluate_priority(
            anchor_kind="lunar",
            align_pass=False,
            anchor_structural_divergence=day_at_si is not None
            and day_at_si.lunar_week_day_index != 1,
            drift_seconds=failure.drift_seconds,
            failure_class=fc,
            tolerance_s=tolerance_s,
        )
        phase = phase_label_at(lunar, failure.timestamp_mayan_atomic_s)
        actual_week = (
            f"week={failure.lunar_week_day_index}"
            if failure.lunar_week_day_index is not None
            else "no week"
        )
        align3_traces.append(
            Align3FailureTrace(
                boundary_id=failure.boundary_id,
                phase_label=phase,
                timestamp_mayan_atomic_s=failure.timestamp_mayan_atomic_s,
                si_truth=si,
                expected_lunar_week_day_index=1,
                actual_lunar_week_day_index=failure.lunar_week_day_index,
                expected_week_assignment="column 1 at SI-day anchor",
                actual_week_assignment=actual_week,
                drift_seconds=failure.drift_seconds,
                failure_class=fc,
                priority=priority,
                structural=_placement_from_day(
                    _day_containing(
                        ordered_days, day_starts, failure.timestamp_mayan_atomic_s
                    ),
                    dynamic_registry=dynamic_registry,
                    calendar_registry=calendar_registry,
                    timestamp=failure.timestamp_mayan_atomic_s,
                ),
                frozen_anchor_si_start=(
                    frozen.si_day_interval_start_mayan_atomic_s if frozen else None
                ),
                day_at_si_start=_placement_from_day(
                    day_at_si,
                    dynamic_registry=dynamic_registry,
                    calendar_registry=calendar_registry,
                    timestamp=failure.timestamp_mayan_atomic_s,
                ),
            )
        )

    week_by_index: dict[int, list[CalendarDayInstance]] = {}
    for day in calendar_registry.calendar_days:
        if day.lunar_week_index >= 0:
            week_by_index.setdefault(day.lunar_week_index, []).append(day)

    anchor_si_by_week: dict[int, list[str]] = {}
    if frozen_map:
        for record in frozen_map.lunar_records:
            day = day_by_start.get(record.si_day_interval_start_mayan_atomic_s)
            if day and day.lunar_week_index >= 0:
                anchor_si_by_week.setdefault(day.lunar_week_index, []).append(
                    record.boundary_id
                )

    lunar_anchors_sorted = sorted(
        frozen_map.lunar_records if frozen_map else (),
        key=lambda r: r.si_day_interval_start_mayan_atomic_s,
    )
    si_gap: dict[int, float | None] = {}
    for i, week in enumerate(calendar_registry.lunar_weeks):
        next_si: float | None = None
        week_start = week.segment_start_mayan_atomic_s
        for j, record in enumerate(lunar_anchors_sorted):
            if record.si_day_interval_start_mayan_atomic_s > week_start:
                next_si = record.si_day_interval_start_mayan_atomic_s
                break
        if next_si is not None:
            si_gap[week.lunar_week_index] = (next_si - week_start) / day_seconds

    flagged_weeks: list[FlaggedLunarWeek] = []
    week_length_dist: dict[int, int] = {}
    for week in calendar_registry.lunar_weeks:
        days = week_by_index.get(week.lunar_week_index, [])
        length = len(days)
        week_length_dist[length] = week_length_dist.get(length, 0) + 1
        if length not in (6, 8):
            continue
        anchors_in_week = tuple(anchor_si_by_week.get(week.lunar_week_index, ()))
        cls, rationale = _classify_week(
            length, week.anchor_phase_label, anchors_in_week
        )
        flagged_weeks.append(
            FlaggedLunarWeek(
                lunar_week_index=week.lunar_week_index,
                week_length_days=length,
                anchor_phase_label=week.anchor_phase_label,
                anchor_events_in_week=anchors_in_week,
                gap_to_next_anchor_si_days=si_gap.get(week.lunar_week_index),
                classification=cls,
                rationale=rationale,
            )
        )

    month_traces: list[MonthBoundaryTrace] = []
    sign_by_boundary = {v: k for k, v in SEASONAL_DAY_ONE_ANCHORS.items()}
    for window in dynamic_registry.zodiac_windows:
        days = calendar_days_for_window(calendar_registry, window.cycle_index)
        if not days:
            continue
        first, last = days[0], days[-1]
        boundary_id = SEASONAL_DAY_ONE_ANCHORS.get(window.sign.lower())
        anchor_si: float | None = None
        anchor_match: bool | None = None
        if frozen_map and boundary_id:
            for record in frozen_map.seasonal_records:
                if record.boundary_id != boundary_id:
                    continue
                if (
                    window.start.mayan_atomic_s
                    <= record.timestamp_mayan_atomic_s
                    < window.end.mayan_atomic_s
                ):
                    anchor_si = record.si_day_interval_start_mayan_atomic_s
                    anchor_day = day_by_start.get(anchor_si)
                    anchor_match = (
                        anchor_day is not None
                        and anchor_day.zodiac_sign.lower() == window.sign.lower()
                        and anchor_day.day_ordinal == 1
                    )
                    break
        length = len(days)
        if 29 <= length <= 31:
            band = "within_29_31"
        elif length < 29:
            band = f"below_29 ({length})"
        else:
            band = f"above_31 ({length})"
        note = "nominal"
        if anchor_si is not None and first.start_mayan_atomic_s != anchor_si:
            note = "anchor-correct SI start differs from emitted month first day"
        month_traces.append(
            MonthBoundaryTrace(
                zodiac_window_index=window.cycle_index,
                zodiac_sign=window.sign,
                month_length_days=length,
                first_day_start_mayan_atomic_s=first.start_mayan_atomic_s,
                last_day_end_mayan_atomic_s=last.end_mayan_atomic_s,
                seasonal_anchor_boundary_id=boundary_id,
                anchor_si_start=anchor_si,
                anchor_structural_match=anchor_match,
                deviation_from_29_31_band=band,
                boundary_note=note,
            )
        )

    failure_type_counts: dict[str, int] = {}
    for trace in anchor_traces:
        if trace.failure_class:
            failure_type_counts[trace.failure_class] = (
                failure_type_counts.get(trace.failure_class, 0) + 1
            )

    priority_violations = [
        t.priority for t in anchor_traces if t.priority.priority_violated is not None
    ]
    explicit = sum(1 for p in priority_violations if p.violation_mode == "explicit")
    emergent = sum(1 for p in priority_violations if p.violation_mode == "emergent")

    diagnostic_summary = {
        "total_anchor_events_audited": len(anchor_traces),
        "align3_failure_count": len(align3_traces),
        "align2_failure_count": len(seasonal_failures),
        "failure_nature": _infer_failure_nature(failure_type_counts, align3_traces),
        "priority_system_assessment": (
            "consistently_applied"
            if emergent == 0 and explicit == 0
            else (
                "locally_overridden"
                if explicit > 0
                else "inconsistently_interpreted"
            )
        ),
        "implicit_decision_hotspots": _hotspots(
            align3_traces, flagged_weeks, month_traces
        ),
    }

    return EdgeCaseAuditReport(
        indexer_id=str(calendar_registry.metadata.get("indexer", "unknown")),
        calendar_spec_id=calendar_registry.calendar_spec_id,
        boundary_tolerance_seconds=tolerance_s,
        day_seconds=day_seconds,
        align2_checked=seasonal_checked,
        align2_passed=seasonal_passed,
        align3_checked=lunar_checked,
        align3_passed=lunar_passed,
        anchor_event_traces=tuple(anchor_traces),
        align3_failure_traces=tuple(align3_traces),
        flagged_lunar_weeks=tuple(flagged_weeks),
        month_boundary_traces=tuple(month_traces),
        failure_type_counts=failure_type_counts,
        drift_classification_counts=drift_counts,
        week_length_distribution=week_length_dist,
        priority_consistency_summary={
            "explicit_violations": explicit,
            "emergent_violations": emergent,
            "total_violations": len(priority_violations),
        },
        diagnostic_summary=diagnostic_summary,
    )


def _infer_failure_nature(
    failure_counts: dict[str, int],
    align3: tuple[Align3FailureTrace, ...],
) -> dict[str, Any]:
    horizon = failure_counts.get("horizon_truncation", 0) + failure_counts.get(
        "no_containing_day", 0
    )
    lattice = failure_counts.get("lattice_optimization_conflict", 0)
    return {
        "deterministic_rule_gaps": lattice,
        "boundary_horizon_effects": horizon,
        "probabilistic_clustering_artifacts": failure_counts.get(
            "structural_grouping_ambiguity", 0
        ),
        "all_align3_horizon_truncation": all(
            t.failure_class == "horizon_truncation" for t in align3
        )
        if align3
        else True,
    }


def _hotspots(
    align3: tuple[Align3FailureTrace, ...],
    weeks: tuple[FlaggedLunarWeek, ...],
    months: tuple[MonthBoundaryTrace, ...],
) -> list[str]:
    spots: list[str] = []
    if align3:
        spots.append(
            f"ALIGN-3: {len(align3)} failure(s) — "
            + ", ".join({t.failure_class for t in align3})
        )
    artifact_weeks = [w for w in weeks if w.classification == "structural_artifact"]
    if artifact_weeks:
        spots.append(
            f"{len(artifact_weeks)} flagged 6/8-day weeks classified as structural artifacts"
        )
    skewed = [m for m in months if m.deviation_from_29_31_band != "within_29_31"]
    if skewed:
        spots.append(
            f"{len(skewed)} zodiac months outside 29–31 day band (horizon/partial months)"
        )
    trailing = [m for m in months if m.boundary_note != "nominal"]
    if trailing:
        spots.append(f"{len(trailing)} months with anchor/structure first-day skew")
    return spots


def render_edge_case_audit_markdown(report: EdgeCaseAuditReport) -> str:
    """Render Phase 11.3 diagnostic report as markdown."""
    lines: list[str] = [
        "# Phase 11.3 — Edge Case Alignment Audit",
        "",
        "Read-only diagnostic. **No indexer modifications.**",
        "",
        "## Executive Summary",
        "",
        f"- **Indexer:** `{report.indexer_id}`",
        f"- **Spec:** `{report.calendar_spec_id}`",
        f"- **ALIGN-2:** {report.align2_passed}/{report.align2_checked} "
        f"({report.align2_passed / report.align2_checked:.4%})"
        if report.align2_checked
        else "- **ALIGN-2:** n/a",
        f"- **ALIGN-3:** {report.align3_passed}/{report.align3_checked} "
        f"({report.align3_passed / report.align3_checked:.4%})"
        if report.align3_checked
        else "- **ALIGN-3:** n/a",
        f"- **Drift tolerance:** {report.boundary_tolerance_seconds}s (measurement only)",
        "",
        "### Diagnostic Verdict",
        "",
    ]
    for key, val in report.diagnostic_summary.items():
        lines.append(f"- **{key.replace('_', ' ').title()}:** {val}")
    lines.extend(["", "## Failure Type Counts", ""])
    if report.failure_type_counts:
        for k, v in sorted(report.failure_type_counts.items()):
            lines.append(f"- `{k}`: {v}")
    else:
        lines.append("- No anchor failures detected.")
    lines.extend(["", "## Drift Classification (all anchor events)", ""])
    for k, v in sorted(report.drift_classification_counts.items()):
        lines.append(f"- `{k}`: {v}")
    lines.extend(["", "## Priority System", ""])
    for k, v in report.priority_consistency_summary.items():
        lines.append(f"- {k}: {v}")
    lines.extend(
        [
            "",
            "## Lunar Week Length Distribution",
            "",
            "| Days | Count |",
            "|------|-------|",
        ]
    )
    for length in sorted(report.week_length_distribution):
        lines.append(f"| {length} | {report.week_length_distribution[length]} |")
    lines.extend(["", "## Flagged 6/8-Day Weeks (sample)", ""])
    for week in report.flagged_lunar_weeks[:20]:
        lines.append(
            f"- Week {week.lunar_week_index}: {week.week_length_days}d, "
            f"class=`{week.classification}`, anchors={week.anchor_events_in_week}"
        )
    if len(report.flagged_lunar_weeks) > 20:
        lines.append(f"- … and {len(report.flagged_lunar_weeks) - 20} more")
    lines.extend(["", "## ALIGN-3 Failure Deep Dive (ALL)", ""])
    if not report.align3_failure_traces:
        lines.append("No ALIGN-3 failures.")
    for i, trace in enumerate(report.align3_failure_traces, 1):
        lines.extend(
            [
                f"### Failure {i}: `{trace.boundary_id}` ({trace.phase_label})",
                "",
                f"- **Timestamp:** {trace.timestamp_mayan_atomic_s}",
                f"- **SI interval:** [{trace.si_truth.si_day_interval_start_mayan_atomic_s}, "
                f"{trace.si_truth.si_day_interval_end_mayan_atomic_s}) "
                f"(id={trace.si_truth.si_day_interval_id})",
                f"- **Drift class:** `{trace.si_truth.drift_classification}`",
                f"- **Expected column:** {trace.expected_lunar_week_day_index}",
                f"- **Actual column:** {trace.actual_lunar_week_day_index}",
                f"- **Drift to boundary:** {trace.drift_seconds}",
                f"- **Failure class:** `{trace.failure_class}`",
                f"- **Priority applied:** `{trace.priority.dominant_priority_applied}`",
                f"- **Priority violated:** `{trace.priority.priority_violated}` "
                f"({trace.priority.violation_mode})",
                f"- **Rationale:** {trace.priority.rationale}",
                f"- **Frozen anchor SI start:** {trace.frozen_anchor_si_start}",
                "",
            ]
        )
    lines.extend(["", "## Month Boundary Skew (non-nominal)", ""])
    skewed = [m for m in report.month_boundary_traces if m.boundary_note != "nominal"]
    if not skewed:
        lines.append("All seasonal months have nominal first-day alignment.")
    for m in skewed[:15]:
        lines.append(
            f"- Window {m.zodiac_window_index} ({m.zodiac_sign}): "
            f"{m.month_length_days}d, note={m.boundary_note}"
        )
    lines.extend(["", "---", "", "*Generated by `phase11_3_edge_case_audit.py` — diagnostic only.*"])
    return "\n".join(lines)


def write_edge_case_audit_report(
    report: EdgeCaseAuditReport,
    path: Path,
    *,
    json_path: Path | None = None,
) -> Path:
    """Write markdown report; optionally write JSON trace bundle."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_edge_case_audit_markdown(report), encoding="utf-8")
    if json_path is not None:
        json_path.parent.mkdir(parents=True, exist_ok=True)
        json_path.write_text(
            json.dumps(report.to_dict(), indent=2, sort_keys=True),
            encoding="utf-8",
        )
    return path
