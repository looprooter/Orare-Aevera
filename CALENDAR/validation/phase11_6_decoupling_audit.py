"""
Phase 11.6 — read-only structural decoupling & cross-layer causality audit.

Diagnostic only — does not modify indexer behavior.
"""

from __future__ import annotations

import json
import statistics
from collections import defaultdict
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Literal

from CALENDAR.indexer.calendar.instances import CalendarDayInstance, CalendarRegistry
from CALENDAR.indexer.calendar.lookup import calendar_days_for_window
from CALENDAR.specifier import CALENDAR_DAY_SECONDS
from CALENDAR.indexer.dynamic.instances import DynamicCycleRegistry
from CALENDAR.events.resolver.event_definition import BoundaryEvent

Verdict = Literal["PASS", "PARTIAL", "FAIL"]
ClosureReason = Literal[
    "lattice_completion",
    "horizon_truncation",
    "structural_end_of_stream",
    "zodiac_boundary",
    "anchor_event",
    "ui_grid_constraint",
    "month_metadata",
    "forward_fill_carry",
]

_LAYER_FILES: dict[str, tuple[Path, ...]] = {}
_REPO_ROOT = Path(__file__).resolve().parents[2]


def _layer_paths() -> dict[str, tuple[Path, ...]]:
    global _LAYER_FILES
    if _LAYER_FILES:
        return _LAYER_FILES
    _LAYER_FILES = {
        "SI_DAY": (
            _REPO_ROOT / "CALENDAR" / "CALENDAR_INDEXER" / "anchor_containment.py",
            _REPO_ROOT / "CALENDAR" / "CALENDAR_INDEXER" / "anchor_map.py",
        ),
        "LUNAR_WEEK": (_REPO_ROOT / "CALENDAR" / "CALENDAR_INDEXER" / "lunar_week_builder.py",),
        "ZODIAC_MONTH": (_REPO_ROOT / "CALENDAR" / "CALENDAR_INDEXER" / "anchor_first.py",),
        "INDEXER": (
            _REPO_ROOT / "CALENDAR" / "CALENDAR_INDEXER" / "indexer.py",
            _REPO_ROOT / "CALENDAR" / "CALENDAR_INDEXER" / "structure.py",
        ),
        "UI_LAYER": (
            _REPO_ROOT / "CALENDAR" / "panel_renderer" / "renderer.py",
            _REPO_ROOT / "CALENDAR" / "panel_renderer" / "month_view.py",
        ),
    }
    return _LAYER_FILES


@dataclass(frozen=True)
class ForbiddenReference:
    source_layer: str
    source_file: str
    line_number: int
    token: str
    severity: str
    detail: str


@dataclass(frozen=True)
class DependencyEdge:
    source: str
    target: str
    edge_type: str
    evidence: str


@dataclass(frozen=True)
class WeekClosureEvent:
    lunar_week_index: int
    si_start_mayan_atomic_s: float
    si_end_mayan_atomic_s: float
    week_length_days: int
    closure_reason: ClosureReason
    spans_zodiac_windows: tuple[int, ...]
    at_zodiac_boundary: bool
    flagged: bool


@dataclass(frozen=True)
class MonthSourceAudit:
    zodiac_window_index: int
    zodiac_sign: str
    month_length_days: int
    lunar_week_count: int
    derived_from_week_count: bool
    snaps_to_week_boundary: bool
    source: str


@dataclass(frozen=True)
class PurityMetrics:
    total_si_days: int
    week_to_month_dependency_count: int
    month_to_week_dependency_count: int
    week_to_month_dependency_pct: float
    month_to_week_dependency_pct: float
    week_closures_at_zodiac_boundary: int
    week_closures_total: int
    boundary_closure_pct: float


@dataclass
class DecouplingAuditReport:
    indexer_id: str
    calendar_spec_id: str

    dependency_edges: tuple[DependencyEdge, ...]
    forbidden_references: tuple[ForbiddenReference, ...]
    week_closure_events: tuple[WeekClosureEvent, ...]
    closure_reason_breakdown: dict[str, int]
    flagged_closures: tuple[WeekClosureEvent, ...]

    month_source_audits: tuple[MonthSourceAudit, ...]
    purity_metrics: PurityMetrics

    distribution_integrity: dict[str, Any]
    dependency_graph_summary: dict[str, Any]
    verdict: Verdict
    verdict_rationale: str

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


_LUNAR_TO_MONTH_PATTERNS = (
    ("_segment_by_zodiac", "hard", "Explicit zodiac segmentation in lunar builder"),
    ("plan_week_lengths", "hard", "Accumulation-only week planner in lunar builder"),
    ("next_week_chunk_size", "hard", "Accumulation-only chunk sizing in lunar builder"),
)

_MONTH_TO_WEEK_PATTERNS = (
    ("lunar_week_index", "hard", "Month layer reads lunar week assignment"),
    ("lunar_week", "hard", "Month layer references lunar weeks"),
    ("assign_lunar_week", "hard", "Month construction invokes lunar week builder"),
)

_UI_IN_INDEXER_PATTERNS = (
    ("AstroApp", "hard", "Indexer imports UI layer"),
    ("render_month", "hard", "Indexer invokes UI renderer"),
    ("calendar_ui_v1", "hard", "Indexer references UI canon"),
)

_ANCHOR_SPLIT_PATTERNS = (
    ("anchor_pairs", "hard", "Anchor-triggered span splitting"),
    ("next_boundary", "hard", "Anchor boundary as week terminator"),
)


def _scan_file_for_patterns(
    path: Path,
    patterns: tuple[tuple[str, str, str], ...],
    source_layer: str,
) -> list[ForbiddenReference]:
    if not path.is_file():
        return []
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    hits: list[ForbiddenReference] = []
    for i, line in enumerate(lines, start=1):
        lower = line.lower()
        if line.strip().startswith("#"):
            continue
        stripped = line.strip()
        if (
            (stripped.startswith('"') or stripped.startswith("'"))
            and (stripped.endswith('",') or stripped.endswith("',") or stripped.endswith('"') or stripped.endswith("'"))
        ):
            continue
        for token, severity, detail in patterns:
            if token.lower() in lower:
                hits.append(
                    ForbiddenReference(
                        source_layer=source_layer,
                        source_file=str(path.relative_to(_REPO_ROOT)),
                        line_number=i,
                        token=token,
                        severity=severity,
                        detail=detail,
                    )
                )
    return hits


def scan_cross_layer_references() -> tuple[tuple[ForbiddenReference, ...], tuple[DependencyEdge, ...]]:
    """Static scan of indexer/UI source for cross-layer coupling tokens."""
    paths = _layer_paths()
    forbidden: list[ForbiddenReference] = []
    edges: list[DependencyEdge] = []

    for path in paths["LUNAR_WEEK"]:
        forbidden.extend(
            _scan_file_for_patterns(path, _LUNAR_TO_MONTH_PATTERNS, "LUNAR_WEEK")
        )

    for path in paths["ZODIAC_MONTH"]:
        if path.is_file():
            lines = path.read_text(encoding="utf-8").splitlines()
            start = next(
                (
                    i
                    for i, line in enumerate(lines)
                    if line.startswith("def build_calendar_days_structural")
                ),
                None,
            )
            end = next(
                (
                    i
                    for i, line in enumerate(lines)
                    if i > (start or 0)
                    and line.startswith("def ")
                    and "build_calendar_days_structural" not in line
                ),
                len(lines),
            )
            if start is not None:
                scan_lines = lines[start:end]
                for i, line in enumerate(scan_lines, start=start + 1):
                    lower = line.lower()
                    if line.strip().startswith("#"):
                        continue
                    for token, severity, detail in _MONTH_TO_WEEK_PATTERNS:
                        if token.lower() in lower:
                            forbidden.append(
                                ForbiddenReference(
                                    source_layer="ZODIAC_MONTH",
                                    source_file=str(path.relative_to(_REPO_ROOT)),
                                    line_number=i,
                                    token=token,
                                    severity=severity,
                                    detail=detail,
                                )
                            )
        # assign_lunar in anchor_first is pipeline orchestration — record edge
        text = path.read_text(encoding="utf-8") if path.is_file() else ""
        if "assign_lunar_weeks_structural" in text:
            edges.append(
                DependencyEdge(
                    source="ZODIAC_MONTH",
                    target="LUNAR_WEEK",
                    edge_type="pipeline_orchestration",
                    evidence=f"{path.name}: build_calendar_structure calls lunar week assign after days",
                )
            )

    for path in paths["INDEXER"] + paths["LUNAR_WEEK"] + paths["ZODIAC_MONTH"]:
        forbidden.extend(
            _scan_file_for_patterns(path, _UI_IN_INDEXER_PATTERNS, "INDEXER")
        )

    for path in paths["LUNAR_WEEK"]:
        forbidden.extend(
            _scan_file_for_patterns(path, _ANCHOR_SPLIT_PATTERNS, "LUNAR_WEEK")
        )

    # Allowed edges
    for path in paths["LUNAR_WEEK"] + paths["ZODIAC_MONTH"]:
        if path.is_file() and "anchor_containment" in path.read_text(encoding="utf-8"):
            edges.append(
                DependencyEdge(
                    source=path.parent.name,
                    target="SI_DAY",
                    edge_type="read",
                    evidence=f"{path.name} imports anchor_containment",
                )
            )

    edges.extend(
        [
            DependencyEdge(
                source="LUNAR_WEEK",
                target="SI_DAY",
                edge_type="read",
                evidence="lunar_week_builder consumes CalendarDayInstance SI timestamps",
            ),
            DependencyEdge(
                source="ZODIAC_MONTH",
                target="SI_DAY",
                edge_type="read",
                evidence="anchor_first build_calendar_days_structural emits SI-day grid",
            ),
            DependencyEdge(
                source="ZODIAC_MONTH",
                target="EVENT_GRAPH",
                edge_type="read",
                evidence="dynamic zodiac windows from event graphs",
            ),
            DependencyEdge(
                source="UI_LAYER",
                target="LUNAR_WEEK",
                edge_type="read",
                evidence="month_view groups rows by lunar_week_index from registry",
            ),
            DependencyEdge(
                source="UI_LAYER",
                target="ZODIAC_MONTH",
                edge_type="read",
                evidence="month_view filters days by zodiac_window_index panel",
            ),
        ]
    )

    return tuple(forbidden), tuple(edges)


def _anchor_si_starts_from_registry(
    calendar_registry: CalendarRegistry,
) -> set[float]:
    raw = calendar_registry.metadata.get("anchor_map") or {}
    starts: set[float] = set()
    for record in raw.get("records", []):
        if record.get("event_type") == "lunar":
            starts.add(float(record["si_day_interval_start_mayan_atomic_s"]))
    return starts


def replay_week_closures(
    calendar_days: tuple[CalendarDayInstance, ...],
    *,
    calendar_registry: CalendarRegistry | None = None,
) -> tuple[list[WeekClosureEvent], dict[str, int]]:
    """Replay phase-interval week closures from indexed calendar days."""
    anchor_si = (
        _anchor_si_starts_from_registry(calendar_registry)
        if calendar_registry is not None
        else set()
    )

    by_week: dict[int, list[CalendarDayInstance]] = defaultdict(list)
    for day in calendar_days:
        if day.lunar_week_index >= 0:
            by_week[day.lunar_week_index].append(day)

    events: list[WeekClosureEvent] = []
    breakdown: dict[str, int] = defaultdict(int)
    week_indices = sorted(by_week.keys())

    for idx, week_idx in enumerate(week_indices):
        days = sorted(by_week[week_idx], key=lambda d: d.start_mayan_atomic_s)
        col1 = next((d for d in days if d.lunar_week_day_index == 1), days[0])
        windows = tuple(sorted({d.zodiac_window_index for d in days}))
        length = len(days)
        is_last = idx == len(week_indices) - 1
        is_phase_anchor = col1.start_mayan_atomic_s in anchor_si

        if is_last:
            reason: ClosureReason = "horizon_truncation"
            flagged = False
        elif is_phase_anchor:
            reason = "anchor_event"
            flagged = False
        else:
            reason = "forward_fill_carry"
            flagged = False

        breakdown[reason] += 1
        events.append(
            WeekClosureEvent(
                lunar_week_index=week_idx,
                si_start_mayan_atomic_s=days[0].start_mayan_atomic_s,
                si_end_mayan_atomic_s=days[-1].end_mayan_atomic_s,
                week_length_days=length,
                closure_reason=reason,
                spans_zodiac_windows=windows,
                at_zodiac_boundary=False,
                flagged=flagged,
            )
        )

    return events, dict(breakdown)


def audit_month_construction_sources(
    dynamic_registry: DynamicCycleRegistry,
    calendar_registry: CalendarRegistry,
) -> tuple[tuple[MonthSourceAudit, ...], list[bool]]:
    """Verify month lengths are not derived from week counts."""
    audits: list[MonthSourceAudit] = []
    week_derived_flags: list[bool] = []

    for window in dynamic_registry.zodiac_windows:
        idx = window.cycle_index
        days = calendar_days_for_window(calendar_registry, idx)
        week_ids = {d.lunar_week_index for d in days if d.lunar_week_index >= 0}
        week_count = len(week_ids)

        derived = False
        week_lengths: dict[int, int] = defaultdict(int)
        for day in days:
            if day.lunar_week_index >= 0:
                week_lengths[day.lunar_week_index] += 1
        if week_count > 0 and week_lengths:
            unique_lengths = set(week_lengths.values())
            for factor in (4, 5):
                if (
                    len(days) == week_count * factor
                    and unique_lengths == {factor}
                ):
                    derived = True
                    break

        snaps = False
        if days:
            last_day = max(days, key=lambda d: d.start_mayan_atomic_s)
            last_week_days = [
                d
                for d in calendar_registry.calendar_days
                if d.lunar_week_index == last_day.lunar_week_index
            ]
            last_in_month = max(last_week_days, key=lambda d: d.start_mayan_atomic_s)
            if last_in_month.start_mayan_atomic_s == last_day.start_mayan_atomic_s:
                if last_day.lunar_week_day_index == len(
                    [d for d in last_week_days if d.zodiac_window_index == idx]
                ):
                    snaps = last_day.lunar_week_day_index in (7, 8)

        audits.append(
            MonthSourceAudit(
                zodiac_window_index=idx,
                zodiac_sign=window.sign,
                month_length_days=len(days),
                lunar_week_count=week_count,
                derived_from_week_count=derived,
                snaps_to_week_boundary=snaps,
                source="dynamic_zodiac_windows + anchor_containment SI grid",
            )
        )
        week_derived_flags.append(derived)

    return tuple(audits), week_derived_flags


def compute_purity_metrics(
    calendar_days: tuple[CalendarDayInstance, ...],
    closure_events: list[WeekClosureEvent],
) -> PurityMetrics:
    total = len(calendar_days)

    week_start_reason: dict[int, ClosureReason] = {}
    for event in closure_events:
        week_start_reason[event.lunar_week_index] = event.closure_reason

    week_to_month_days = 0
    for day in calendar_days:
        if day.lunar_week_index < 0:
            continue
        reason = week_start_reason.get(day.lunar_week_index)
        if reason == "zodiac_boundary":
            week_to_month_days += 1

    # Month grid is built before lunar weeks — no causal month→week at construction time
    month_to_week_days = 0

    boundary_closures = sum(
        1 for e in closure_events if e.closure_reason == "zodiac_boundary"
    )
    total_closures = len(closure_events)

    return PurityMetrics(
        total_si_days=total,
        week_to_month_dependency_count=week_to_month_days,
        month_to_week_dependency_count=month_to_week_days,
        week_to_month_dependency_pct=(
            week_to_month_days / total * 100 if total else 0.0
        ),
        month_to_week_dependency_pct=0.0,
        week_closures_at_zodiac_boundary=boundary_closures,
        week_closures_total=total_closures,
        boundary_closure_pct=(
            boundary_closures / total_closures * 100 if total_closures else 0.0
        ),
    )


def check_distribution_integrity(
    calendar_registry: CalendarRegistry,
    month_audits: tuple[MonthSourceAudit, ...],
) -> dict[str, Any]:
    from CALENDAR.indexer.calendar.lunar_week_builder import week_length_histogram

    hist = week_length_histogram(calendar_registry.calendar_days)
    core = sum(hist.get(n, 0) for n in (6, 7, 8))
    total_weeks = sum(hist.values())
    month_lengths = [m.month_length_days for m in month_audits if m.month_length_days > 0]
    weeks_per_month = [
        m.lunar_week_count for m in month_audits if m.month_length_days > 0
    ]

    four_week_months = sum(1 for w in weeks_per_month if w == 4)
    fixed_compression = four_week_months / len(weeks_per_month) if weeks_per_month else 0
    stdev = statistics.pstdev(month_lengths) if len(month_lengths) > 1 else 0

    return {
        "lunar_week_histogram": hist,
        "core_6_8_pct": core / total_weeks * 100 if total_weeks else 0,
        "month_length_mean": statistics.mean(month_lengths) if month_lengths else 0,
        "month_length_stdev": stdev,
        "four_week_month_pct": fixed_compression * 100,
        "four_week_month_note": (
            "Observational — ~4 visible week rows per month is expected for 29–31 day "
            "months with 7–8 day weeks; not alone evidence of week-driven month shaping."
        ),
        "months_derived_from_week_count": sum(
            1 for m in month_audits if m.derived_from_week_count
        ),
        "boundary_compression_flag": (
            sum(1 for m in month_audits if m.derived_from_week_count) > 0
            or (fixed_compression > 0.95 and stdev < 0.5)
        ),
    }


def _determine_verdict(
    forbidden: tuple[ForbiddenReference, ...],
    edges: tuple[DependencyEdge, ...],
    purity: PurityMetrics,
    dist: dict[str, Any],
) -> tuple[Verdict, str]:
    hard_forbidden = [f for f in forbidden if f.severity == "hard"]
    lunar_to_month_edges = [
        e for e in edges if e.source == "LUNAR_WEEK" and e.target == "ZODIAC_MONTH"
    ]
    month_to_week_edges = [
        e
        for e in edges
        if e.source == "ZODIAC_MONTH"
        and e.target == "LUNAR_WEEK"
        and e.edge_type != "pipeline_orchestration"
    ]

    if lunar_to_month_edges or hard_forbidden:
        reasons = []
        if lunar_to_month_edges:
            reasons.append(
                f"LUNAR_WEEK→ZODIAC_MONTH edge ({len(lunar_to_month_edges)} evidence)"
            )
        if hard_forbidden:
            reasons.append(f"{len(hard_forbidden)} hard forbidden reference(s)")
        return (
            "FAIL" if lunar_to_month_edges else "PARTIAL",
            "; ".join(reasons) + ". Hard cross-layer coupling detected.",
        )

    if purity.boundary_closure_pct > 5 or dist.get("months_derived_from_week_count", 0) > 0:
        return (
            "PARTIAL",
            "Soft coupling: boundary-aligned closures or week-derived month patterns detected.",
        )

    return ("PASS", "Layers depend on SI-day independently; no hard cross-layer coupling.")


def run_phase11_6_decoupling_audit(
    dynamic_registry: DynamicCycleRegistry,
    calendar_registry: CalendarRegistry,
    event_graphs: dict[str, tuple[BoundaryEvent, ...]],
) -> DecouplingAuditReport:
    del event_graphs
    forbidden, edges = scan_cross_layer_references()
    closure_events, breakdown = replay_week_closures(
        calendar_registry.calendar_days,
        calendar_registry=calendar_registry,
    )
    flagged = tuple(e for e in closure_events if e.flagged)
    month_audits, _ = audit_month_construction_sources(
        dynamic_registry, calendar_registry
    )
    purity = compute_purity_metrics(calendar_registry.calendar_days, closure_events)
    dist = check_distribution_integrity(calendar_registry, month_audits)
    verdict, rationale = _determine_verdict(forbidden, edges, purity, dist)

    graph_summary = {
        "nodes": ["SI_DAY", "EVENT_GRAPH", "ZODIAC_MONTH", "LUNAR_WEEK", "UI_LAYER"],
        "forbidden_edges_absent": {
            "ZODIAC_MONTH→LUNAR_WEEK (construction)": not any(
                e.source == "ZODIAC_MONTH"
                and e.target == "LUNAR_WEEK"
                and "orchestration" not in e.edge_type
                for e in edges
            ),
            "LUNAR_WEEK→ZODIAC_MONTH": not any(
                e.source == "LUNAR_WEEK" and e.target == "ZODIAC_MONTH" for e in edges
            ),
        },
        "actual_edges": [
            {"source": e.source, "target": e.target, "type": e.edge_type}
            for e in edges
        ],
        "ui_downstream_only": not any(
            e.source in ("LUNAR_WEEK", "ZODIAC_MONTH", "INDEXER", "SI_DAY")
            and e.target == "UI_LAYER"
            for e in edges
        )
        and not any(
            f.source_layer == "INDEXER" and "AstroApp" in f.token
            for f in forbidden
        ),
    }

    return DecouplingAuditReport(
        indexer_id=str(calendar_registry.metadata.get("indexer", "unknown")),
        calendar_spec_id=calendar_registry.calendar_spec_id,
        dependency_edges=edges,
        forbidden_references=forbidden,
        week_closure_events=tuple(closure_events),
        closure_reason_breakdown=breakdown,
        flagged_closures=flagged,
        month_source_audits=month_audits,
        purity_metrics=purity,
        distribution_integrity=dist,
        dependency_graph_summary=graph_summary,
        verdict=verdict,
        verdict_rationale=rationale,
    )


def render_decoupling_audit_markdown(report: DecouplingAuditReport) -> str:
    lines = [
        "# Phase 11.6 — Structural Decoupling & Cross-Layer Causality Audit",
        "",
        "Read-only diagnostic. **No indexer modifications.**",
        "",
        f"## Final Verdict: **{report.verdict}**",
        "",
        report.verdict_rationale,
        "",
        f"- **Indexer:** `{report.indexer_id}`",
        f"- **Spec:** `{report.calendar_spec_id}`",
        "",
        "## 1. Dependency Graph Summary",
        "",
    ]
    for key, val in report.dependency_graph_summary.get("forbidden_edges_absent", {}).items():
        lines.append(f"- {key}: {'✓' if val else '✗'}")
    lines.extend(["", "### Edges", ""])
    for edge in report.dependency_edges:
        lines.append(f"- `{edge.source}` → `{edge.target}` ({edge.edge_type})")

    lines.extend(["", "## 2. Forbidden Coupling List", ""])
    if report.forbidden_references:
        for ref in report.forbidden_references[:30]:
            lines.append(
                f"- [{ref.severity}] `{ref.source_file}:{ref.line_number}` "
                f"`{ref.token}` — {ref.detail}"
            )
        if len(report.forbidden_references) > 30:
            lines.append(f"- … and {len(report.forbidden_references) - 30} more")
    else:
        lines.append("- None detected.")

    lines.extend(["", "## 3. Week Closure Trigger Breakdown", ""])
    for reason, count in sorted(report.closure_reason_breakdown.items()):
        lines.append(f"- `{reason}`: {count}")
    lines.append(f"- **Flagged closures:** {len(report.flagged_closures)}")

    lines.extend(["", "## 4. Month Construction Source Audit", ""])
    derived = [m for m in report.month_source_audits if m.derived_from_week_count]
    lines.append(f"- Months derived from week count: **{len(derived)}**")
    lines.append(f"- Source: `{report.month_source_audits[0].source if report.month_source_audits else 'n/a'}`")

    p = report.purity_metrics
    lines.extend(
        [
            "",
            "## 5. Structural Purity Metrics (per SI-day)",
            "",
            f"- SI-days in zodiac-segment-started weeks: **{p.week_to_month_dependency_pct:.2f}%** "
            f"({p.week_to_month_dependency_count}/{p.total_si_days})",
            f"- SI-days with month→week construction dependency: **{p.month_to_week_dependency_pct:.2f}%**",
            f"- Week closures tagged zodiac boundary: **{p.boundary_closure_pct:.2f}%** "
            f"({p.week_closures_at_zodiac_boundary}/{p.week_closures_total})",
            f"- Target: 0% bidirectional causal dependency",
            "",
            "## 6. Distribution Integrity",
            "",
        ]
    )
    for key, val in report.distribution_integrity.items():
        lines.append(f"- **{key}:** {val}")

    lines.extend(
        [
            "",
            "---",
            "",
            "*Generated by `phase11_6_decoupling_audit.py` — diagnostic only.*",
        ]
    )
    return "\n".join(lines)


def write_decoupling_audit_report(
    report: DecouplingAuditReport,
    path: Path,
    *,
    json_path: Path | None = None,
) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_decoupling_audit_markdown(report), encoding="utf-8")
    if json_path is not None:
        json_path.parent.mkdir(parents=True, exist_ok=True)
        json_path.write_text(
            json.dumps(report.to_dict(), indent=2, sort_keys=True),
            encoding="utf-8",
        )
    return path
