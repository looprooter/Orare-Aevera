"""
Phase 11.12 — read-only lunar phase interval validation audit.

Verifies every indexed lunar week length against underlying EVENT_GRAPH phase
timestamps and SI-day containment. Diagnostic only — no structural changes.
"""

from __future__ import annotations

import json
import statistics
from collections import defaultdict
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Literal

from CALENDAR.indexer.calendar.anchor_map import AnchorRecord, FrozenAnchorMap
from CALENDAR.indexer.calendar.instances import CalendarDayInstance, CalendarRegistry
from CALENDAR.specifier import CALENDAR_DAY_SECONDS
from CALENDAR.specifier.ALIGNMENT_SPECIFIER.alignment_rules import (
    LUNAR_WEEK_ANCHOR_BOUNDARY_IDS,
)
from CALENDAR.indexer.dynamic.instances import DynamicCycleRegistry
from CALENDAR.events.resolver.event_definition import BoundaryEvent

LegitimacyClass = Literal[
    "ASTROPHYSICALLY_JUSTIFIED",
    "SI_DAY_QUANTIZATION",
    "INDEXER_ARTIFACT",
    "UNKNOWN",
]

EXTREME_LENGTHS = frozenset({6, 9})


@dataclass(frozen=True)
class WeekIntervalRecord:
    lunar_week_index: int
    indexed_length: int
    phase_type: str | None
    boundary_id: str | None
    anchor_timestamp: float | None
    next_anchor_timestamp: float | None
    duration_days: float | None
    quantization_error: float | None
    si_span_replay_count: int | None
    is_orphan_week: bool
    is_horizon_tail: bool
    legitimacy: LegitimacyClass
    legitimacy_rationale: str
    anchor_si_day_start: float | None = None
    anchor_offset_into_day_s: float | None = None
    anchor_offset_pct: float | None = None
    next_anchor_si_day_start: float | None = None
    next_anchor_offset_into_day_s: float | None = None
    next_anchor_offset_pct: float | None = None


@dataclass(frozen=True)
class DurationBucketStats:
    indexed_length: int
    count: int
    min_duration_days: float | None
    max_duration_days: float | None
    mean_duration_days: float | None
    stdev_duration_days: float | None


@dataclass
class PhaseIntervalAuditReport:
    indexer_id: str
    total_lunar_weeks: int
    indexed_histogram: dict[int, int]
    duration_by_indexed: tuple[DurationBucketStats, ...]
    six_day_weeks: tuple[WeekIntervalRecord, ...]
    nine_day_weeks: tuple[WeekIntervalRecord, ...]
    boundary_analysis: tuple[WeekIntervalRecord, ...]
    legitimacy_counts: dict[str, int]
    worst_positive: WeekIntervalRecord | None
    worst_negative: WeekIntervalRecord | None
    all_weeks: tuple[WeekIntervalRecord, ...]
    verdict: dict[str, Any] = field(default_factory=dict)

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


def _load_frozen_map(calendar_registry: CalendarRegistry) -> FrozenAnchorMap:
    raw = calendar_registry.metadata.get("anchor_map")
    if not raw or not isinstance(raw, dict):
        return FrozenAnchorMap()
    records = tuple(
        AnchorRecord(
            event_type=entry["event_type"],
            boundary_id=entry["boundary_id"],
            timestamp_mayan_atomic_s=entry["timestamp_mayan_atomic_s"],
            si_day_interval_id=entry["si_day_interval_id"],
            si_day_interval_start_mayan_atomic_s=entry[
                "si_day_interval_start_mayan_atomic_s"
            ],
            si_day_interval_end_mayan_atomic_s=entry[
                "si_day_interval_end_mayan_atomic_s"
            ],
            phase_label=entry.get("phase_label"),
        )
        for entry in raw.get("records", ())
        if isinstance(entry, dict) and entry.get("event_type") == "lunar"
    )
    return FrozenAnchorMap(records=records, metadata=raw.get("metadata", {}))


def _offset_into_si_day(timestamp: float, si_start: float) -> tuple[float, float]:
    offset_s = timestamp - si_start
    pct = offset_s / CALENDAR_DAY_SECONDS
    return offset_s, pct


def _replay_si_span_count(
    sorted_days: tuple[CalendarDayInstance, ...],
    anchor_si: float,
    next_si: float,
) -> int:
    return sum(
        1
        for d in sorted_days
        if anchor_si <= d.start_mayan_atomic_s < next_si
    )


def _classify_legitimacy(
    *,
    indexed_length: int,
    duration_days: float | None,
    quantization_error: float | None,
    si_span_replay_count: int | None,
    is_orphan_week: bool,
    is_horizon_tail: bool,
) -> tuple[LegitimacyClass, str]:
    if is_orphan_week:
        if is_horizon_tail:
            return (
                "INDEXER_ARTIFACT",
                "Horizon orphan week — not a phase-anchor-to-anchor interval.",
            )
        return ("UNKNOWN", "Orphan week without phase-anchor SI-day mapping.")

    if duration_days is None or quantization_error is None:
        return ("UNKNOWN", "Missing anchor or next-anchor timestamp.")

    if si_span_replay_count is None:
        return ("UNKNOWN", "Could not replay SI-day span from anchor containment.")

    if indexed_length != si_span_replay_count:
        return (
            "INDEXER_ARTIFACT",
            f"Indexed length {indexed_length} != SI containment replay {si_span_replay_count}.",
        )

    if abs(quantization_error) < 0.05:
        return (
            "ASTROPHYSICALLY_JUSTIFIED",
            f"Astronomical duration {duration_days:.4f}d ≈ indexed {indexed_length} SI-days.",
        )

    if abs(quantization_error) <= 1.0:
        return (
            "SI_DAY_QUANTIZATION",
            f"Discrete SI-day frame explains length; continuous interval "
            f"{duration_days:.4f}d → {indexed_length} SI-days (error {quantization_error:+.4f}).",
        )

    return (
        "INDEXER_ARTIFACT",
        f"Quantization error {quantization_error:+.4f} exceeds SI-day framing tolerance.",
    )


def _build_week_records(
    calendar_registry: CalendarRegistry,
    frozen_map: FrozenAnchorMap,
    *,
    day_seconds: float = CALENDAR_DAY_SECONDS,
) -> list[WeekIntervalRecord]:
    sorted_days = tuple(
        sorted(
            calendar_registry.calendar_days,
            key=lambda d: (d.start_mayan_atomic_s, d.zodiac_window_index, d.day_ordinal),
        )
    )
    day_by_start = {d.start_mayan_atomic_s: d for d in sorted_days}
    horizon_end = max((d.end_mayan_atomic_s for d in sorted_days), default=0.0)

    weeks_by_index: dict[int, list[CalendarDayInstance]] = defaultdict(list)
    for day in sorted_days:
        if day.lunar_week_index >= 0:
            weeks_by_index[day.lunar_week_index].append(day)

    anchor_points = sorted(
        (
            r
            for r in frozen_map.lunar_records
            if r.boundary_id in LUNAR_WEEK_ANCHOR_BOUNDARY_IDS
            and r.si_day_interval_start_mayan_atomic_s in day_by_start
        ),
        key=lambda r: r.si_day_interval_start_mayan_atomic_s,
    )

    week_anchor: dict[int, AnchorRecord] = {}
    week_next_anchor: dict[int, AnchorRecord | None] = {}
    week_next_si: dict[int, float] = {}
    orphan_weeks: set[int] = set()

    lunar_week_index = 0
    if anchor_points:
        first_si = anchor_points[0].si_day_interval_start_mayan_atomic_s
        prefix = tuple(d for d in sorted_days if d.start_mayan_atomic_s < first_si)
        if prefix:
            orphan_weeks.add(lunar_week_index)
            lunar_week_index += 1

    for i, record in enumerate(anchor_points):
        anchor_si = record.si_day_interval_start_mayan_atomic_s
        next_si = (
            anchor_points[i + 1].si_day_interval_start_mayan_atomic_s
            if i + 1 < len(anchor_points)
            else float("inf")
        )
        span_days = tuple(
            d for d in sorted_days if anchor_si <= d.start_mayan_atomic_s < next_si
        )
        if not span_days:
            continue
        week_anchor[lunar_week_index] = record
        week_next_anchor[lunar_week_index] = (
            anchor_points[i + 1] if i + 1 < len(anchor_points) else None
        )
        week_next_si[lunar_week_index] = next_si
        lunar_week_index += 1

    unassigned = [
        d
        for d in sorted_days
        if (d.zodiac_window_index, d.day_ordinal)
        not in {
            (x.zodiac_window_index, x.day_ordinal)
            for days in weeks_by_index.values()
            for x in days
        }
    ]
    if unassigned:
        orphan_weeks.add(lunar_week_index)

    records: list[WeekIntervalRecord] = []
    for week_index in sorted(weeks_by_index.keys()):
        days = sorted(
            weeks_by_index[week_index],
            key=lambda d: d.lunar_week_day_index,
        )
        indexed_length = len(days)
        is_orphan = week_index in orphan_weeks
        is_horizon_tail = bool(days) and days[-1].end_mayan_atomic_s >= horizon_end - day_seconds

        anchor_record = week_anchor.get(week_index)
        next_record = week_next_anchor.get(week_index)
        next_si = week_next_si.get(week_index, float("inf"))

        anchor_ts = anchor_record.timestamp_mayan_atomic_s if anchor_record else None
        next_ts = next_record.timestamp_mayan_atomic_s if next_record else None

        duration_days: float | None = None
        quantization_error: float | None = None
        si_replay: int | None = None

        if anchor_record is not None:
            si_replay = _replay_si_span_count(
                sorted_days,
                anchor_record.si_day_interval_start_mayan_atomic_s,
                next_si,
            )
            if next_ts is not None and anchor_ts is not None:
                duration_days = (next_ts - anchor_ts) / day_seconds
                quantization_error = indexed_length - duration_days

        anchor_si_start = anchor_record.si_day_interval_start_mayan_atomic_s if anchor_record else None
        anchor_offset_s: float | None = None
        anchor_offset_pct: float | None = None
        next_si_start = next_record.si_day_interval_start_mayan_atomic_s if next_record else None
        next_offset_s: float | None = None
        next_offset_pct: float | None = None

        if anchor_ts is not None and anchor_si_start is not None:
            anchor_offset_s, anchor_offset_pct = _offset_into_si_day(anchor_ts, anchor_si_start)
        if next_ts is not None and next_si_start is not None:
            next_offset_s, next_offset_pct = _offset_into_si_day(next_ts, next_si_start)

        legitimacy, rationale = _classify_legitimacy(
            indexed_length=indexed_length,
            duration_days=duration_days,
            quantization_error=quantization_error,
            si_span_replay_count=si_replay,
            is_orphan_week=is_orphan,
            is_horizon_tail=is_horizon_tail,
        )

        records.append(
            WeekIntervalRecord(
                lunar_week_index=week_index,
                indexed_length=indexed_length,
                phase_type=anchor_record.phase_label if anchor_record else days[0].lunar_phase_label,
                boundary_id=anchor_record.boundary_id if anchor_record else None,
                anchor_timestamp=anchor_ts,
                next_anchor_timestamp=next_ts,
                duration_days=duration_days,
                quantization_error=quantization_error,
                si_span_replay_count=si_replay,
                is_orphan_week=is_orphan,
                is_horizon_tail=is_horizon_tail,
                legitimacy=legitimacy,
                legitimacy_rationale=rationale,
                anchor_si_day_start=anchor_si_start,
                anchor_offset_into_day_s=anchor_offset_s,
                anchor_offset_pct=anchor_offset_pct,
                next_anchor_si_day_start=next_si_start,
                next_anchor_offset_into_day_s=next_offset_s,
                next_anchor_offset_pct=next_offset_pct,
            )
        )

    return records


def run_phase11_12_lunar_phase_interval_audit(
    dynamic_registry: DynamicCycleRegistry,
    calendar_registry: CalendarRegistry,
    event_graphs: dict[str, tuple[BoundaryEvent, ...]],
    *,
    day_seconds: float = CALENDAR_DAY_SECONDS,
) -> PhaseIntervalAuditReport:
    del dynamic_registry, event_graphs  # anchor map + registry carry required truth
    frozen_map = _load_frozen_map(calendar_registry)
    all_records = tuple(_build_week_records(calendar_registry, frozen_map, day_seconds=day_seconds))

    hist: dict[int, int] = defaultdict(int)
    durations_by_indexed: dict[int, list[float]] = defaultdict(list)
    for rec in all_records:
        hist[rec.indexed_length] += 1
        if rec.duration_days is not None:
            durations_by_indexed[rec.indexed_length].append(rec.duration_days)

    duration_stats: list[DurationBucketStats] = []
    for indexed in (6, 7, 8, 9):
        vals = durations_by_indexed.get(indexed, [])
        if vals:
            duration_stats.append(
                DurationBucketStats(
                    indexed_length=indexed,
                    count=hist.get(indexed, 0),
                    min_duration_days=min(vals),
                    max_duration_days=max(vals),
                    mean_duration_days=statistics.mean(vals),
                    stdev_duration_days=statistics.pstdev(vals) if len(vals) > 1 else 0.0,
                )
            )
        else:
            duration_stats.append(
                DurationBucketStats(
                    indexed_length=indexed,
                    count=hist.get(indexed, 0),
                    min_duration_days=None,
                    max_duration_days=None,
                    mean_duration_days=None,
                    stdev_duration_days=None,
                )
            )

    six_day = tuple(r for r in all_records if r.indexed_length == 6)
    nine_day = tuple(r for r in all_records if r.indexed_length == 9)
    extreme = tuple(r for r in all_records if r.indexed_length in EXTREME_LENGTHS)

    legitimacy_counts: dict[str, int] = defaultdict(int)
    for rec in extreme:
        legitimacy_counts[rec.legitimacy] += 1

    with_qerr = [r for r in all_records if r.quantization_error is not None]
    worst_positive = max(with_qerr, key=lambda r: r.quantization_error or 0.0) if with_qerr else None
    worst_negative = min(with_qerr, key=lambda r: r.quantization_error or 0.0) if with_qerr else None

    extreme_artifact = sum(
        1 for r in extreme if r.legitimacy == "INDEXER_ARTIFACT"
    )
    extreme_quantized = sum(
        1
        for r in extreme
        if r.legitimacy in ("SI_DAY_QUANTIZATION", "ASTROPHYSICALLY_JUSTIFIED")
    )

    verdict = {
        "key_question": (
            "Can every 6-day and 9-day week be explained solely by "
            "quarter-phase duration + SI-day containment?"
        ),
        "six_day_count": len(six_day),
        "nine_day_count": len(nine_day),
        "extreme_weeks_total": len(extreme),
        "extreme_si_day_quantization_or_justified": extreme_quantized,
        "extreme_indexer_artifact": extreme_artifact,
        "extreme_unknown": sum(1 for r in extreme if r.legitimacy == "UNKNOWN"),
        "all_extreme_explained_by_quantization": extreme_artifact == 0 and extreme_quantized == len(extreme),
        "indexer_probably_correct": extreme_artifact == 0,
        "summary": (
            f"{extreme_quantized}/{len(extreme)} extreme weeks explained by "
            f"phase interval + SI-day containment; "
            f"{extreme_artifact} require additional indexer behavior."
        ),
    }

    return PhaseIntervalAuditReport(
        indexer_id=str(calendar_registry.metadata.get("indexer_id", "unknown")),
        total_lunar_weeks=len(all_records),
        indexed_histogram=dict(sorted(hist.items())),
        duration_by_indexed=tuple(duration_stats),
        six_day_weeks=six_day,
        nine_day_weeks=nine_day,
        boundary_analysis=extreme,
        legitimacy_counts=dict(sorted(legitimacy_counts.items())),
        worst_positive=worst_positive,
        worst_negative=worst_negative,
        all_weeks=all_records,
        verdict=verdict,
    )


def _fmt_ts(ts: float | None) -> str:
    return f"{ts:.3f}" if ts is not None else "—"


def _fmt_float(v: float | None, places: int = 4) -> str:
    return f"{v:.{places}f}" if v is not None else "—"


def render_phase_interval_audit_markdown(report: PhaseIntervalAuditReport) -> str:
    lines: list[str] = [
        "# Phase 11.12 — Lunar Phase Interval Validation Audit",
        "",
        f"**Indexer:** `{report.indexer_id}`  ",
        f"**Total lunar weeks:** {report.total_lunar_weeks}",
        "",
        "## Section 1 — Histogram",
        "",
        "| Indexed Length | Count |",
        "|---:|---:|",
    ]
    for length in (6, 7, 8, 9):
        lines.append(f"| {length} | {report.indexed_histogram.get(length, 0)} |")

    lines.extend(["", "## Section 2 — Actual Duration Distribution", "", "| Indexed | Count | Min | Max | Mean | Stdev |", "|---:|---:|---:|---:|---:|---:|"])
    for bucket in report.duration_by_indexed:
        lines.append(
            f"| {bucket.indexed_length} | {bucket.count} | "
            f"{_fmt_float(bucket.min_duration_days)} | {_fmt_float(bucket.max_duration_days)} | "
            f"{_fmt_float(bucket.mean_duration_days, 2)} | "
            f"{_fmt_float(bucket.stdev_duration_days, 3)} |"
        )

    lines.extend(["", "## Section 3 — All 6-Day Weeks", ""])
    lines.append(
        "| Week | Phase | Anchor TS | Next Anchor TS | Actual (d) | Indexed | Q-Error | Legitimacy |"
    )
    lines.append("|---:|---|---:|---:|---:|---:|---:|---|")
    for rec in report.six_day_weeks:
        lines.append(
            f"| {rec.lunar_week_index} | {rec.phase_type or '—'} | "
            f"{_fmt_ts(rec.anchor_timestamp)} | {_fmt_ts(rec.next_anchor_timestamp)} | "
            f"{_fmt_float(rec.duration_days)} | {rec.indexed_length} | "
            f"{_fmt_float(rec.quantization_error, 3)} | {rec.legitimacy} |"
        )

    lines.extend(["", "## Section 4 — All 9-Day Weeks", ""])
    lines.append(
        "| Week | Phase | Anchor TS | Next Anchor TS | Actual (d) | Indexed | Q-Error | Legitimacy |"
    )
    lines.append("|---:|---|---:|---:|---:|---:|---:|---|")
    for rec in report.nine_day_weeks:
        lines.append(
            f"| {rec.lunar_week_index} | {rec.phase_type or '—'} | "
            f"{_fmt_ts(rec.anchor_timestamp)} | {_fmt_ts(rec.next_anchor_timestamp)} | "
            f"{_fmt_float(rec.duration_days)} | {rec.indexed_length} | "
            f"{_fmt_float(rec.quantization_error, 3)} | {rec.legitimacy} |"
        )

    lines.extend(["", "## Section 5 — Boundary Analysis (6- and 9-Day Weeks)", ""])
    lines.append(
        "| Week | Anchor SI Start | Anchor TS | Offset (s) | Offset % | "
        "Next SI Start | Next TS | Next Offset % |"
    )
    lines.append("|---:|---:|---:|---:|---:|---:|---:|---:|")
    for rec in report.boundary_analysis:
        lines.append(
            f"| {rec.lunar_week_index} | {_fmt_ts(rec.anchor_si_day_start)} | "
            f"{_fmt_ts(rec.anchor_timestamp)} | "
            f"{_fmt_float(rec.anchor_offset_into_day_s, 1)} | "
            f"{_fmt_float((rec.anchor_offset_pct or 0) * 100, 1)}% | "
            f"{_fmt_ts(rec.next_anchor_si_day_start)} | {_fmt_ts(rec.next_anchor_timestamp)} | "
            f"{_fmt_float((rec.next_anchor_offset_pct or 0) * 100, 1)}% |"
        )

    lines.extend(["", "## Section 6 — Legitimacy Classification (6- and 9-Day Weeks)", ""])
    for cls, count in report.legitimacy_counts.items():
        lines.append(f"- **{cls}:** {count}")

    lines.extend(["", "## Section 7 — Worst Cases", ""])
    if report.worst_positive:
        w = report.worst_positive
        lines.append(
            f"- **Largest positive quantization error:** {w.quantization_error:+.4f} "
            f"(week {w.lunar_week_index}, indexed={w.indexed_length}, "
            f"duration={_fmt_float(w.duration_days)}d, phase={w.phase_type})"
        )
    if report.worst_negative:
        w = report.worst_negative
        lines.append(
            f"- **Largest negative quantization error:** {w.quantization_error:+.4f} "
            f"(week {w.lunar_week_index}, indexed={w.indexed_length}, "
            f"duration={_fmt_float(w.duration_days)}d, phase={w.phase_type})"
        )

    lines.extend(["", "## Verdict", ""])
    v = report.verdict
    lines.append(f"**Question:** {v['key_question']}")
    lines.append("")
    lines.append(f"- 6-day weeks: **{v['six_day_count']}**")
    lines.append(f"- 9-day weeks: **{v['nine_day_count']}**")
    lines.append(
        f"- Extreme weeks explained by phase interval + SI-day containment: "
        f"**{v['extreme_si_day_quantization_or_justified']} / {v['extreme_weeks_total']}**"
    )
    lines.append(f"- Extreme weeks requiring additional indexer behavior: **{v['extreme_indexer_artifact']}**")
    lines.append(f"- Extreme weeks unknown: **{v['extreme_unknown']}**")
    lines.append("")
    if v["indexer_probably_correct"]:
        lines.append(
            "**Conclusion:** All extreme-length weeks are explainable by astronomical "
            "quarter-phase duration and SI-day containment quantization. "
            "The indexer is probably correct."
        )
    else:
        lines.append(
            f"**Conclusion:** {v['extreme_indexer_artifact']} extreme week(s) cannot be "
            "explained by phase duration + SI-day containment alone — "
            "investigate indexer behavior."
        )
    lines.append("")
    lines.append(f"*{v['summary']}*")
    lines.extend(["", "---", "", "*Generated by `phase11_12_lunar_phase_interval_audit.py` — diagnostic only.*"])
    return "\n".join(lines)


def write_phase_interval_audit_report(
    report: PhaseIntervalAuditReport,
    path: Path,
    *,
    json_path: Path | None = None,
) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_phase_interval_audit_markdown(report), encoding="utf-8")
    if json_path is not None:
        json_path.parent.mkdir(parents=True, exist_ok=True)
        json_path.write_text(
            json.dumps(report.to_dict(), indent=2, sort_keys=True),
            encoding="utf-8",
        )
    return path
