"""
Phase 11.4 — read-only lunar week & zodiac month distribution audit.

Diagnostic only: histograms, degenerate-week tracing, UI vs indexer cross-check.
No structural or behavioral changes.
"""

from __future__ import annotations

import json
import statistics
from collections import defaultdict
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Literal

from CALENDAR.panel_renderer.renderer import render_month_panel
from CALENDAR.indexer.calendar.anchor_map import AnchorRecord, FrozenAnchorMap
from CALENDAR.indexer.calendar.instances import CalendarDayInstance, CalendarRegistry
from CALENDAR.indexer.calendar.lookup import calendar_days_for_window
from CALENDAR.projection.panel_lookup import calendar_days_for_panel
from CALENDAR.specifier import CALENDAR_DAY_SECONDS
from CALENDAR.specifier.ALIGNMENT_SPECIFIER.alignment_rules import (
    LUNAR_WEEK_ANCHOR_BOUNDARY_IDS,
)
from CALENDAR.indexer.dynamic.instances import DynamicCycleRegistry
from CALENDAR.events.resolver.event_definition import BoundaryEvent

WeekSegmentClass = Literal[
    "anchor_driven",
    "structurally_complete",
    "degenerate",
    "single_anchor_collapse",
]
MonthBandClass = Literal["full", "compressed", "extended", "boundary_truncated"]
AnomalyClass = Literal[
    "INDEXER_BUG",
    "UI_SPLIT_BUG",
    "HORIZON_EFFECT",
    "ANCHOR_OVER_SEGMENTATION",
    "MISSING_FORWARD_FILL",
    "NONE",
]
DegenerateRootCause = Literal[
    "anchor_first_segmentation",
    "horizon_truncation",
    "missing_forward_fill",
    "ui_slicing_error",
    "month_boundary_tail",
    "unknown",
]

LUNAR_WEEK_BUCKETS: tuple[tuple[str, int, int | None], ...] = (
    ("1_day", 1, 1),
    ("2_day", 2, 2),
    ("3_day", 3, 3),
    ("4_5_day", 4, 5),
    ("6_day", 6, 6),
    ("7_day", 7, 7),
    ("8_day", 8, 8),
)

MONTH_BUCKETS: tuple[tuple[str, int, int | None], ...] = (
    ("1_10", 1, 10),
    ("11_20", 11, 20),
    ("21_25", 21, 25),
    ("26_28", 26, 28),
    ("29_31", 29, 31),
    ("32_35", 32, 35),
    ("36_plus", 36, None),
)


@dataclass(frozen=True)
class LunarWeekRecord:
    lunar_week_index: int
    week_length_days: int
    anchor_count_in_week: int
    anchor_boundary_ids: tuple[str, ...]
    si_span_start_mayan_atomic_s: float
    si_span_end_mayan_atomic_s: float
    segment_class: WeekSegmentClass
    zodiac_signs_present: tuple[str, ...]
    zodiac_window_indices: tuple[int, ...]


@dataclass(frozen=True)
class HistogramBucket:
    bucket_id: str
    count: int
    percentage: float


@dataclass(frozen=True)
class DistributionStats:
    histogram: tuple[HistogramBucket, ...]
    total: int
    mean: float
    median: float
    stdev: float
    min_value: int
    max_value: int


@dataclass(frozen=True)
class ZodiacMonthRecord:
    zodiac_window_index: int
    zodiac_sign: str
    month_length_days: int
    lunar_week_count: int
    anchor_events_in_month: int
    month_band: MonthBandClass
    first_day_start_mayan_atomic_s: float
    last_day_end_mayan_atomic_s: float
    is_contiguous: bool
    orphan_day_count: int
    duplicate_assignment_count: int


@dataclass(frozen=True)
class DegenerateWeekTrace:
    lunar_week_index: int
    week_length_days: int
    first_timestamp_mayan_atomic_s: float
    last_timestamp_mayan_atomic_s: float
    si_day_intervals: tuple[dict[str, float | int], ...]
    anchor_events: tuple[dict[str, Any], ...]
    root_cause: DegenerateRootCause
    anomaly_class: AnomalyClass
    rationale: str
    day_details: tuple[dict[str, Any], ...]


@dataclass(frozen=True)
class UiIndexerMismatch:
    zodiac_window_index: int
    lunar_week_index: int
    indexer_day_count: int
    ui_non_padding_cell_count: int
    mismatch_type: str
    anomaly_class: AnomalyClass


@dataclass
class DistributionAuditReport:
    indexer_id: str
    calendar_spec_id: str
    total_lunar_weeks: int
    total_zodiac_months: int

    lunar_week_stats: DistributionStats
    zodiac_month_stats: DistributionStats
    lunar_week_records: tuple[LunarWeekRecord, ...]
    zodiac_month_records: tuple[ZodiacMonthRecord, ...]

    degenerate_week_traces: tuple[DegenerateWeekTrace, ...]
    top_degenerate_weeks: tuple[DegenerateWeekTrace, ...]
    example_traces: tuple[DegenerateWeekTrace, ...]

    ui_indexer_mismatches: tuple[UiIndexerMismatch, ...]
    anomaly_classification_counts: dict[str, int] = field(default_factory=dict)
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


def _bucket_value(length: int, buckets: tuple[tuple[str, int, int | None], ...]) -> str | None:
    for bucket_id, lo, hi in buckets:
        if hi is None and length >= lo:
            return bucket_id
        if hi is not None and lo <= length <= hi:
            return bucket_id
    return None


def _build_histogram(
    values: list[int],
    buckets: tuple[tuple[str, int, int | None], ...],
) -> DistributionStats:
    total = len(values)
    counts: dict[str, int] = {b[0]: 0 for b in buckets}
    for val in values:
        bid = _bucket_value(val, buckets)
        if bid:
            counts[bid] = counts.get(bid, 0) + 1

    histogram = tuple(
        HistogramBucket(
            bucket_id=bid,
            count=counts.get(bid, 0),
            percentage=(counts.get(bid, 0) / total * 100.0) if total else 0.0,
        )
        for bid, _, _ in buckets
    )
    if not values:
        return DistributionStats(
            histogram=histogram,
            total=0,
            mean=0.0,
            median=0.0,
            stdev=0.0,
            min_value=0,
            max_value=0,
        )
    return DistributionStats(
        histogram=histogram,
        total=total,
        mean=statistics.mean(values),
        median=statistics.median(values),
        stdev=statistics.pstdev(values) if len(values) > 1 else 0.0,
        min_value=min(values),
        max_value=max(values),
    )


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


def _week_segment_class(length: int, anchor_count: int) -> WeekSegmentClass:
    if length <= 1 and anchor_count >= 1:
        return "single_anchor_collapse"
    if length <= 3:
        return "degenerate"
    if 7 <= length <= 8:
        return "structurally_complete"
    if anchor_count >= 1:
        return "anchor_driven"
    return "anchor_driven"


def _month_band(length: int) -> MonthBandClass:
    if 29 <= length <= 31:
        return "full"
    if length < 29:
        return "compressed" if length >= 10 else "boundary_truncated"
    return "extended"


def _anchors_in_span(
    lunar_events: tuple[BoundaryEvent, ...],
    start: float,
    end: float,
) -> tuple[BoundaryEvent, ...]:
    hits: list[BoundaryEvent] = []
    for event in lunar_events:
        if event.boundary_id not in LUNAR_WEEK_ANCHOR_BOUNDARY_IDS:
            continue
        if start <= event.mayan_atomic_s < end:
            hits.append(event)
    return tuple(hits)


def _day_dict(day: CalendarDayInstance) -> dict[str, Any]:
    return {
        "zodiac_window_index": day.zodiac_window_index,
        "day_ordinal": day.day_ordinal,
        "zodiac_sign": day.zodiac_sign,
        "start_mayan_atomic_s": day.start_mayan_atomic_s,
        "end_mayan_atomic_s": day.end_mayan_atomic_s,
        "lunar_week_day_index": day.lunar_week_day_index,
        "lunar_phase_label": day.lunar_phase_label,
        "panel_membership": list(day.panel_membership),
    }


def _classify_degenerate_week(
    week_index: int,
    days: tuple[CalendarDayInstance, ...],
    *,
    calendar_registry: CalendarRegistry,
    lunar_events: tuple[BoundaryEvent, ...],
    horizon_end: float,
    ui_mismatch: bool,
) -> tuple[DegenerateRootCause, AnomalyClass, str]:
    if ui_mismatch:
        return (
            "ui_slicing_error",
            "UI_SPLIT_BUG",
            "UI non-padding cell count differs from indexer day count for this week.",
        )
    if not days:
        return ("unknown", "INDEXER_BUG", "Empty week index with no days.")

    start = days[0].start_mayan_atomic_s
    end = days[-1].end_mayan_atomic_s
    if start >= horizon_end - CALENDAR_DAY_SECONDS:
        return (
            "horizon_truncation",
            "HORIZON_EFFECT",
            "Week lies at event-graph horizon; partial tail week expected.",
        )

    anchors = _anchors_in_span(lunar_events, start, end)
    col1 = days[0].lunar_week_day_index == 1

    if len(days) == 1 and col1 and anchors:
        window_idx = days[0].zodiac_window_index
        window_days = calendar_days_for_window(calendar_registry, window_idx)
        if window_days and window_days[-1].start_mayan_atomic_s == start:
            return (
                "month_boundary_tail",
                "ANCHOR_OVER_SEGMENTATION",
                "Single-day tail week at zodiac month end — anchor starts week but "
                "no forward fill into next month panel.",
            )
        return (
            "anchor_first_segmentation",
            "ANCHOR_OVER_SEGMENTATION",
            "Anchor column-1 week with only one SI-day before next anchor boundary.",
        )

    if len(days) <= 3 and not col1:
        return (
            "missing_forward_fill",
            "MISSING_FORWARD_FILL",
            "Short week not starting at column 1 — possible incomplete accumulation.",
        )

    return (
        "anchor_first_segmentation",
        "ANCHOR_OVER_SEGMENTATION",
        "Short week produced by anchor-first chunking between quarter boundaries.",
    )


def _check_month_contiguity(
    days: tuple[CalendarDayInstance, ...],
    day_seconds: float,
) -> tuple[bool, int, int]:
    if not days:
        return True, 0, 0
    sorted_days = sorted(days, key=lambda d: d.start_mayan_atomic_s)
    orphan = 0
    for i in range(1, len(sorted_days)):
        prev_end = sorted_days[i - 1].end_mayan_atomic_s
        cur_start = sorted_days[i].start_mayan_atomic_s
        if abs(cur_start - prev_end) > 1e-3 and cur_start > prev_end:
            orphan += 1
    contiguous = orphan == 0
    return contiguous, orphan, 0


def _global_day_assignments(
    calendar_registry: CalendarRegistry,
) -> tuple[int, int]:
    """Returns (duplicate_count, orphan_count) across all months."""
    seen: dict[tuple[int, int], int] = defaultdict(int)
    duplicates = 0
    for day in calendar_registry.calendar_days:
        key = (day.zodiac_window_index, day.day_ordinal)
        seen[key] += 1
        if seen[key] == 2:
            duplicates += 1
    return duplicates, 0


def _analyze_ui_vs_indexer(
    calendar_registry: CalendarRegistry,
    dynamic_registry: DynamicCycleRegistry,
    weeks_by_index: dict[int, list[CalendarDayInstance]],
    event_graphs: dict[str, tuple[BoundaryEvent, ...]],
) -> tuple[list[UiIndexerMismatch], set[int]]:
    from CALENDAR.swas_reconciler.week_builder import build_swas_week_model

    mismatches: list[UiIndexerMismatch] = []
    ui_mismatch_weeks: set[int] = set()
    swas_model = build_swas_week_model(calendar_registry.calendar_days, event_graphs)

    for window in dynamic_registry.zodiac_windows:
        panel_index = window.cycle_index
        panel = render_month_panel(calendar_registry, panel_index, event_graphs)
        panel_days = calendar_days_for_panel(
            calendar_registry, panel_index, event_graphs
        )
        panel_weeks: dict[int, list[CalendarDayInstance]] = defaultdict(list)
        for day in panel_days:
            week_id = swas_model.day_to_week_id.get(
                (day.zodiac_window_index, day.day_ordinal)
            )
            if week_id is not None:
                panel_weeks[week_id].append(day)

        for week_row in panel.get("lunar_weeks", ()):
            lunar_idx = week_row.get("lunar_week_index")
            if lunar_idx is None or lunar_idx < 0:
                continue
            ui_cells = [
                c
                for c in week_row.get("days", ())
                if not c.get("is_padding")
            ]
            indexer_days_in_panel = panel_weeks.get(lunar_idx, [])
            global_days = weeks_by_index.get(lunar_idx, [])

            if len(ui_cells) != len(indexer_days_in_panel):
                ui_mismatch_weeks.add(lunar_idx)
                mismatches.append(
                    UiIndexerMismatch(
                        zodiac_window_index=panel_index,
                        lunar_week_index=lunar_idx,
                        indexer_day_count=len(indexer_days_in_panel),
                        ui_non_padding_cell_count=len(ui_cells),
                        mismatch_type="panel_day_count_mismatch",
                        anomaly_class="UI_SPLIT_BUG",
                    )
                )

            if len(global_days) == 1 and len(ui_cells) == 1:
                if ui_cells[0].get("lunar_week_day_index") != 1:
                    ui_mismatch_weeks.add(lunar_idx)
                    mismatches.append(
                        UiIndexerMismatch(
                            zodiac_window_index=panel_index,
                            lunar_week_index=lunar_idx,
                            indexer_day_count=1,
                            ui_non_padding_cell_count=len(ui_cells),
                            mismatch_type="single_day_non_column_one",
                            anomaly_class="UI_SPLIT_BUG",
                        )
                    )

    return mismatches, ui_mismatch_weeks


def run_phase11_4_distribution_audit(
    dynamic_registry: DynamicCycleRegistry,
    calendar_registry: CalendarRegistry,
    event_graphs: dict[str, tuple[BoundaryEvent, ...]],
    *,
    day_seconds: float = CALENDAR_DAY_SECONDS,
) -> DistributionAuditReport:
    """Run complete read-only Phase 11.4 distribution audit."""
    lunar_events = event_graphs.get("lunar_phase", ())
    frozen_map = _load_frozen_map(calendar_registry)

    weeks_by_index: dict[int, list[CalendarDayInstance]] = defaultdict(list)
    for day in calendar_registry.calendar_days:
        if day.lunar_week_index >= 0:
            weeks_by_index[day.lunar_week_index].append(day)

    horizon_end = 0.0
    if calendar_registry.calendar_days:
        horizon_end = max(d.end_mayan_atomic_s for d in calendar_registry.calendar_days)

    ui_mismatches, ui_mismatch_weeks = _analyze_ui_vs_indexer(
        calendar_registry, dynamic_registry, weeks_by_index, event_graphs
    )

    lunar_records: list[LunarWeekRecord] = []
    week_lengths: list[int] = []

    for week in calendar_registry.lunar_weeks:
        days = sorted(
            weeks_by_index.get(week.lunar_week_index, []),
            key=lambda d: d.start_mayan_atomic_s,
        )
        length = len(days)
        week_lengths.append(length)
        if not days:
            continue
        start = days[0].start_mayan_atomic_s
        end = days[-1].end_mayan_atomic_s
        anchors = _anchors_in_span(lunar_events, start, end)
        lunar_records.append(
            LunarWeekRecord(
                lunar_week_index=week.lunar_week_index,
                week_length_days=length,
                anchor_count_in_week=len(anchors),
                anchor_boundary_ids=tuple(a.boundary_id for a in anchors),
                si_span_start_mayan_atomic_s=start,
                si_span_end_mayan_atomic_s=end,
                segment_class=_week_segment_class(length, len(anchors)),
                zodiac_signs_present=tuple(sorted({d.zodiac_sign for d in days})),
                zodiac_window_indices=tuple(sorted({d.zodiac_window_index for d in days})),
            )
        )

    month_records: list[ZodiacMonthRecord] = []
    month_lengths: list[int] = []
    global_dup, _ = _global_day_assignments(calendar_registry)

    for window in dynamic_registry.zodiac_windows:
        idx = window.cycle_index
        days = calendar_days_for_window(calendar_registry, idx)
        panel_days = calendar_days_for_panel(calendar_registry, idx, event_graphs)
        length = len(days)
        month_lengths.append(length)

        week_ids = {d.lunar_week_index for d in panel_days if d.lunar_week_index >= 0}
        anchor_count = len(
            _anchors_in_span(
                lunar_events,
                days[0].start_mayan_atomic_s if days else window.start.mayan_atomic_s,
                days[-1].end_mayan_atomic_s if days else window.end.mayan_atomic_s,
            )
        )
        contiguous, orphan, _ = _check_month_contiguity(days, day_seconds)

        month_records.append(
            ZodiacMonthRecord(
                zodiac_window_index=idx,
                zodiac_sign=window.sign,
                month_length_days=length,
                lunar_week_count=len(week_ids),
                anchor_events_in_month=anchor_count,
                month_band=_month_band(length),
                first_day_start_mayan_atomic_s=days[0].start_mayan_atomic_s if days else 0.0,
                last_day_end_mayan_atomic_s=days[-1].end_mayan_atomic_s if days else 0.0,
                is_contiguous=contiguous,
                orphan_day_count=orphan,
                duplicate_assignment_count=global_dup if idx == 0 else 0,
            )
        )

    trailing_window_days = [
        d
        for d in calendar_registry.calendar_days
        if d.zodiac_window_index >= len(dynamic_registry.zodiac_windows)
    ]
    if trailing_window_days:
        by_idx: dict[int, list[CalendarDayInstance]] = defaultdict(list)
        for d in trailing_window_days:
            by_idx[d.zodiac_window_index].append(d)
        for idx, days in sorted(by_idx.items()):
            days_sorted = sorted(days, key=lambda d: d.day_ordinal)
            length = len(days_sorted)
            month_lengths.append(length)
            contiguous, orphan, _ = _check_month_contiguity(tuple(days_sorted), day_seconds)
            month_records.append(
                ZodiacMonthRecord(
                    zodiac_window_index=idx,
                    zodiac_sign=days_sorted[0].zodiac_sign,
                    month_length_days=length,
                    lunar_week_count=len(
                        {d.lunar_week_index for d in days_sorted if d.lunar_week_index >= 0}
                    ),
                    anchor_events_in_month=0,
                    month_band="boundary_truncated",
                    first_day_start_mayan_atomic_s=days_sorted[0].start_mayan_atomic_s,
                    last_day_end_mayan_atomic_s=days_sorted[-1].end_mayan_atomic_s,
                    is_contiguous=contiguous,
                    orphan_day_count=orphan,
                    duplicate_assignment_count=0,
                )
            )

    degenerate_traces: list[DegenerateWeekTrace] = []
    for record in lunar_records:
        if record.week_length_days > 3:
            continue
        days = tuple(
            sorted(
                weeks_by_index[record.lunar_week_index],
                key=lambda d: d.start_mayan_atomic_s,
            )
        )
        si_intervals = tuple(
            {
                "interval_id": int(d.start_mayan_atomic_s // day_seconds),
                "start": d.start_mayan_atomic_s,
                "end": d.end_mayan_atomic_s,
            }
            for d in days
        )
        anchors = _anchors_in_span(
            lunar_events,
            record.si_span_start_mayan_atomic_s,
            record.si_span_end_mayan_atomic_s,
        )
        anchor_dicts = tuple(
            {
                "boundary_id": a.boundary_id,
                "timestamp_mayan_atomic_s": a.mayan_atomic_s,
            }
            for a in anchors
        )
        root, anomaly, rationale = _classify_degenerate_week(
            record.lunar_week_index,
            days,
            calendar_registry=calendar_registry,
            lunar_events=lunar_events,
            horizon_end=horizon_end,
            ui_mismatch=record.lunar_week_index in ui_mismatch_weeks,
        )
        degenerate_traces.append(
            DegenerateWeekTrace(
                lunar_week_index=record.lunar_week_index,
                week_length_days=record.week_length_days,
                first_timestamp_mayan_atomic_s=record.si_span_start_mayan_atomic_s,
                last_timestamp_mayan_atomic_s=record.si_span_end_mayan_atomic_s,
                si_day_intervals=si_intervals,
                anchor_events=anchor_dicts,
                root_cause=root,
                anomaly_class=anomaly,
                rationale=rationale,
                day_details=tuple(_day_dict(d) for d in days),
            )
        )

    degenerate_traces.sort(key=lambda t: (t.week_length_days, t.lunar_week_index))
    top_degenerate = tuple(degenerate_traces[:10])
    examples = tuple(degenerate_traces[: min(3, len(degenerate_traces))])

    anomaly_counts: dict[str, int] = defaultdict(int)
    for trace in degenerate_traces:
        anomaly_counts[trace.anomaly_class] += 1
    for mismatch in ui_mismatches:
        anomaly_counts[mismatch.anomaly_class] += 1

    degenerate_count = sum(1 for r in lunar_records if r.week_length_days <= 3)
    single_day = sum(1 for r in lunar_records if r.week_length_days == 1)

    diagnostic_summary = {
        "degenerate_weeks_total": degenerate_count,
        "single_day_weeks": single_day,
        "ui_indexer_mismatch_count": len(ui_mismatches),
        "months_outside_29_31": sum(
            1 for m in month_records if m.month_band != "full"
        ),
        "all_months_contiguous": all(m.is_contiguous for m in month_records if m.month_length_days > 0),
        "global_duplicate_day_keys": global_dup,
        "primary_degenerate_cause": _dominant_cause(degenerate_traces),
        "ui_split_confirmed": len(ui_mismatches) > 0,
        "indexer_degeneracy_without_ui_bug": len(ui_mismatches) == 0 and degenerate_count > 0,
        "frozen_anchor_map_present": frozen_map is not None,
    }

    return DistributionAuditReport(
        indexer_id=str(calendar_registry.metadata.get("indexer", "unknown")),
        calendar_spec_id=calendar_registry.calendar_spec_id,
        total_lunar_weeks=len(lunar_records),
        total_zodiac_months=len(month_records),
        lunar_week_stats=_build_histogram(week_lengths, LUNAR_WEEK_BUCKETS),
        zodiac_month_stats=_build_histogram(month_lengths, MONTH_BUCKETS),
        lunar_week_records=tuple(lunar_records),
        zodiac_month_records=tuple(month_records),
        degenerate_week_traces=tuple(degenerate_traces),
        top_degenerate_weeks=top_degenerate,
        example_traces=examples,
        ui_indexer_mismatches=tuple(ui_mismatches),
        anomaly_classification_counts=dict(anomaly_counts),
        diagnostic_summary=diagnostic_summary,
    )


def _dominant_cause(traces: list[DegenerateWeekTrace]) -> str:
    if not traces:
        return "none"
    counts: dict[str, int] = defaultdict(int)
    for t in traces:
        counts[t.root_cause] += 1
    return max(counts.items(), key=lambda x: x[1])[0]


def render_distribution_audit_markdown(report: DistributionAuditReport) -> str:
    lines: list[str] = [
        "# Phase 11.4 — Lunar Week & Month Distribution Audit",
        "",
        "Read-only structural diagnostic. **No indexer or UI modifications.**",
        "",
        "## Executive Summary",
        "",
        f"- **Indexer:** `{report.indexer_id}`",
        f"- **Spec:** `{report.calendar_spec_id}`",
        f"- **Total lunar weeks:** {report.total_lunar_weeks}",
        f"- **Total zodiac months:** {report.total_zodiac_months}",
        "",
    ]
    for key, val in report.diagnostic_summary.items():
        lines.append(f"- **{key.replace('_', ' ').title()}:** {val}")

    lines.extend(
        [
            "",
            "## Section 1 — Lunar Week Distribution",
            "",
            f"- Mean length: {report.lunar_week_stats.mean:.3f} days",
            f"- Median length: {report.lunar_week_stats.median:.1f} days",
            f"- Std dev: {report.lunar_week_stats.stdev:.3f}",
            f"- Range: {report.lunar_week_stats.min_value}–{report.lunar_week_stats.max_value} days",
            "",
            "| Bucket | Count | % |",
            "|--------|-------|---|",
        ]
    )
    for bucket in report.lunar_week_stats.histogram:
        lines.append(
            f"| {bucket.bucket_id} | {bucket.count} | {bucket.percentage:.2f}% |"
        )

    seg_counts: dict[str, int] = defaultdict(int)
    for rec in report.lunar_week_records:
        seg_counts[rec.segment_class] += 1
    lines.extend(["", "### Week segmentation classes", ""])
    for cls, count in sorted(seg_counts.items()):
        lines.append(f"- `{cls}`: {count}")

    lines.extend(
        [
            "",
            "## Section 2 — Zodiac Month Distribution",
            "",
            f"- Mean length: {report.zodiac_month_stats.mean:.3f} days",
            f"- Median length: {report.zodiac_month_stats.median:.1f} days",
            f"- Std dev: {report.zodiac_month_stats.stdev:.3f}",
            f"- Range: {report.zodiac_month_stats.min_value}–{report.zodiac_month_stats.max_value} days",
            "",
            "| Bucket | Count | % |",
            "|--------|-------|---|",
        ]
    )
    for bucket in report.zodiac_month_stats.histogram:
        lines.append(
            f"| {bucket.bucket_id} | {bucket.count} | {bucket.percentage:.2f}% |"
        )

    band_counts: dict[str, int] = defaultdict(int)
    for rec in report.zodiac_month_records:
        band_counts[rec.month_band] += 1
    lines.extend(["", "### Month band classes", ""])
    for band, count in sorted(band_counts.items()):
        lines.append(f"- `{band}`: {count}")

    lines.extend(["", "## Section 3 — Degenerate Weeks (≤3 days)", ""])
    lines.append(f"Total degenerate weeks: **{len(report.degenerate_week_traces)}**")
    lines.extend(["", "### Top 10 worst cases", ""])
    for i, trace in enumerate(report.top_degenerate_weeks, 1):
        lines.append(
            f"{i}. Week `{trace.lunar_week_index}` — {trace.week_length_days}d, "
            f"cause=`{trace.root_cause}`, class=`{trace.anomaly_class}`"
        )

    lines.extend(["", "### Full trace examples (≥3)", ""])
    for i, trace in enumerate(report.example_traces, 1):
        lines.extend(
            [
                f"#### Example {i}: week `{trace.lunar_week_index}` ({trace.week_length_days} days)",
                "",
                f"- **Root cause:** `{trace.root_cause}`",
                f"- **Classification:** `{trace.anomaly_class}`",
                f"- **Rationale:** {trace.rationale}",
                f"- **SI span:** {trace.first_timestamp_mayan_atomic_s} → "
                f"{trace.last_timestamp_mayan_atomic_s}",
                f"- **Anchors:** {trace.anchor_events}",
                "",
            ]
        )

    lines.extend(["", "## Section 4 — UI vs Indexer", ""])
    if report.ui_indexer_mismatches:
        for m in report.ui_indexer_mismatches[:20]:
            lines.append(
                f"- Window {m.zodiac_window_index}, week {m.lunar_week_index}: "
                f"indexer={m.indexer_day_count}, UI={m.ui_non_padding_cell_count} "
                f"({m.mismatch_type})"
            )
    else:
        lines.append(
            "No UI/indexer mismatches detected — degenerate weeks originate in indexer "
            "grouping, not render-layer re-slicing."
        )

    lines.extend(["", "## Section 5 — Month Boundary Sanity", ""])
    non_contig = [m for m in report.zodiac_month_records if not m.is_contiguous]
    if non_contig:
        lines.append(f"- **Non-contiguous months:** {len(non_contig)}")
    else:
        lines.append("- All months have contiguous SI-day assignment.")
    lines.append(
        f"- **Global duplicate (window, ordinal) keys:** "
        f"{report.diagnostic_summary.get('global_duplicate_day_keys', 0)}"
    )

    lines.extend(["", "## Section 6 — Anomaly Classification", ""])
    if report.anomaly_classification_counts:
        for cls, count in sorted(report.anomaly_classification_counts.items()):
            lines.append(f"- `{cls}`: {count}")
    else:
        lines.append("- No anomalies classified.")

    lines.extend(
        [
            "",
            "---",
            "",
            "*Generated by `phase11_4_distribution_audit.py` — diagnostic only.*",
        ]
    )
    return "\n".join(lines)


def write_distribution_audit_report(
    report: DistributionAuditReport,
    path: Path,
    *,
    json_path: Path | None = None,
) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_distribution_audit_markdown(report), encoding="utf-8")
    if json_path is not None:
        json_path.parent.mkdir(parents=True, exist_ok=True)
        json_path.write_text(
            json.dumps(report.to_dict(), indent=2, sort_keys=True),
            encoding="utf-8",
        )
    return path
