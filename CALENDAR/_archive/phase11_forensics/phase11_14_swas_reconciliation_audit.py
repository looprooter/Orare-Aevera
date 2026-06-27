"""
Phase 11.14 — read-only SWAS adjacent-week reconciliation forensic audit.

Explains every remaining 6-day week after SWAS v2 without modifying calendar layers.
"""

from __future__ import annotations

import json
from collections import defaultdict
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Literal

from CALENDAR.indexer.calendar.instances import CalendarDayInstance, CalendarRegistry
from CALENDAR.swas_reconciler.lunar_week_assignment import si_day_center
from CALENDAR.projection.month_projection import build_month_projection
from CALENDAR.swas_reconciler.v2_reconciler import apply_swas_v2_reconciliation
from CALENDAR.swas_reconciler.week_builder import (
    LunarWeek,
    SwasWeekModel,
    _build_swas_v1_week_model,
)

SixDayClassification = Literal[
    "UNAVOIDABLE",
    "POLICY_REJECTION",
    "BUG_POSSIBLE",
    "PROJECTION_OR_UI_DEFECT",
]


@dataclass(frozen=True)
class TransferCandidate:
    donor_week_id: int
    recipient_week_id: int
    si_day_key: tuple[int, int]
    current_anchor_id: str
    candidate_anchor_id: str
    distance_to_current_anchor_s: float
    distance_to_candidate_anchor_s: float
    cost_s: float
    edge_index: int
    blocked_by_anchor: bool


@dataclass(frozen=True)
class LineageRecord:
    indexer_week_ids: tuple[int, ...]
    indexer_week_lengths: tuple[int, ...]
    swas_v1_week_id: int
    swas_v1_length: int
    swas_v2_week_id: int
    swas_v2_length: int
    projection_row_count: int
    projection_day_counts: tuple[int, ...]
    ui_row_count: int
    ui_occupied_counts: tuple[int, ...]
    si_day_count: int
    si_day_unique: bool
    projection_matches_swas: bool
    ui_matches_projection: bool


@dataclass(frozen=True)
class SixDayWeekAudit:
    week_id: int
    anchor_id: str
    week_length: int
    left_neighbor_week_id: int | None
    left_neighbor_length: int | None
    right_neighbor_week_id: int | None
    right_neighbor_length: int | None
    donor_exists: bool
    legal_candidate_count: int
    candidates: tuple[TransferCandidate, ...]
    best_candidate_cost_s: float | None
    transfer_attempted: bool
    transfer_log_rules: tuple[str, ...]
    classification: SixDayClassification
    classification_rationale: str
    blocked_reasons: tuple[str, ...]
    recipient_frozen_rule_d: bool
    donor_frozen_rule_d: tuple[int, ...]
    lineage: LineageRecord


@dataclass
class SwasReconciliationAuditReport:
    swas_v1_histogram: dict[int, int]
    swas_v2_histogram: dict[int, int]
    v2_transfers: tuple[dict[str, Any], ...]
    v2_passes_run: int
    remaining_six_day_weeks: tuple[SixDayWeekAudit, ...]
    count_unavoidable: int
    count_policy_rejection: int
    count_bug_possible: int
    count_projection_defect: int
    ranked_opportunities: tuple[dict[str, Any], ...]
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
    if isinstance(obj, list):
        return [_serialize(v) for v in obj]
    return obj


def _day_key(day: CalendarDayInstance) -> tuple[int, int]:
    return (day.zodiac_window_index, day.day_ordinal)


def _anchor_day_index(week: LunarWeek) -> int | None:
    for i, day in enumerate(week.si_day_members):
        if (
            day.start_mayan_atomic_s
            <= week.anchor_timestamp_mayan_atomic_s
            < day.end_mayan_atomic_s
        ):
            return i
    return None


def _is_anchor_day(week: LunarWeek, index: int) -> bool:
    anchor_idx = _anchor_day_index(week)
    return anchor_idx is not None and anchor_idx == index


def _furthest_edge_index(week: LunarWeek, *, toward: str) -> int | None:
    candidates: list[int] = []
    n = week.length
    if toward in ("left", "both") and n >= 2 and not _is_anchor_day(week, 0):
        candidates.append(0)
    if toward in ("right", "both") and n >= 2 and not _is_anchor_day(week, n - 1):
        candidates.append(n - 1)
    if not candidates:
        return None
    anchor_ts = week.anchor_timestamp_mayan_atomic_s
    return max(
        candidates,
        key=lambda i: abs(si_day_center(week.si_day_members[i]) - anchor_ts),
    )


def _transfer_cost(
    day: CalendarDayInstance,
    *,
    from_week: LunarWeek,
    to_week: LunarWeek,
) -> tuple[float, float, float]:
    center = si_day_center(day)
    dist_current = abs(center - from_week.anchor_timestamp_mayan_atomic_s)
    dist_new = abs(center - to_week.anchor_timestamp_mayan_atomic_s)
    return dist_current, dist_new, dist_new - dist_current


def _recipient_frozen_rule_d(week: LunarWeek, weeks: tuple[LunarWeek, ...]) -> bool:
    if not weeks:
        return False
    if week.week_id == weeks[0].week_id or week.week_id == weeks[-1].week_id:
        return week.length not in (6, 9)
    return False


def _donor_frozen_rule_d(donor: LunarWeek, weeks: tuple[LunarWeek, ...]) -> bool:
    return _recipient_frozen_rule_d(donor, weeks)


def _enumerate_rule_c_candidates(
    recipient: LunarWeek,
    recipient_idx: int,
    weeks: tuple[LunarWeek, ...],
) -> tuple[TransferCandidate, ...]:
    out: list[TransferCandidate] = []
    for donor_idx, side in ((recipient_idx - 1, "left"), (recipient_idx + 1, "right")):
        if donor_idx < 0 or donor_idx >= len(weeks):
            continue
        donor = weeks[donor_idx]
        if donor.length not in (9, 8):
            continue
        if len(donor.si_day_members) > 9:
            continue
        toward = "right" if side == "left" else "left"
        edge_idx = _furthest_edge_index(donor, toward=toward)
        if edge_idx is None:
            continue
        day = donor.si_day_members[edge_idx]
        dist_cur, dist_new, cost = _transfer_cost(day, from_week=donor, to_week=recipient)
        out.append(
            TransferCandidate(
                donor_week_id=donor.week_id,
                recipient_week_id=recipient.week_id,
                si_day_key=_day_key(day),
                current_anchor_id=donor.anchor_id,
                candidate_anchor_id=recipient.anchor_id,
                distance_to_current_anchor_s=dist_cur,
                distance_to_candidate_anchor_s=dist_new,
                cost_s=cost,
                edge_index=edge_idx,
                blocked_by_anchor=_is_anchor_day(donor, edge_idx),
            )
        )
    return tuple(out)


def _indexer_week_lineage(
    week: LunarWeek,
    calendar_registry: CalendarRegistry,
) -> tuple[tuple[int, ...], tuple[int, ...]]:
    by_indexer: dict[int, list[CalendarDayInstance]] = defaultdict(list)
    day_lookup = {
        _day_key(d): d
        for d in calendar_registry.calendar_days
    }
    for member in week.si_day_members:
        key = _day_key(member)
        day = day_lookup.get(key, member)
        if day.lunar_week_index >= 0:
            by_indexer[day.lunar_week_index].append(day)
    ids = tuple(sorted(by_indexer.keys()))
    lengths = tuple(len(by_indexer[i]) for i in ids)
    return ids, lengths


@dataclass
class _PanelLineageCache:
    projection_rows_by_week: dict[int, tuple[int, ...]]
    ui_occupied_by_week: dict[int, tuple[int, ...]]
    projected_day_keys_by_week: dict[int, set[tuple[int, int]]]
    grid_day_keys_by_week: dict[int, set[tuple[int, int]]]


def _build_panel_lineage_cache(
    calendar_registry: CalendarRegistry,
    event_graphs: dict[str, tuple[Any, ...]],
    *,
    zodiac_indices: set[int],
    swas_model: SwasWeekModel,
) -> dict[int, _PanelLineageCache]:
    from CALENDAR_UI_GRID_ADAPTER import build_fixed_month_grid

    cache: dict[int, _PanelLineageCache] = {}
    for zw in sorted(zodiac_indices):
        proj = build_month_projection(
            calendar_registry,
            zw,
            event_graphs,
            swas_model=swas_model,
            apply_ecl=False,
        )
        proj_by_week: dict[int, tuple[int, ...]] = {}
        proj_keys_by_week: dict[int, set[tuple[int, int]]] = defaultdict(set)
        grouped: dict[int, list[int]] = defaultdict(list)
        for row in proj.rows:
            grouped[row.lunar_week_index].append(len(row.days))
            for day in row.days:
                proj_keys_by_week[row.lunar_week_index].add(_day_key(day))
        for wid, counts in grouped.items():
            proj_by_week[wid] = tuple(counts)

        grid = build_fixed_month_grid(proj)
        ui_by_week: dict[int, tuple[int, ...]] = {}
        grid_keys_by_week: dict[int, set[tuple[int, int]]] = defaultdict(set)
        ui_grouped: dict[int, list[int]] = defaultdict(list)
        for row in grid.rows:
            ui_grouped[row.lunar_week_index].append(
                sum(1 for slot in row.slots if slot is not None)
            )
            for slot in row.slots:
                if slot is not None:
                    grid_keys_by_week[row.lunar_week_index].add(_day_key(slot))
        for wid, counts in ui_grouped.items():
            ui_by_week[wid] = tuple(counts)

        cache[zw] = _PanelLineageCache(
            projection_rows_by_week=dict(proj_by_week),
            ui_occupied_by_week=dict(ui_by_week),
            projected_day_keys_by_week=dict(proj_keys_by_week),
            grid_day_keys_by_week=dict(grid_keys_by_week),
        )
    return cache


def _lineage_from_cache(
    week: LunarWeek,
    cache: dict[int, _PanelLineageCache],
    *,
    zodiac_windows: set[int],
) -> tuple[int, tuple[int, ...], int, tuple[int, ...], bool, bool]:
    if not week.si_day_members:
        return 0, (), 0, (), True, True

    week_keys = {_day_key(d) for d in week.si_day_members}
    proj_keys: set[tuple[int, int]] = set()
    grid_keys: set[tuple[int, int]] = set()
    proj_counts_all: list[int] = []
    ui_counts_all: list[int] = []

    for zw in sorted(zodiac_windows):
        entry = cache.get(zw)
        if entry is None:
            continue
        proj_counts = entry.projection_rows_by_week.get(week.week_id, ())
        ui_counts = entry.ui_occupied_by_week.get(week.week_id, ())
        if proj_counts:
            proj_counts_all.extend(proj_counts)
        if ui_counts:
            ui_counts_all.extend(ui_counts)
        proj_keys |= entry.projected_day_keys_by_week.get(week.week_id, set())
        grid_keys |= entry.grid_day_keys_by_week.get(week.week_id, set())

    proj_match = proj_keys == week_keys
    ui_match = grid_keys == week_keys
    return (
        len(proj_counts_all),
        tuple(proj_counts_all),
        len(ui_counts_all),
        tuple(ui_counts_all),
        proj_match,
        ui_match,
    )


def _classify_six_day_week(
    *,
    week: LunarWeek,
    weeks: tuple[LunarWeek, ...],
    week_idx: int,
    candidates: tuple[TransferCandidate, ...],
    donor_exists: bool,
    transfer_attempted: bool,
    transfer_rules: tuple[str, ...],
    lineage: LineageRecord,
    blocked_reasons: tuple[str, ...],
    recipient_frozen: bool,
    donor_frozen_ids: tuple[int, ...],
) -> tuple[SixDayClassification, str]:
    if not lineage.si_day_unique:
        return (
            "PROJECTION_OR_UI_DEFECT",
            "Duplicate SI-day keys detected in SWAS v2 week membership.",
        )
    if lineage.si_day_count != week.length:
        return (
            "PROJECTION_OR_UI_DEFECT",
            f"SI-day count {lineage.si_day_count} != week length {week.length}.",
        )
    if not lineage.projection_matches_swas:
        return (
            "PROJECTION_OR_UI_DEFECT",
            "Month projection day count does not match SWAS v2 week length.",
        )
    if not lineage.ui_matches_projection:
        return (
            "PROJECTION_OR_UI_DEFECT",
            "UI occupied cell count does not match month projection.",
        )

    active_candidates = tuple(c for c in candidates if not c.blocked_by_anchor)

    if recipient_frozen:
        return (
            "POLICY_REJECTION",
            "Rule D freezes this edge week (length outside 6/9 reconcilable band).",
        )
    if donor_frozen_ids:
        return (
            "POLICY_REJECTION",
            f"Adjacent donor week(s) {donor_frozen_ids} frozen by Rule D edge policy.",
        )

    if not donor_exists:
        return (
            "UNAVOIDABLE",
            "No adjacent 8- or 9-day donor exists (only 6/7 neighbors or missing neighbor).",
        )

    if not active_candidates:
        if candidates:
            return (
                "UNAVOIDABLE",
                "Donor exists but only anchor SI-day sits on transferable edge — blocked.",
            )
        return (
            "UNAVOIDABLE",
            "Donor length eligible but no transferable boundary day (edge/anchor constraint).",
        )

    if active_candidates:
        return (
            "BUG_POSSIBLE",
            "Legal Rule C donor and transferable boundary day still exist at SWAS v2 "
            "final state — reconciler did not apply further transfer.",
        )

    return ("UNAVOIDABLE", "No reconcilable configuration under current SWAS v2 rules.")


def run_phase11_14_swas_reconciliation_audit(
    calendar_registry: CalendarRegistry,
    event_graphs: dict[str, tuple[Any, ...]],
) -> SwasReconciliationAuditReport:
    """Forensic audit of remaining 6-day weeks after SWAS v2 (read-only)."""
    v1 = _build_swas_v1_week_model(calendar_registry.calendar_days, event_graphs)
    v2, v2_result = apply_swas_v2_reconciliation(v1)

    v1_by_id = {w.week_id: w for w in v1.weeks}
    v2_weeks = v2.weeks
    v2_by_id = {w.week_id: w for w in v2_weeks}
    id_to_idx = {w.week_id: i for i, w in enumerate(v2_weeks)}

    transfers_by_recipient: dict[int, list[str]] = defaultdict(list)
    for t in v2_result.transfers:
        if t.rule == "C":
            transfers_by_recipient[t.target_week_id].append(
                f"rule_{t.rule}_from_{t.source_week_id}_cost_{t.cost:.2f}"
            )

    six_day_weeks = [w for w in v2_weeks if w.length == 6]
    zodiac_indices: set[int] = set()
    week_zodiac_windows: dict[int, set[int]] = {}
    for week in six_day_weeks:
        windows = {d.zodiac_window_index for d in week.si_day_members}
        week_zodiac_windows[week.week_id] = windows
        zodiac_indices |= windows
    panel_cache = _build_panel_lineage_cache(
        calendar_registry,
        event_graphs,
        zodiac_indices=zodiac_indices,
        swas_model=v2,
    )

    six_day_records: list[SixDayWeekAudit] = []
    opportunities: list[dict[str, Any]] = []

    for week in six_day_weeks:
        idx = id_to_idx[week.week_id]
        left = v2_weeks[idx - 1] if idx > 0 else None
        right = v2_weeks[idx + 1] if idx + 1 < len(v2_weeks) else None

        candidates = _enumerate_rule_c_candidates(week, idx, v2_weeks)
        active = [c for c in candidates if not c.blocked_by_anchor]
        donor_exists = any(
            n is not None and n.length in (8, 9) and len(n.si_day_members) <= 9
            for n in (left, right)
        )

        blocked: list[str] = []
        if left is None:
            blocked.append("missing_left_neighbor")
        elif left.length not in (8, 9):
            blocked.append(f"left_neighbor_length_{left.length}_ineligible")
        if right is None:
            blocked.append("missing_right_neighbor")
        elif right.length not in (8, 9):
            blocked.append(f"right_neighbor_length_{right.length}_ineligible")
        if len(week.si_day_members) > 9:
            blocked.append("week_unresolvable_gt9")

        recipient_frozen = _recipient_frozen_rule_d(week, v2_weeks)
        donor_frozen: list[int] = []
        for neighbor in (left, right):
            if neighbor is not None and _donor_frozen_rule_d(neighbor, v2_weeks):
                donor_frozen.append(neighbor.week_id)

        indexer_ids, indexer_lens = _indexer_week_lineage(week, calendar_registry)
        proj_rows, proj_counts, ui_rows, ui_counts, proj_match, ui_match = _lineage_from_cache(
            week,
            panel_cache,
            zodiac_windows=week_zodiac_windows[week.week_id],
        )

        keys = [_day_key(d) for d in week.si_day_members]
        si_unique = len(keys) == len(set(keys))

        v1_week = v1_by_id.get(week.week_id) or next(
            (w for w in v1.weeks if w.anchor_id == week.anchor_id), None
        )
        lineage = LineageRecord(
            indexer_week_ids=indexer_ids,
            indexer_week_lengths=indexer_lens,
            swas_v1_week_id=week.week_id,
            swas_v1_length=v1_week.length if v1_week else -1,
            swas_v2_week_id=week.week_id,
            swas_v2_length=week.length,
            projection_row_count=proj_rows,
            projection_day_counts=proj_counts,
            ui_row_count=ui_rows,
            ui_occupied_counts=ui_counts,
            si_day_count=len(keys),
            si_day_unique=si_unique,
            projection_matches_swas=proj_match,
            ui_matches_projection=ui_match,
        )

        logged = tuple(transfers_by_recipient.get(week.week_id, ()))
        transfer_attempted = bool(logged)

        classification, rationale = _classify_six_day_week(
            week=week,
            weeks=v2_weeks,
            week_idx=idx,
            candidates=candidates,
            donor_exists=donor_exists,
            transfer_attempted=transfer_attempted,
            transfer_rules=logged,
            lineage=lineage,
            blocked_reasons=tuple(blocked),
            recipient_frozen=recipient_frozen,
            donor_frozen_ids=tuple(donor_frozen),
        )

        best_cost = min((c.cost_s for c in active), default=None)
        if active and best_cost is not None:
            opportunities.append(
                {
                    "week_id": week.week_id,
                    "anchor_id": week.anchor_id,
                    "best_candidate_cost_s": best_cost,
                    "donor_week_id": min(active, key=lambda c: c.cost_s).donor_week_id,
                }
            )

        six_day_records.append(
            SixDayWeekAudit(
                week_id=week.week_id,
                anchor_id=week.anchor_id,
                week_length=week.length,
                left_neighbor_week_id=left.week_id if left else None,
                left_neighbor_length=left.length if left else None,
                right_neighbor_week_id=right.week_id if right else None,
                right_neighbor_length=right.length if right else None,
                donor_exists=donor_exists,
                legal_candidate_count=len(active),
                candidates=candidates,
                best_candidate_cost_s=best_cost,
                transfer_attempted=transfer_attempted,
                transfer_log_rules=logged,
                classification=classification,
                classification_rationale=rationale,
                blocked_reasons=tuple(blocked),
                recipient_frozen_rule_d=recipient_frozen,
                donor_frozen_rule_d=tuple(donor_frozen),
                lineage=lineage,
            )
        )

    ranked = tuple(
        sorted(opportunities, key=lambda o: o["best_candidate_cost_s"])
    )

    counts = defaultdict(int)
    for rec in six_day_records:
        counts[rec.classification] += 1

    v1_six = v1.diagnostics.week_length_histogram.get(6, 0)
    v2_six = v2.diagnostics.week_length_histogram.get(6, 0)

    verdict = {
        "key_question": "Why do 6-day weeks remain after SWAS v2 reconciliation?",
        "swas_v1_six_day_count": v1_six,
        "swas_v2_six_day_count": v2_six,
        "six_day_weeks_reconciled": v1_six - v2_six,
        "remaining_six_day_weeks": len(six_day_records),
        "count_unavoidable": counts["UNAVOIDABLE"],
        "count_policy_rejection": counts["POLICY_REJECTION"],
        "count_bug_possible": counts["BUG_POSSIBLE"],
        "count_projection_defect": counts["PROJECTION_OR_UI_DEFECT"],
        "all_weeks_classified": len(six_day_records) == sum(counts.values()),
        "additional_swas_logic_required": counts["BUG_POSSIBLE"] > 0,
        "summary": (
            f"{counts['UNAVOIDABLE']} unavoidable under Rule C donor policy, "
            f"{counts['POLICY_REJECTION']} policy-blocked, "
            f"{counts['BUG_POSSIBLE']} with legal donors at final state, "
            f"{counts['PROJECTION_OR_UI_DEFECT']} projection/UI defects."
        ),
    }

    return SwasReconciliationAuditReport(
        swas_v1_histogram=dict(v1.diagnostics.week_length_histogram),
        swas_v2_histogram=dict(v2.diagnostics.week_length_histogram),
        v2_transfers=tuple(
            {
                "rule": t.rule,
                "source_week_id": t.source_week_id,
                "target_week_id": t.target_week_id,
                "si_day_key": list(t.si_day_key),
                "cost": t.cost,
            }
            for t in v2_result.transfers
        ),
        v2_passes_run=v2_result.passes_run,
        remaining_six_day_weeks=tuple(six_day_records),
        count_unavoidable=counts["UNAVOIDABLE"],
        count_policy_rejection=counts["POLICY_REJECTION"],
        count_bug_possible=counts["BUG_POSSIBLE"],
        count_projection_defect=counts["PROJECTION_OR_UI_DEFECT"],
        ranked_opportunities=ranked,
        verdict=verdict,
    )


def render_swas_reconciliation_audit_markdown(report: SwasReconciliationAuditReport) -> str:
    lines: list[str] = [
        "# Phase 11.14 — SWAS Adjacent Week Reconciliation Audit",
        "",
        "Read-only forensic diagnostic. No calendar behavior was modified.",
        "",
        "## Background",
        "",
        f"- **SWAS v1 histogram:** `{report.swas_v1_histogram}`",
        f"- **SWAS v2 histogram:** `{report.swas_v2_histogram}`",
        f"- **SWAS v2 passes:** {report.v2_passes_run}",
        f"- **SWAS v2 transfers:** {len(report.v2_transfers)}",
        "",
        "## Summary (Q8)",
        "",
        f"| Classification | Count |",
        f"|---|---:|",
        f"| UNAVOIDABLE | {report.count_unavoidable} |",
        f"| POLICY_REJECTION | {report.count_policy_rejection} |",
        f"| BUG_POSSIBLE | {report.count_bug_possible} |",
        f"| PROJECTION_OR_UI_DEFECT | {report.count_projection_defect} |",
        f"| **Total remaining 6-day** | **{len(report.remaining_six_day_weeks)}** |",
        "",
        "## Verdict",
        "",
    ]
    v = report.verdict
    lines.append(f"**Question:** {v['key_question']}")
    lines.append("")
    lines.append(f"- Reconciled by SWAS v2: **{v['six_day_weeks_reconciled']}** (46→43)")
    lines.append(f"- Remaining 6-day weeks: **{v['remaining_six_day_weeks']}**")
    lines.append(f"- Additional SWAS logic may be required: **{v['additional_swas_logic_required']}**")
    lines.append("")
    lines.append(f"*{v['summary']}*")
    lines.extend(["", "## Ranked Reconciliation Opportunities (Q9)", ""])
    if report.ranked_opportunities:
        lines.append("| Week | Anchor | Donor | Best cost (s) |")
        lines.append("|---:|---|---:|---:|")
        for opp in report.ranked_opportunities[:25]:
            lines.append(
                f"| {opp['week_id']} | `{opp['anchor_id'][:40]}…` | "
                f"{opp['donor_week_id']} | {opp['best_candidate_cost_s']:.2f} |"
            )
        if len(report.ranked_opportunities) > 25:
            lines.append(f"\n*({len(report.ranked_opportunities) - 25} more in JSON)*")
    else:
        lines.append("*No legal donors remain at final SWAS v2 state.*")

    lines.extend(["", "## Remaining 6-Day Weeks (Q1–Q7)", ""])
    for rec in report.remaining_six_day_weeks:
        lines.append(f"### Week {rec.week_id} — `{rec.classification}`")
        lines.append("")
        lines.append(
            f"- **Anchor:** `{rec.anchor_id}`  "
            f"**Neighbors:** L={rec.left_neighbor_length} (id {rec.left_neighbor_week_id}) "
            f"R={rec.right_neighbor_length} (id {rec.right_neighbor_week_id})"
        )
        lines.append(f"- **donor_exists:** {rec.donor_exists}")
        lines.append(f"- **legal_candidates:** {rec.legal_candidate_count}")
        lines.append(f"- **transfer_attempted:** {rec.transfer_attempted}")
        lines.append(f"- **Rationale:** {rec.classification_rationale}")
        if rec.blocked_reasons:
            lines.append(f"- **Blocked:** {', '.join(rec.blocked_reasons)}")
        if rec.best_candidate_cost_s is not None:
            lines.append(f"- **best_candidate_cost_s:** {rec.best_candidate_cost_s:.2f}")
        lin = rec.lineage
        lines.append(
            f"- **Lineage:** indexer weeks {lin.indexer_week_ids} "
            f"(lengths {lin.indexer_week_lengths}), "
            f"SWAS v1/v2 len {lin.swas_v1_length}/{lin.swas_v2_length}, "
            f"projection rows {lin.projection_row_count} counts {lin.projection_day_counts}, "
            f"UI rows {lin.ui_row_count} occupied {lin.ui_occupied_counts}"
        )
        lines.append("")

    lines.extend(["---", "", "*Generated by `phase11_14_swas_reconciliation_audit.py` — diagnostic only.*"])
    return "\n".join(lines)


def write_swas_reconciliation_audit_report(
    report: SwasReconciliationAuditReport,
    path: Path,
    *,
    json_path: Path | None = None,
) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_swas_reconciliation_audit_markdown(report), encoding="utf-8")
    if json_path is not None:
        json_path.parent.mkdir(parents=True, exist_ok=True)
        json_path.write_text(
            json.dumps(report.to_dict(), indent=2, sort_keys=True),
            encoding="utf-8",
        )
    return path
