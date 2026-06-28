"""
Phase 11.16 — read-only Rule C exhaustion and convergence forensic audit.

Simulates Rule C from final SWAS v2 state until no legal transfers remain.
Diagnostic only — no production calendar or reconciler changes.
"""

from __future__ import annotations

import json
import random
from collections import defaultdict
from copy import deepcopy
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Literal

from CALENDAR.indexer.calendar.instances import CalendarRegistry
from CALENDAR.swas_reconciler.v2_reconciler import (
    _MutableWeek,
    _day_key,
    _frozen_by_rule_d,
    apply_swas_v2_reconciliation,
)
from CALENDAR.swas_reconciler.week_builder import (
    LunarWeek,
    _build_swas_v1_week_model,
)
from CALENDAR._archive.phase11_forensics.phase11_15_swas_reconciler_decision_trace import (
    _clone_weeks,
    _collect_rule_c_options,
    _execute_move_day,
    _histogram,
)

OrderingStrategy = Literal[
    "lowest_index_first",
    "highest_index_first",
    "lowest_cost_first",
    "highest_cost_first",
    "random",
]

Classification = Literal[
    "SCHEDULING_BUG_ONLY",
    "RULE_C_INCOMPLETE",
    "ORDER_DEPENDENT_OPTIMIZATION_PROBLEM",
    "GEOMETRY_CONFLICT",
    "OTHER",
]


@dataclass(frozen=True)
class TransferStep:
    step: int
    donor_week_id: int
    recipient_week_id: int
    donor_anchor_id: str
    recipient_anchor_id: str
    si_day_key: tuple[int, int]
    cost_s: float
    donor_length_before: int
    donor_length_after: int
    recipient_length_before: int
    recipient_length_after: int


@dataclass(frozen=True)
class CreatedSixDayWeek:
    week_id: int
    anchor_id: str
    created_at_step: int
    source_donor_week_id: int
    chain: tuple[int, ...]


@dataclass(frozen=True)
class DonorFloorViolation:
    step: int
    donor_week_id: int
    donor_length_after: int


@dataclass(frozen=True)
class ChainRecord:
    root_donor_week_id: int
    chain_week_ids: tuple[int, ...]
    depth: int


@dataclass
class ExhaustionRunResult:
    strategy: str
    trial_index: int | None
    total_transfers: int
    final_histogram: dict[int, int]
    final_six_day_count: int
    final_seven_day_count: int
    final_eight_day_count: int
    transfers: tuple[TransferStep, ...]
    created_six_day_weeks: tuple[CreatedSixDayWeek, ...]
    donor_floor_violations: tuple[DonorFloorViolation, ...]
    chains: tuple[ChainRecord, ...]
    max_chain_depth: int
    oscillation_detected: bool
    cycle_detected: bool
    six_day_count_monotonic: bool
    assignment_fingerprint: str
    average_week_length: float
    anchor_week_count: int


@dataclass
class OrderSensitivityResult:
    classification: Literal["ORDER_INVARIANT", "ORDER_DEPENDENT"]
    strategies_compared: tuple[str, ...]
    identical_final_histogram: bool
    identical_six_day_count: bool
    identical_transfer_count: bool
    identical_week_assignments: bool
    per_strategy_summary: tuple[dict[str, Any], ...]
    random_trials: int
    random_histogram_unique: int
    random_assignment_unique: int


@dataclass
class GeometryComparison:
    v2_histogram: dict[int, int]
    exhausted_histogram: dict[int, int]
    v2_average_week_length: float
    exhausted_average_week_length: float
    v2_anchor_week_count: int
    exhausted_anchor_week_count: int
    v2_seven_day_count: int
    v2_eight_day_count: int
    exhausted_seven_day_count: int
    exhausted_eight_day_count: int


@dataclass
class RuleCExhaustionAuditReport:
    v2_histogram: dict[int, int]
    v2_six_day_count: int
    primary_exhaustion: ExhaustionRunResult
    order_sensitivity: OrderSensitivityResult
    geometry: GeometryComparison
    recommended_classification: Classification
    classification_rationale: str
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


def _clone_from_v2_weeks(v2_weeks) -> list[_MutableWeek]:
    return _clone_weeks(v2_weeks)


def _week_lengths_snapshot(weeks: list[_MutableWeek]) -> dict[int, int]:
    return {w.week_id: w.length for w in weeks}


def _assignment_fingerprint(weeks: list[_MutableWeek]) -> str:
    parts: list[str] = []
    for week in weeks:
        for day in week.days:
            parts.append(f"{_day_key(day)}:{week.week_id}:{week.anchor_id}")
    return "|".join(sorted(parts))


def _average_week_length(weeks: list[_MutableWeek]) -> float:
    if not weeks:
        return 0.0
    return sum(w.length for w in weeks) / len(weeks)


def _anchor_week_count(weeks: list[_MutableWeek]) -> int:
    return sum(1 for w in weeks if w.anchor_day_index() is not None)


def _enumerate_rule_c_moves(
    weeks: list[_MutableWeek],
) -> list[tuple[int, tuple[tuple[int, int], float, int, int, int]]]:
    """All legal Rule C moves as (recipient_idx, best_option_tuple)."""
    moves: list[tuple[int, tuple[tuple[int, int], float, int, int, int]]] = []
    for i, recipient in enumerate(weeks):
        if recipient.unresolvable or _frozen_by_rule_d(recipient) or recipient.length != 6:
            continue
        options = _collect_rule_c_options(weeks, i)
        if options:
            moves.append((i, options[0]))
    return moves


def _pick_move(
    weeks: list[_MutableWeek],
    strategy: OrderingStrategy,
    rng: random.Random,
) -> tuple[int, tuple[tuple[int, int], float, int, int, int]] | None:
    moves = _enumerate_rule_c_moves(weeks)
    if not moves:
        return None

    if strategy == "lowest_index_first":
        return min(moves, key=lambda m: m[0])
    if strategy == "highest_index_first":
        return max(moves, key=lambda m: m[0])
    if strategy == "lowest_cost_first":
        return min(moves, key=lambda m: (m[1][1], m[0], m[1][2]))
    if strategy == "highest_cost_first":
        return max(moves, key=lambda m: (m[1][1], -m[0], m[1][2]))
    if strategy == "random":
        return rng.choice(moves)
    raise ValueError(f"unknown strategy: {strategy}")


def _build_chains(
    transfers: list[TransferStep],
) -> tuple[tuple[ChainRecord, ...], int]:
    """Longest donor→recipient dependency chains (e.g. C donates to B, B donates to A)."""
    adjacency: dict[int, list[int]] = defaultdict(list)
    for t in transfers:
        adjacency[t.donor_week_id].append(t.recipient_week_id)

    chains: list[ChainRecord] = []
    max_depth = 0
    seen: set[tuple[int, ...]] = set()

    def walk(node: int, path: list[int]) -> None:
        nonlocal max_depth
        if node in path:
            return
        path = path + [node]
        children = adjacency.get(node, [])
        if not children:
            if len(path) >= 2:
                key = tuple(path)
                if key not in seen:
                    seen.add(key)
                    depth = len(path) - 1
                    max_depth = max(max_depth, depth)
                    chains.append(
                        ChainRecord(
                            root_donor_week_id=path[0],
                            chain_week_ids=tuple(path),
                            depth=depth,
                        )
                    )
            return
        for child in children:
            walk(child, path)

    roots = {t.donor_week_id for t in transfers} - {t.recipient_week_id for t in transfers}
    if not roots:
        roots = {transfers[0].donor_week_id} if transfers else set()
    for root in sorted(roots):
        walk(root, [])

    return tuple(chains), max_depth


def _detect_oscillation(
    transfers: list[TransferStep],
    six_day_counts: list[int],
) -> tuple[bool, bool, bool]:
    """Return (oscillation, cycle, monotonic_six_day)."""
    moved_days: set[tuple[int, int]] = set()
    cycle = False
    for t in transfers:
        if t.si_day_key in moved_days:
            cycle = True
        moved_days.add(t.si_day_key)

    monotonic = all(
        six_day_counts[i] >= six_day_counts[i + 1]
        for i in range(len(six_day_counts) - 1)
    )
    oscillation = not monotonic or cycle
    return oscillation, cycle, monotonic


def _freeze_lunar_weeks(weeks: list[_MutableWeek]) -> tuple[LunarWeek, ...]:
    ordered = sorted(weeks, key=lambda w: w.days[0].start_mayan_atomic_s if w.days else 0.0)
    frozen: list[LunarWeek] = []
    for week in ordered:
        members = tuple(week.days)
        frozen.append(
            LunarWeek(
                week_id=week.week_id,
                anchor_id=week.anchor_id,
                anchor_boundary_id=week.anchor_boundary_id,
                anchor_timestamp_mayan_atomic_s=week.anchor_timestamp_mayan_atomic_s,
                si_day_members=members,
                start_timestamp=members[0].start_mayan_atomic_s,
                end_timestamp=members[-1].end_mayan_atomic_s,
            )
        )
    return tuple(frozen)


def exhaust_rule_c(
    weeks: list[_MutableWeek],
    strategy: OrderingStrategy,
    *,
    trial_index: int | None = None,
    seed: int | None = None,
    return_mutable: bool = False,
) -> ExhaustionRunResult | tuple[ExhaustionRunResult, list[_MutableWeek]]:
    sim = deepcopy(weeks)
    rng = random.Random(seed)
    initial_lengths = _week_lengths_snapshot(sim)
    reported_created: set[int] = set()

    transfers: list[TransferStep] = []
    six_day_counts: list[int] = [sum(1 for w in sim if w.length == 6)]
    created_six: list[CreatedSixDayWeek] = []
    donor_violations: list[DonorFloorViolation] = []
    recipient_parent: dict[int, int] = {}

    step = 0
    while True:
        picked = _pick_move(sim, strategy, rng)
        if picked is None:
            break
        recipient_idx, (_, cost, donor_idx, _, day_idx) = picked
        donor = sim[donor_idx]
        recipient = sim[recipient_idx]

        donor_before = donor.length
        recipient_before = recipient.length
        ok, actual_cost, day_key, _ = _execute_move_day(donor, recipient, day_idx)
        if not ok or day_key is None:
            break

        step += 1
        cost_val = actual_cost if actual_cost is not None else cost
        transfers.append(
            TransferStep(
                step=step,
                donor_week_id=donor.week_id,
                recipient_week_id=recipient.week_id,
                donor_anchor_id=donor.anchor_id,
                recipient_anchor_id=recipient.anchor_id,
                si_day_key=day_key,
                cost_s=cost_val,
                donor_length_before=donor_before,
                donor_length_after=donor.length,
                recipient_length_before=recipient_before,
                recipient_length_after=recipient.length,
            )
        )

        if donor.length < 7:
            donor_violations.append(
                DonorFloorViolation(
                    step=step,
                    donor_week_id=donor.week_id,
                    donor_length_after=donor.length,
                )
            )

        recipient_parent[recipient.week_id] = donor.week_id
        for week in sim:
            if (
                week.length == 6
                and initial_lengths.get(week.week_id) != 6
                and week.week_id not in reported_created
            ):
                chain = [week.week_id]
                cursor = week.week_id
                while cursor in recipient_parent:
                    donor_id = recipient_parent[cursor]
                    chain.insert(0, donor_id)
                    cursor = donor_id
                created_six.append(
                    CreatedSixDayWeek(
                        week_id=week.week_id,
                        anchor_id=week.anchor_id,
                        created_at_step=step,
                        source_donor_week_id=donor.week_id,
                        chain=tuple(chain),
                    )
                )
                reported_created.add(week.week_id)

        six_day_counts.append(sum(1 for w in sim if w.length == 6))

    chains, max_depth = _build_chains(transfers)
    oscillation, cycle, monotonic = _detect_oscillation(transfers, six_day_counts)
    hist = _histogram(sim)

    result = ExhaustionRunResult(
        strategy=strategy,
        trial_index=trial_index,
        total_transfers=len(transfers),
        final_histogram=hist,
        final_six_day_count=hist.get(6, 0),
        final_seven_day_count=hist.get(7, 0),
        final_eight_day_count=hist.get(8, 0),
        transfers=tuple(transfers),
        created_six_day_weeks=tuple(created_six),
        donor_floor_violations=tuple(donor_violations),
        chains=chains,
        max_chain_depth=max_depth,
        oscillation_detected=oscillation,
        cycle_detected=cycle,
        six_day_count_monotonic=monotonic,
        assignment_fingerprint=_assignment_fingerprint(sim),
        average_week_length=_average_week_length(sim),
        anchor_week_count=_anchor_week_count(sim),
    )
    if return_mutable:
        return result, sim
    return result


def _compare_order_runs(
    runs: list[ExhaustionRunResult],
    *,
    random_trials: int,
    random_histogram_unique: int,
    random_assignment_unique: int,
) -> OrderSensitivityResult:
    ref = runs[0]
    identical_hist = all(r.final_histogram == ref.final_histogram for r in runs)
    identical_six = all(r.final_six_day_count == ref.final_six_day_count for r in runs)
    identical_xfer = all(r.total_transfers == ref.total_transfers for r in runs)
    identical_assign = all(r.assignment_fingerprint == ref.assignment_fingerprint for r in runs)

    classification: Literal["ORDER_INVARIANT", "ORDER_DEPENDENT"] = (
        "ORDER_INVARIANT"
        if identical_hist and identical_six and identical_assign
        else "ORDER_DEPENDENT"
    )

    return OrderSensitivityResult(
        classification=classification,
        strategies_compared=tuple(r.strategy for r in runs if r.trial_index is None),
        identical_final_histogram=identical_hist,
        identical_six_day_count=identical_six,
        identical_transfer_count=identical_xfer,
        identical_week_assignments=identical_assign,
        per_strategy_summary=tuple(
            {
                "strategy": r.strategy,
                "trial_index": r.trial_index,
                "total_transfers": r.total_transfers,
                "final_six_day_count": r.final_six_day_count,
                "final_histogram": r.final_histogram,
                "assignment_fingerprint": r.assignment_fingerprint,
            }
            for r in runs
        ),
        random_trials=random_trials,
        random_histogram_unique=random_histogram_unique,
        random_assignment_unique=random_assignment_unique,
    )


def _classify_outcome(
    primary: ExhaustionRunResult,
    order: OrderSensitivityResult,
    geometry: GeometryComparison,
) -> tuple[Classification, str]:
    if primary.donor_floor_violations:
        return (
            "GEOMETRY_CONFLICT",
            "Donor weeks fell below 7 days during exhaustion simulation.",
        )
    if primary.final_six_day_count > 0:
        return (
            "RULE_C_INCOMPLETE",
            f"Exhaustion stopped with {primary.final_six_day_count} six-day weeks remaining.",
        )
    if order.classification == "ORDER_DEPENDENT":
        return (
            "ORDER_DEPENDENT_OPTIMIZATION_PROBLEM",
            "Multiple orderings produce different final week assignments or histograms.",
        )
    if primary.final_six_day_count == 0 and not primary.created_six_day_weeks:
        return (
            "SCHEDULING_BUG_ONLY",
            "Rule C exhaustion eliminates all six-day weeks; v2 pass limit was the sole blocker.",
        )
    return (
        "OTHER",
        "Exhaustion completed but outcome does not match expected scheduling-only pattern.",
    )


def run_phase11_16_rule_c_exhaustion_audit(
    calendar_registry: CalendarRegistry,
    event_graphs: dict[str, tuple[Any, ...]],
    *,
    random_trials: int = 100,
    random_seed: int = 161616,
) -> RuleCExhaustionAuditReport:
    """Read-only Rule C exhaustion audit from final SWAS v2 state."""
    v1 = _build_swas_v1_week_model(calendar_registry.calendar_days, event_graphs)
    v2, _ = apply_swas_v2_reconciliation(v1)
    base_weeks = _clone_from_v2_weeks(v2.weeks)

    v2_hist = dict(v2.diagnostics.week_length_histogram)
    v2_six = v2_hist.get(6, 0)

    primary = exhaust_rule_c(base_weeks, "lowest_index_first")

    deterministic_strategies: list[OrderingStrategy] = [
        "lowest_index_first",
        "highest_index_first",
        "lowest_cost_first",
        "highest_cost_first",
    ]
    det_runs = [exhaust_rule_c(base_weeks, s) for s in deterministic_strategies]

    rng = random.Random(random_seed)
    random_runs: list[ExhaustionRunResult] = []
    random_hists: set[str] = set()
    random_fps: set[str] = set()
    for trial in range(random_trials):
        seed = rng.randint(0, 2**31 - 1)
        run = exhaust_rule_c(base_weeks, "random", trial_index=trial, seed=seed)
        random_runs.append(run)
        random_hists.add(json.dumps(run.final_histogram, sort_keys=True))
        random_fps.add(run.assignment_fingerprint)

    all_runs = det_runs + random_runs
    order = _compare_order_runs(
        all_runs,
        random_trials=random_trials,
        random_histogram_unique=len(random_hists),
        random_assignment_unique=len(random_fps),
    )

    geometry = GeometryComparison(
        v2_histogram=v2_hist,
        exhausted_histogram=primary.final_histogram,
        v2_average_week_length=_average_week_length(base_weeks),
        exhausted_average_week_length=primary.average_week_length,
        v2_anchor_week_count=_anchor_week_count(base_weeks),
        exhausted_anchor_week_count=primary.anchor_week_count,
        v2_seven_day_count=v2_hist.get(7, 0),
        v2_eight_day_count=v2_hist.get(8, 0),
        exhausted_seven_day_count=primary.final_seven_day_count,
        exhausted_eight_day_count=primary.final_eight_day_count,
    )

    classification, rationale = _classify_outcome(primary, order, geometry)

    verdict = {
        "key_question": (
            "If MAX_PASSES were removed and Rule C continued until exhaustion, "
            "what calendar state would result?"
        ),
        "answer_summary": (
            f"{primary.total_transfers} additional Rule C transfers; "
            f"six-day weeks {v2_six} → {primary.final_six_day_count}; "
            f"histogram {v2_hist} → {primary.final_histogram}"
        ),
        "Q15_total_additional_transfers": primary.total_transfers,
        "Q15_final_histogram": primary.final_histogram,
        "Q15_final_six_day_count": primary.final_six_day_count,
        "Q15_final_seven_day_count": primary.final_seven_day_count,
        "Q15_final_eight_day_count": primary.final_eight_day_count,
        "Q16_created_six_day_count": len(primary.created_six_day_weeks),
        "Q17_donor_floor_violations": len(primary.donor_floor_violations),
        "Q18_chain_count": len(primary.chains),
        "Q18_max_chain_depth": primary.max_chain_depth,
        "Q19_oscillation_detected": primary.oscillation_detected,
        "Q19_cycle_detected": primary.cycle_detected,
        "Q19_six_day_monotonic": primary.six_day_count_monotonic,
        "Q20_order_classification": order.classification,
        "Q20_identical_final_histogram": order.identical_final_histogram,
        "Q20_identical_week_assignments": order.identical_week_assignments,
        "Q21_v2_avg_week_length": geometry.v2_average_week_length,
        "Q21_exhausted_avg_week_length": geometry.exhausted_average_week_length,
        "Q22_recommended_classification": classification,
    }

    return RuleCExhaustionAuditReport(
        v2_histogram=v2_hist,
        v2_six_day_count=v2_six,
        primary_exhaustion=primary,
        order_sensitivity=order,
        geometry=geometry,
        recommended_classification=classification,
        classification_rationale=rationale,
        verdict=verdict,
    )


def render_exhaustion_audit_markdown(report: RuleCExhaustionAuditReport) -> str:
    p = report.primary_exhaustion
    v = report.verdict
    o = report.order_sensitivity
    g = report.geometry

    lines = [
        "# Phase 11.16 — Rule C Exhaustion & Convergence Audit",
        "",
        "Read-only simulation of Rule C from final SWAS v2 state until exhaustion.",
        "No production calendar code or reconciler behavior was modified.",
        "",
        "## Executive Answer",
        "",
        f"**{v['key_question']}**",
        "",
        v["answer_summary"],
        "",
        f"**Recommended classification:** `{report.recommended_classification}`",
        "",
        report.classification_rationale,
        "",
        "## Q15 — Exhaustion Convergence",
        "",
        f"| Metric | Value |",
        f"|--------|------:|",
        f"| Additional Rule C transfers | {p.total_transfers} |",
        f"| Final 6-day weeks | {p.final_six_day_count} |",
        f"| Final 7-day weeks | {p.final_seven_day_count} |",
        f"| Final 8-day weeks | {p.final_eight_day_count} |",
        f"| Final histogram | `{p.final_histogram}` |",
        "",
        "## Q16 — Creation Audit",
        "",
        f"- **New 6-day weeks created:** {len(p.created_six_day_weeks)}",
    ]
    if p.created_six_day_weeks:
        for c in p.created_six_day_weeks[:10]:
            lines.append(
                f"  - Week {c.week_id} at step {c.created_at_step} "
                f"from donor {c.source_donor_week_id} chain {list(c.chain)}"
            )
    else:
        lines.append("- No new 6-day weeks were created during exhaustion.")

    lines.extend([
        "",
        "## Q17 — Donor Floor Audit",
        "",
        f"- **Donor below 7 days:** {len(p.donor_floor_violations)} violations",
        "- Rule C donor legality preserved: "
        + ("**yes**" if not p.donor_floor_violations else "**no**"),
        "",
        "## Q18 — Chain Dependency Audit",
        "",
        f"- **Chain count (depth ≥ 1):** {len(p.chains)}",
        f"- **Maximum chain depth:** {p.max_chain_depth}",
    ])
    if p.chains:
        longest = max(p.chains, key=lambda c: c.depth)
        lines.append(f"- **Longest chain:** {' → '.join(str(w) for w in longest.chain_week_ids)}")

    lines.extend([
        "",
        "## Q19 — Oscillation Audit",
        "",
        f"- **Oscillation detected:** {p.oscillation_detected}",
        f"- **Cycle detected:** {p.cycle_detected}",
        f"- **Six-day count monotonic:** {p.six_day_count_monotonic}",
        "",
        "## Q20 — Order Sensitivity Audit",
        "",
        f"- **Classification:** `{o.classification}`",
        f"- **Identical final histogram:** {o.identical_final_histogram}",
        f"- **Identical 6-day count:** {o.identical_six_day_count}",
        f"- **Identical transfer count:** {o.identical_transfer_count}",
        f"- **Identical week assignments:** {o.identical_week_assignments}",
        f"- **Random trials:** {o.random_trials}",
        f"- **Unique random histograms:** {o.random_histogram_unique}",
        f"- **Unique random assignments:** {o.random_assignment_unique}",
        "",
        "### Per-strategy summary",
        "",
        "| Strategy | Transfers | Final 6-day | Histogram |",
        "|----------|----------:|------------:|-----------|",
    ])
    for row in o.per_strategy_summary:
        if row["trial_index"] is not None:
            continue
        lines.append(
            f"| {row['strategy']} | {row['total_transfers']} | "
            f"{row['final_six_day_count']} | `{row['final_histogram']}` |"
        )

    lines.extend([
        "",
        "## Q21 — Geometry Preservation Audit",
        "",
        f"| Metric | SWAS v2 | Exhausted |",
        f"|--------|--------:|----------:|",
        f"| Average week length | {g.v2_average_week_length:.4f} | {g.exhausted_average_week_length:.4f} |",
        f"| Anchor weeks | {g.v2_anchor_week_count} | {g.exhausted_anchor_week_count} |",
        f"| 7-day weeks | {g.v2_seven_day_count} | {g.exhausted_seven_day_count} |",
        f"| 8-day weeks | {g.v2_eight_day_count} | {g.exhausted_eight_day_count} |",
        "",
        f"- **v2 histogram:** `{g.v2_histogram}`",
        f"- **Exhausted histogram:** `{g.exhausted_histogram}`",
        "",
        "## Q22 — Recommended Classification",
        "",
        f"**`{report.recommended_classification}`** — {report.classification_rationale}",
        "",
        "---",
        "",
        "*Generated by `phase11_16_rule_c_exhaustion_audit.py` — diagnostic only.*",
    ])
    return "\n".join(lines)


def write_exhaustion_audit_report(
    report: RuleCExhaustionAuditReport,
    path: Path,
    *,
    json_path: Path | None = None,
) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_exhaustion_audit_markdown(report), encoding="utf-8")
    if json_path is not None:
        json_path.parent.mkdir(parents=True, exist_ok=True)
        json_path.write_text(
            json.dumps(report.to_dict(), indent=2, sort_keys=True),
            encoding="utf-8",
        )
    return path
