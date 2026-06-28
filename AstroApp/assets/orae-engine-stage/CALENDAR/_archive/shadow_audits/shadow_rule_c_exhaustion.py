"""
Temporary shadow Rule C exhaustion engine — validation only.

Production-style scheduling fix simulation for Phase 11.17 equivalence audit.
NOT wired into production SWAS or reconciler pipelines.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from CALENDAR.indexer.calendar.instances import CalendarDayInstance
from CALENDAR.swas_reconciler.lunar_week_assignment import (
    SwasAssignmentDiagnostics,
    si_day_center,
)
from CALENDAR.swas_reconciler.v2_reconciler import (
    _MutableWeek,
    _day_key,
    _frozen_by_rule_d,
    _length_priority,
)
from CALENDAR.swas_reconciler.week_builder import LunarWeek, SwasWeekModel
from CALENDAR._archive.phase11_forensics.phase11_15_swas_reconciler_decision_trace import (
    _clone_weeks,
    _collect_rule_c_options,
    _execute_move_day,
    _histogram,
)


@dataclass(frozen=True)
class ShadowTransferRecord:
    sequence: int
    donor_week_id: int
    recipient_week_id: int
    si_day_key: tuple[int, int]
    cost_s: float


@dataclass(frozen=True)
class ShadowExhaustionOutcome:
    weeks: tuple[LunarWeek, ...]
    swas_model: SwasWeekModel
    transfers: tuple[ShadowTransferRecord, ...]
    histogram: dict[int, int]
    transfer_count: int


def _insert_chronologically(week: _MutableWeek, day: CalendarDayInstance) -> None:
    ts = day.start_mayan_atomic_s
    insert_at = 0
    for idx, existing in enumerate(week.days):
        if existing.start_mayan_atomic_s > ts:
            break
        insert_at = idx + 1
    week.days.insert(insert_at, day)


def _transfer_cost(day: CalendarDayInstance, *, from_week: _MutableWeek, to_week: _MutableWeek) -> float:
    center = si_day_center(day)
    return abs(center - to_week.anchor_timestamp_mayan_atomic_s) - abs(
        center - from_week.anchor_timestamp_mayan_atomic_s
    )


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


class ShadowRuleCExhaustionEngine:
    """
    Alternate implementation of Rule C exhaustion for equivalence testing.

    Differs from Phase 11.16: explicit recipient scan loop, inline option ranking,
  no global move enumeration helper.
    """

    def __init__(self, base_model: SwasWeekModel) -> None:
        self._base_model = base_model

    def _rank_options(
        self,
        weeks: list[_MutableWeek],
        recipient_idx: int,
    ) -> tuple[int, int, float] | None:
        recipient = weeks[recipient_idx]
        ranked: list[tuple[tuple[int, int], float, int, int]] = []
        for donor_idx, side in ((recipient_idx - 1, "left"), (recipient_idx + 1, "right")):
            if donor_idx < 0 or donor_idx >= len(weeks):
                continue
            donor = weeks[donor_idx]
            if donor.unresolvable or _frozen_by_rule_d(donor):
                continue
            if donor.length not in (9, 8):
                continue
            toward = "right" if side == "left" else "left"
            edge_idx = _furthest_edge_index(donor, toward=toward)
            if edge_idx is None:
                continue
            cost = _transfer_cost(donor.days[edge_idx], from_week=donor, to_week=recipient)
            pri = _length_priority(donor.length, (9, 8))
            ranked.append((pri, cost, donor_idx, edge_idx))
        if not ranked:
            return None
        ranked.sort(key=lambda item: (item[0], item[1], item[2]))
        _, cost, donor_idx, edge_idx = ranked[0]
        return donor_idx, edge_idx, cost

    def _scan_and_apply_one(self, weeks: list[_MutableWeek]) -> ShadowTransferRecord | None:
        for recipient_idx, recipient in enumerate(weeks):
            if recipient.unresolvable or _frozen_by_rule_d(recipient):
                continue
            if recipient.length != 6:
                continue
            ranked = self._rank_options(weeks, recipient_idx)
            if ranked is None:
                continue
            donor_idx, edge_idx, expected_cost = ranked
            donor = weeks[donor_idx]
            ok, actual_cost, day_key, _ = _execute_move_day(donor, recipient, edge_idx)
            if not ok or day_key is None:
                continue
            return ShadowTransferRecord(
                sequence=0,
                donor_week_id=donor.week_id,
                recipient_week_id=recipient.week_id,
                si_day_key=day_key,
                cost_s=actual_cost if actual_cost is not None else expected_cost,
            )
        return None

    def exhaust_from_v2_weeks(self, v2_weeks) -> ShadowExhaustionOutcome:
        working = _clone_weeks(v2_weeks)
        ledger: list[ShadowTransferRecord] = []
        sequence = 0
        while True:
            record = self._scan_and_apply_one(working)
            if record is None:
                break
            sequence += 1
            ledger.append(
                ShadowTransferRecord(
                    sequence=sequence,
                    donor_week_id=record.donor_week_id,
                    recipient_week_id=record.recipient_week_id,
                    si_day_key=record.si_day_key,
                    cost_s=record.cost_s,
                )
            )
        return self._finalize(working, tuple(ledger))

    def _finalize(
        self,
        weeks: list[_MutableWeek],
        transfers: tuple[ShadowTransferRecord, ...],
    ) -> ShadowExhaustionOutcome:
        frozen = self._freeze_lunar_weeks(weeks)
        model = self._build_swas_model(frozen)
        hist = _histogram(weeks)
        return ShadowExhaustionOutcome(
            weeks=frozen,
            swas_model=model,
            transfers=transfers,
            histogram=hist,
            transfer_count=len(transfers),
        )

    def _freeze_lunar_weeks(self, weeks: list[_MutableWeek]) -> tuple[LunarWeek, ...]:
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

    def _build_swas_model(self, weeks: tuple[LunarWeek, ...]) -> SwasWeekModel:
        day_to_week_id: dict[tuple[int, int], int] = {}
        day_positions: dict[tuple[int, int], int] = {}
        hist: dict[int, int] = {}
        for week in weeks:
            hist[week.length] = hist.get(week.length, 0) + 1
            for position, day in enumerate(week.si_day_members, start=1):
                key = _day_key(day)
                day_to_week_id[key] = week.week_id
                day_positions[key] = position

        base = self._base_model
        return SwasWeekModel(
            weeks=weeks,
            assignments=base.assignments,
            diagnostics=SwasAssignmentDiagnostics(
                week_length_histogram=hist,
                assignment_distances_s=base.diagnostics.assignment_distances_s,
                tie_break_count=base.diagnostics.tie_break_count,
                total_si_days=base.diagnostics.total_si_days,
            ),
            day_to_week_id=day_to_week_id,
            day_positions=day_positions,
        )


def run_shadow_rule_c_exhaustion(
    v2_model: SwasWeekModel,
) -> ShadowExhaustionOutcome:
    """Entry point for shadow exhaustion from final SWAS v2 state."""
    engine = ShadowRuleCExhaustionEngine(v2_model)
    return engine.exhaust_from_v2_weeks(v2_model.weeks)
