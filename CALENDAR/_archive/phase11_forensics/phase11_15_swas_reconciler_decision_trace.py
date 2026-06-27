"""
Phase 11.15 — read-only SWAS v2 Rule C reconciler decision trace.

Replays the reconciler pass-by-pass to explain why each remaining 6-day week
was not reconciled. Diagnostic only — no transfers, no mutation.
"""

from __future__ import annotations

import json
from collections import defaultdict
from copy import deepcopy
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from CALENDAR.indexer.calendar.instances import CalendarDayInstance, CalendarRegistry
from CALENDAR.swas_reconciler.lunar_week_assignment import si_day_center
from CALENDAR.swas_reconciler.v2_reconciler import (
    MAX_PASSES,
    SWASV2Reconciler,
    _MutableWeek,
    _day_key,
    _frozen_by_rule_d,
    _length_priority,
    apply_swas_v2_reconciliation,
)
from CALENDAR.swas_reconciler.week_builder import (
    _build_swas_v1_week_model,
)


@dataclass(frozen=True)
class PassRuleCEvent:
    pass_num: int
    evaluated: bool
    rule_c_discovered: bool
    candidates_evaluated: bool
    candidate_count: int
    best_donor_week_id: int | None
    best_si_day_key: tuple[int, int] | None
    best_cost_s: float | None
    selected: bool
    transfer_executed: bool
    rejection_reason: str | None
    rule_c_slot_winner_week_id: int | None


@dataclass(frozen=True)
class WeekDecisionTrace:
    week_id: int
    anchor_id: str
    passes_seen: tuple[int, ...]
    pass_events: tuple[PassRuleCEvent, ...]
    candidate_count_final: int
    best_candidate_donor_week_id: int | None
    best_candidate_cost_s: float | None
    selected_ever: bool
    transfer_executed_ever: bool
    final_rejection_reason: str
    skip_reasons: tuple[str, ...]


@dataclass
class ReconcilerDecisionTraceReport:
    actual_v2_passes_run: int
    actual_v2_transfers: tuple[dict[str, Any], ...]
    replay_passes_run: int
    replay_transfers: tuple[dict[str, Any], ...]
    remaining_six_day_week_ids: tuple[int, ...]
    decision_traces: tuple[WeekDecisionTrace, ...]
    remaining_rule_c_transfers_after_convergence: int
    current_histogram: dict[int, int]
    greedy_projected_histogram: dict[int, int]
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


def _clone_weeks(v1_weeks) -> list[_MutableWeek]:
    ordered = sorted(v1_weeks, key=lambda w: w.start_timestamp)
    weeks = [
        _MutableWeek(
            week_id=w.week_id,
            anchor_id=w.anchor_id,
            anchor_boundary_id=w.anchor_boundary_id,
            anchor_timestamp_mayan_atomic_s=w.anchor_timestamp_mayan_atomic_s,
            days=[d for d in w.si_day_members],
            unresolvable=len(w.si_day_members) > 9,
        )
        for w in ordered
    ]
    if weeks:
        weeks[0].horizon_edge = "start"
        weeks[-1].horizon_edge = "end"
    return weeks


def _transfer_cost(day: CalendarDayInstance, *, from_week: _MutableWeek, to_week: _MutableWeek) -> float:
    center = si_day_center(day)
    dist_current = abs(center - from_week.anchor_timestamp_mayan_atomic_s)
    dist_new = abs(center - to_week.anchor_timestamp_mayan_atomic_s)
    return dist_new - dist_current


def _furthest_edge_index(week: _MutableWeek, *, toward: str) -> int | None:
    candidates: list[int] = []
    if toward in ("left", "both") and week.length >= 2 and not week.is_anchor_day(0):
        candidates.append(0)
    if toward in ("right", "both") and week.length >= 2 and not week.is_anchor_day(week.length - 1):
        candidates.append(week.length - 1)
    if not candidates:
        return None
    anchor_ts = week.anchor_timestamp_mayan_atomic_s
    return max(candidates, key=lambda i: abs(si_day_center(week.days[i]) - anchor_ts))


def _insert_chronologically(week: _MutableWeek, day: CalendarDayInstance) -> None:
    ts = day.start_mayan_atomic_s
    insert_at = 0
    for idx, existing in enumerate(week.days):
        if existing.start_mayan_atomic_s > ts:
            break
        insert_at = idx + 1
    week.days.insert(insert_at, day)


def _peek_move_day(
    donor: _MutableWeek,
    recipient: _MutableWeek,
    day_index: int,
) -> tuple[bool, str | None]:
    if donor.unresolvable or recipient.unresolvable:
        return False, "donor_or_recipient_unresolvable"
    if _frozen_by_rule_d(donor) or _frozen_by_rule_d(recipient):
        return False, "rule_d_frozen"
    if donor.is_anchor_day(day_index):
        return False, "anchor_day_not_transferable"
    return True, None


def _execute_move_day(
    donor: _MutableWeek,
    recipient: _MutableWeek,
    day_index: int,
) -> tuple[bool, float | None, tuple[int, int] | None, str | None]:
    ok, reason = _peek_move_day(donor, recipient, day_index)
    if not ok:
        return False, None, None, reason
    day = donor.days.pop(day_index)
    key = _day_key(day)
    cost = _transfer_cost(day, from_week=donor, to_week=recipient)
    _insert_chronologically(recipient, day)
    return True, cost, key, None


def _collect_rule_c_options(
    weeks: list[_MutableWeek],
    recipient_idx: int,
) -> list[tuple[tuple[int, int], float, int, int, int]]:
    recipient = weeks[recipient_idx]
    options: list[tuple[tuple[int, int], float, int, int, int]] = []
    for donor_idx, side in ((recipient_idx - 1, "left"), (recipient_idx + 1, "right")):
        if donor_idx < 0 or donor_idx >= len(weeks):
            continue
        donor = weeks[donor_idx]
        if donor.unresolvable or _frozen_by_rule_d(donor):
            continue
        if donor.length not in (9, 8):
            continue
        toward = "right" if side == "left" else "left"
        idx = _furthest_edge_index(donor, toward=toward)
        if idx is None:
            continue
        cost = _transfer_cost(donor.days[idx], from_week=donor, to_week=recipient)
        pri = _length_priority(donor.length, (9, 8))
        options.append((pri, cost, donor_idx, recipient_idx, idx))
    options.sort(key=lambda item: (item[0], item[1], item[2]))
    return options


def _apply_rule_b_trace(weeks: list[_MutableWeek]) -> tuple[bool, dict[str, Any] | None]:
    for i, donor in enumerate(weeks):
        if donor.unresolvable or _frozen_by_rule_d(donor) or donor.length != 9:
            continue
        options: list[tuple[tuple[int, int], float, int, int, int]] = []
        for target_idx, side in ((i - 1, "left"), (i + 1, "right")):
            if target_idx < 0 or target_idx >= len(weeks):
                continue
            target = weeks[target_idx]
            if target.unresolvable or _frozen_by_rule_d(target):
                continue
            if target.length not in (6, 7):
                continue
            toward = "left" if side == "left" else "right"
            idx = _furthest_edge_index(donor, toward=toward)
            if idx is None:
                continue
            cost = _transfer_cost(donor.days[idx], from_week=donor, to_week=target)
            pri = _length_priority(target.length, (6, 7))
            options.append((pri, cost, i, target_idx, idx))
        if not options:
            continue
        options.sort(key=lambda item: (item[0], item[1], item[2]))
        _, cost, donor_idx, target_idx, day_idx = options[0]
        ok, _, key, block = _execute_move_day(weeks[donor_idx], weeks[target_idx], day_idx)
        if ok:
            return True, {
                "rule": "B",
                "source_week_id": weeks[donor_idx].week_id,
                "target_week_id": weeks[target_idx].week_id,
                "si_day_key": list(key) if key else None,
                "cost": cost,
            }
        if block:
            continue
    return False, None


def _record_rule_c_event(
    events: dict[int, PassRuleCEvent],
    target_week_ids: set[int],
    week_id: int,
    event: PassRuleCEvent,
) -> None:
    if week_id in target_week_ids:
        events[week_id] = event


def _apply_rule_c_trace(
    weeks: list[_MutableWeek],
    *,
    pass_num: int,
    target_week_ids: set[int],
) -> tuple[bool, dict[str, Any] | None, dict[int, PassRuleCEvent]]:
    """Mirror production Rule C on all weeks; record events for target week ids only."""
    events: dict[int, PassRuleCEvent] = {}
    slot_winner_week_id: int | None = None

    for i, recipient in enumerate(weeks):
        week_id = recipient.week_id
        is_target = week_id in target_week_ids

        if recipient.unresolvable or _frozen_by_rule_d(recipient) or recipient.length != 6:
            if is_target:
                if recipient.unresolvable:
                    reason = "recipient_unresolvable"
                elif _frozen_by_rule_d(recipient):
                    reason = "recipient_frozen_rule_d"
                else:
                    reason = "not_six_day_at_evaluation"
                _record_rule_c_event(
                    events,
                    target_week_ids,
                    week_id,
                    PassRuleCEvent(
                        pass_num=pass_num,
                        evaluated=True,
                        rule_c_discovered=recipient.length == 6,
                        candidates_evaluated=False,
                        candidate_count=0,
                        best_donor_week_id=None,
                        best_si_day_key=None,
                        best_cost_s=None,
                        selected=False,
                        transfer_executed=False,
                        rejection_reason=reason,
                        rule_c_slot_winner_week_id=slot_winner_week_id,
                    ),
                )
            continue

        options = _collect_rule_c_options(weeks, i)
        if not options:
            if is_target:
                _record_rule_c_event(
                    events,
                    target_week_ids,
                    week_id,
                    PassRuleCEvent(
                        pass_num=pass_num,
                        evaluated=True,
                        rule_c_discovered=True,
                        candidates_evaluated=True,
                        candidate_count=0,
                        best_donor_week_id=None,
                        best_si_day_key=None,
                        best_cost_s=None,
                        selected=False,
                        transfer_executed=False,
                        rejection_reason="no_valid_candidates",
                        rule_c_slot_winner_week_id=slot_winner_week_id,
                    ),
                )
            continue

        _, best_cost, donor_idx, _, day_idx = options[0]
        donor = weeks[donor_idx]
        day_key = _day_key(donor.days[day_idx])

        ok, cost, moved_key, block = _execute_move_day(donor, recipient, day_idx)
        if ok:
            slot_winner_week_id = week_id
            if is_target:
                _record_rule_c_event(
                    events,
                    target_week_ids,
                    week_id,
                    PassRuleCEvent(
                        pass_num=pass_num,
                        evaluated=True,
                        rule_c_discovered=True,
                        candidates_evaluated=True,
                        candidate_count=len(options),
                        best_donor_week_id=donor.week_id,
                        best_si_day_key=moved_key,
                        best_cost_s=cost,
                        selected=True,
                        transfer_executed=True,
                        rejection_reason=None,
                        rule_c_slot_winner_week_id=week_id,
                    ),
                )
            for j in range(i + 1, len(weeks)):
                later = weeks[j]
                if later.week_id not in target_week_ids or later.week_id in events:
                    continue
                if later.unresolvable or _frozen_by_rule_d(later) or later.length != 6:
                    continue
                later_opts = _collect_rule_c_options(weeks, j)
                if not later_opts:
                    continue
                _, later_cost, later_donor_idx, _, later_day_idx = later_opts[0]
                later_donor = weeks[later_donor_idx]
                later_key = _day_key(later_donor.days[later_day_idx])
                _record_rule_c_event(
                    events,
                    target_week_ids,
                    later.week_id,
                    PassRuleCEvent(
                        pass_num=pass_num,
                        evaluated=False,
                        rule_c_discovered=True,
                        candidates_evaluated=True,
                        candidate_count=len(later_opts),
                        best_donor_week_id=later_donor.week_id,
                        best_si_day_key=later_key,
                        best_cost_s=later_cost,
                        selected=False,
                        transfer_executed=False,
                        rejection_reason=f"not_visited:earlier_week_consumed_rule_c_slot:week_{week_id}",
                        rule_c_slot_winner_week_id=week_id,
                    ),
                )
            return True, {
                "rule": "C",
                "source_week_id": donor.week_id,
                "target_week_id": recipient.week_id,
                "si_day_key": list(moved_key) if moved_key else None,
                "cost": cost,
            }, events

        if is_target:
            _record_rule_c_event(
                events,
                target_week_ids,
                week_id,
                PassRuleCEvent(
                    pass_num=pass_num,
                    evaluated=True,
                    rule_c_discovered=True,
                    candidates_evaluated=True,
                    candidate_count=len(options),
                    best_donor_week_id=donor.week_id,
                    best_si_day_key=day_key,
                    best_cost_s=best_cost,
                    selected=True,
                    transfer_executed=False,
                    rejection_reason=f"move_day_blocked:{block}",
                    rule_c_slot_winner_week_id=slot_winner_week_id,
                ),
            )

    return False, None, events


def _histogram(weeks: list[_MutableWeek]) -> dict[int, int]:
    hist: dict[int, int] = defaultdict(int)
    for w in weeks:
        hist[w.length] += 1
    return dict(sorted(hist.items()))


def _count_greedy_rule_c(weeks: list[_MutableWeek]) -> int:
    count = 0
    while True:
        changed = False
        for i, recipient in enumerate(weeks):
            if recipient.unresolvable or _frozen_by_rule_d(recipient) or recipient.length != 6:
                continue
            options = _collect_rule_c_options(weeks, i)
            if not options:
                continue
            _, _, donor_idx, _, day_idx = options[0]
            ok, _, _, _ = _execute_move_day(weeks[donor_idx], recipient, day_idx)
            if ok:
                changed = True
                count += 1
                break
        if not changed:
            break
    return count


def _simulate_greedy_histogram(weeks: list[_MutableWeek]) -> dict[int, int]:
    sim = deepcopy(weeks)
    while True:
        changed = False
        for i, recipient in enumerate(sim):
            if recipient.unresolvable or _frozen_by_rule_d(recipient) or recipient.length != 6:
                continue
            options = _collect_rule_c_options(sim, i)
            if not options:
                continue
            _, _, donor_idx, _, day_idx = options[0]
            ok, _, _, _ = _execute_move_day(sim[donor_idx], recipient, day_idx)
            if ok:
                changed = True
                break
        if not changed:
            break
    return _histogram(sim)


def _aggregate_trace(
    week_id: int,
    anchor_id: str,
    pass_events: list[PassRuleCEvent],
    *,
    final_options: list,
    best_donor_week_id: int | None,
    best_cost: float | None,
    convergence_pass: int | None,
    passes_run: int,
) -> WeekDecisionTrace:
    seen = tuple(sorted({e.pass_num for e in pass_events}))
    selected_ever = any(e.selected for e in pass_events)
    executed_ever = any(e.transfer_executed for e in pass_events)
    skip_reasons = tuple(
        e.rejection_reason
        for e in pass_events
        if e.rejection_reason and not e.transfer_executed
    )

    if executed_ever:
        final_reason = "transfer_executed_in_replay"
    elif not pass_events:
        if final_options and passes_run < MAX_PASSES:
            final_reason = "reconciler_terminated_before_evaluation"
        elif final_options:
            final_reason = f"global_pass_limit_{MAX_PASSES}_reached"
        else:
            final_reason = "never_evaluated"
    elif not seen:
        final_reason = "never_reached_in_rule_c_iteration"
    else:
        last = pass_events[-1]
        slot_reasons = [
            e.rejection_reason
            for e in pass_events
            if e.rejection_reason and "earlier_week_consumed_rule_c_slot" in e.rejection_reason
        ]
        not_visited = [
            e.rejection_reason
            for e in pass_events
            if e.rejection_reason and e.rejection_reason.startswith("not_visited:")
        ]
        if executed_ever is False and final_options:
            if not_visited:
                final_reason = not_visited[-1]
            elif slot_reasons:
                final_reason = slot_reasons[-1]
            elif passes_run >= MAX_PASSES and last.pass_num == passes_run:
                final_reason = (
                    f"global_pass_limit_{MAX_PASSES}_reached_with_valid_candidates_remaining"
                )
            elif convergence_pass is not None and last.pass_num == convergence_pass:
                final_reason = "convergence_exit_with_valid_candidates_remaining"
            else:
                final_reason = "valid_candidates_remain_first_fit_ordering_never_selected"
        elif final_options:
            final_reason = last.rejection_reason or "valid_candidates_at_final_state"
        else:
            final_reason = last.rejection_reason or "no_valid_candidates_at_final_state"

    return WeekDecisionTrace(
        week_id=week_id,
        anchor_id=anchor_id,
        passes_seen=seen,
        pass_events=tuple(pass_events),
        candidate_count_final=len(final_options),
        best_candidate_donor_week_id=best_donor_week_id,
        best_candidate_cost_s=best_cost,
        selected_ever=selected_ever,
        transfer_executed_ever=executed_ever,
        final_rejection_reason=final_reason,
        skip_reasons=skip_reasons,
    )


def replay_reconciler_decision_trace(
    v1_weeks,
    assignments: dict,
    *,
    target_week_ids: set[int],
) -> tuple[int, list[dict[str, Any]], dict[int, list[PassRuleCEvent]], list[_MutableWeek]]:
    weeks = _clone_weeks(v1_weeks)
    transfers: list[dict[str, Any]] = []
    all_events: dict[int, list[PassRuleCEvent]] = defaultdict(list)
    passes_run = 0
    convergence_pass: int | None = None

    for pass_num in range(1, MAX_PASSES + 1):
        b_changed, b_xfer = _apply_rule_b_trace(weeks)
        if b_xfer:
            transfers.append(b_xfer)

        c_changed, c_xfer, pass_events = _apply_rule_c_trace(
            weeks,
            pass_num=pass_num,
            target_week_ids=target_week_ids,
        )
        for wid, evt in pass_events.items():
            all_events[wid].append(evt)
        if c_xfer:
            transfers.append(c_xfer)

        passes_run = pass_num
        if not b_changed and not c_changed:
            convergence_pass = pass_num
            break

    return passes_run, transfers, dict(all_events), weeks


def run_phase11_15_reconciler_decision_trace(
    calendar_registry: CalendarRegistry,
    event_graphs: dict[str, tuple[Any, ...]],
) -> ReconcilerDecisionTraceReport:
    """Read-only Rule C decision trace for remaining 6-day weeks."""
    v1 = _build_swas_v1_week_model(calendar_registry.calendar_days, event_graphs)
    v2, actual = apply_swas_v2_reconciliation(v1)

    remaining_ids = {w.week_id for w in v2.weeks if w.length == 6}
    anchor_by_id = {w.week_id: w.anchor_id for w in v2.weeks if w.length == 6}

    replay_passes, replay_transfers, events_by_week, replay_final = replay_reconciler_decision_trace(
        v1.weeks,
        v1.assignments,
        target_week_ids=remaining_ids,
    )

    final_clone = _clone_weeks(v2.weeks)
    for i, w in enumerate(final_clone):
        if i == 0:
            w.horizon_edge = "start"
        elif i == len(final_clone) - 1:
            w.horizon_edge = "end"

    remaining_transfers = _count_greedy_rule_c(deepcopy(final_clone))
    greedy_hist = _simulate_greedy_histogram(final_clone)
    current_hist = dict(v2.diagnostics.week_length_histogram)

    traces: list[WeekDecisionTrace] = []
    convergence_pass = replay_passes
    for week_id in sorted(remaining_ids):
        idx = next(i for i, w in enumerate(final_clone) if w.week_id == week_id)
        final_options = _collect_rule_c_options(final_clone, idx)
        best_donor_id = None
        best_cost = None
        if final_options:
            _, best_cost, donor_idx, _, _ = final_options[0]
            best_donor_id = final_clone[donor_idx].week_id
        traces.append(
            _aggregate_trace(
                week_id,
                anchor_by_id[week_id],
                events_by_week.get(week_id, []),
                final_options=final_options,
                best_donor_week_id=best_donor_id,
                best_cost=best_cost,
                convergence_pass=convergence_pass,
                passes_run=replay_passes,
            )
        )

    slot_loss = sum(
        1
        for t in traces
        if "earlier_week_consumed_rule_c_slot" in t.final_rejection_reason
        or any(
            "earlier_week_consumed_rule_c_slot" in (r or "")
            for r in t.skip_reasons
        )
    )
    never_selected = sum(
        1 for t in traces if not t.transfer_executed_ever and t.candidate_count_final > 0
    )

    q10_evaluated = sum(1 for t in traces if t.passes_seen)
    q11_valid = sum(1 for t in traces if t.candidate_count_final > 0)
    q12_rejected = sum(
        1 for t in traces if t.candidate_count_final > 0 and not t.transfer_executed_ever
    )

    verdict = {
        "key_question": "Why didn't Rule C actually execute for remaining 6-day weeks?",
        "Q10_weeks_ever_evaluated": q10_evaluated,
        "Q11_weeks_with_valid_candidate": q11_valid,
        "Q12_weeks_rejected_despite_candidate": q12_rejected,
        "Q13_remaining_rule_c_transfers": remaining_transfers,
        "Q14_current_histogram": current_hist,
        "Q14_greedy_projected_histogram": greedy_hist,
        "remaining_six_day_weeks": len(remaining_ids),
        "actual_v2_rule_c_transfers": sum(1 for t in actual.transfers if t.rule == "C"),
        "replay_transfer_count": len(replay_transfers),
        "replay_matches_actual": len(replay_transfers) == len(actual.transfers),
        "weeks_never_selected_with_valid_candidates": never_selected,
        "weeks_lost_to_first_fit_slot": slot_loss,
        "scheduling_bug_indicated": never_selected > 0 and remaining_transfers > 0,
        "ranking_bug_indicated": False,
        "why_rule_c_stopped": (
            f"convergence after {actual.passes_run} pass(es) with "
            f"{remaining_transfers} valid Rule C transfers still available; "
            "one transfer per rule per pass and first-fit week-index ordering"
        ),
        "summary": (
            f"{never_selected} weeks still have valid Rule C candidates after convergence; "
            f"{remaining_transfers} additional greedy Rule C transfers simulated on final state. "
            f"Primary mechanism: first-fit week-index ordering consumes one Rule C slot per pass."
        ),
    }

    return ReconcilerDecisionTraceReport(
        actual_v2_passes_run=actual.passes_run,
        actual_v2_transfers=tuple(
            {
                "rule": t.rule,
                "source_week_id": t.source_week_id,
                "target_week_id": t.target_week_id,
                "si_day_key": list(t.si_day_key),
                "cost": t.cost,
            }
            for t in actual.transfers
        ),
        replay_passes_run=replay_passes,
        replay_transfers=tuple(replay_transfers),
        remaining_six_day_week_ids=tuple(sorted(remaining_ids)),
        decision_traces=tuple(traces),
        remaining_rule_c_transfers_after_convergence=remaining_transfers,
        current_histogram=current_hist,
        greedy_projected_histogram=greedy_hist,
        verdict=verdict,
    )


def render_decision_trace_markdown(report: ReconcilerDecisionTraceReport) -> str:
    lines: list[str] = [
        "# Phase 11.15 — SWAS v2 Reconciler Decision Trace",
        "",
        "Read-only forensic replay of Rule C execution paths. No calendar behavior modified.",
        "",
        "## Summary",
        "",
        f"- **Actual v2 passes:** {report.actual_v2_passes_run}",
        f"- **Actual v2 transfers:** {len(report.actual_v2_transfers)}",
        f"- **Remaining 6-day weeks:** {len(report.remaining_six_day_week_ids)}",
        f"- **Additional Rule C transfers available (Q13):** {report.remaining_rule_c_transfers_after_convergence}",
        "",
        "### Histogram — current vs greedy-projected (Q14)",
        "",
        f"- **Current:** `{report.current_histogram}`",
        f"- **Greedy projected:** `{report.greedy_projected_histogram}`",
        "",
        "## Verdict",
        "",
    ]
    v = report.verdict
    lines.append(f"**Question:** {v['key_question']}")
    lines.append("")
    lines.append(f"- Scheduling bug indicated: **{v['scheduling_bug_indicated']}**")
    lines.append(f"- Weeks never selected with valid candidates: **{v['weeks_never_selected_with_valid_candidates']}**")
    lines.append(f"- Weeks lost to first-fit slot: **{v['weeks_lost_to_first_fit_slot']}**")
    lines.append("")
    lines.append(f"*{v['summary']}*")
    lines.extend(["", "## Reconciler Decision Trace", ""])

    for trace in report.decision_traces:
        lines.append(f"### Week {trace.week_id}")
        lines.append("")
        lines.append(f"- **Anchor:** `{trace.anchor_id}`")
        lines.append(f"- **Passes seen:** {list(trace.passes_seen) or 'none'}")
        lines.append(f"- **Candidate count (final state):** {trace.candidate_count_final}")
        if trace.best_candidate_donor_week_id is not None:
            lines.append(f"- **Best candidate donor:** week {trace.best_candidate_donor_week_id}")
        if trace.best_candidate_cost_s is not None:
            lines.append(f"- **Cost:** {trace.best_candidate_cost_s:.2f} s")
        lines.append(f"- **Selected:** {'Yes' if trace.selected_ever else 'No'}")
        lines.append(f"- **Transfer executed:** {'Yes' if trace.transfer_executed_ever else 'No'}")
        lines.append(f"- **Reason:** {trace.final_rejection_reason}")
        if trace.pass_events:
            lines.append("")
            lines.append("| Pass | Evaluated | Candidates | Best donor | Cost | Selected | Reason |")
            lines.append("|---:|:---:|:---:|---:|---:|:---:|---|")
            for e in trace.pass_events:
                cost_cell = f"{e.best_cost_s:.2f}" if e.best_cost_s is not None else "—"
                lines.append(
                    f"| {e.pass_num} | {e.evaluated} | {e.candidate_count} | "
                    f"{e.best_donor_week_id or '—'} | "
                    f"{cost_cell} | "
                    f"{e.selected} | {e.rejection_reason or '—'} |"
                )
        lines.append("")

    lines.extend(["---", "", "*Generated by `phase11_15_swas_reconciler_decision_trace.py` — diagnostic only.*"])
    return "\n".join(lines)


def write_decision_trace_report(
    report: ReconcilerDecisionTraceReport,
    path: Path,
    *,
    json_path: Path | None = None,
) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_decision_trace_markdown(report), encoding="utf-8")
    if json_path is not None:
        json_path.parent.mkdir(parents=True, exist_ok=True)
        json_path.write_text(
            json.dumps(report.to_dict(), indent=2, sort_keys=True),
            encoding="utf-8",
        )
    return path
