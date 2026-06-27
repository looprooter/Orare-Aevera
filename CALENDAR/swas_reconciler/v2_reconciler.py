"""
SWAS v2 — boundary reconciliation via single SI-day transfer (synthesizer only).

Post-processes SWAS v1 week groupings without modifying indexer truth, anchors,
or per-SI-day nearest-anchor assignments.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Literal

from CALENDAR.indexer.calendar.instances import CalendarDayInstance
from CALENDAR.swas_reconciler.lunar_week_assignment import (
    SiDayAssignment,
    SwasAssignmentDiagnostics,
    si_day_center,
)
from CALENDAR.swas_reconciler.week_builder import LunarWeek, SwasWeekModel

logger = logging.getLogger(__name__)

MAX_PASSES = 3
RuleId = Literal["B", "C"]
HorizonSide = Literal["start", "end"]

SwasWeek = LunarWeek


def _day_key(day: CalendarDayInstance) -> tuple[int, int]:
    return (day.zodiac_window_index, day.day_ordinal)


@dataclass(frozen=True)
class TransferLog:
    source_week_id: int
    target_week_id: int
    si_day_key: tuple[int, int]
    rule: RuleId
    cost: float


@dataclass(frozen=True)
class EdgeHorizonWeek:
    week_id: int
    side: HorizonSide
    length: int


@dataclass(frozen=True)
class ReconciliationResult:
    weeks: tuple[LunarWeek, ...]
    transfers: tuple[TransferLog, ...]
    passes_run: int
    flagged_unresolvable_week_ids: tuple[int, ...] = ()
    flagged_edge_weeks: tuple[EdgeHorizonWeek, ...] = ()


@dataclass
class _MutableWeek:
    week_id: int
    anchor_id: str
    anchor_boundary_id: str
    anchor_timestamp_mayan_atomic_s: float
    days: list[CalendarDayInstance] = field(default_factory=list)
    unresolvable: bool = False
    horizon_edge: HorizonSide | None = None

    @property
    def length(self) -> int:
        return len(self.days)

    def anchor_day_index(self) -> int | None:
        for i, day in enumerate(self.days):
            if (
                day.start_mayan_atomic_s
                <= self.anchor_timestamp_mayan_atomic_s
                < day.end_mayan_atomic_s
            ):
                return i
        return None

    def is_anchor_day(self, index: int) -> bool:
        anchor_idx = self.anchor_day_index()
        return anchor_idx is not None and anchor_idx == index


def _length_priority(length: int, preferred: tuple[int, ...]) -> tuple[int, int]:
    if length in preferred:
        return (0, preferred.index(length))
    return (1, abs(length - 7))


def _frozen_by_rule_d(week: _MutableWeek) -> bool:
    """Edge weeks with length outside 6/9 are left untouched by Rules B and C."""
    return week.horizon_edge is not None and week.length not in (6, 9)


class SWASV2Reconciler:
    """Boundary SI-day transfer optimizer over SWAS v1 week partitions."""

    def __init__(self, assignments: dict[tuple[int, int], SiDayAssignment]) -> None:
        self._assignments = assignments
        self._transfers: list[TransferLog] = []

    def reconcile(self, swas_weeks: list[SwasWeek]) -> list[SwasWeek]:
        return list(self.reconcile_with_logs(swas_weeks).weeks)

    def reconcile_with_logs(self, swas_weeks: list[SwasWeek]) -> ReconciliationResult:
        weeks = [
            _MutableWeek(
                week_id=w.week_id,
                anchor_id=w.anchor_id,
                anchor_boundary_id=w.anchor_boundary_id,
                anchor_timestamp_mayan_atomic_s=w.anchor_timestamp_mayan_atomic_s,
                days=list(w.si_day_members),
                unresolvable=len(w.si_day_members) > 9,
            )
            for w in sorted(swas_weeks, key=lambda w: w.start_timestamp)
        ]
        flagged_unresolvable = tuple(w.week_id for w in weeks if w.unresolvable)
        for week_id in flagged_unresolvable:
            logger.warning(
                "SWAS v2 flagged unresolvable horizon cluster week_id=%s (len>9)",
                week_id,
            )

        flagged_edge = self._apply_rule_d(weeks)

        total_before = sum(w.length for w in weeks)

        passes_run = 0
        for pass_num in range(1, MAX_PASSES + 1):
            if self._apply_rule_b(weeks):
                passes_run = pass_num
            else:
                break

        self._exhaust_rule_c(weeks)

        self._remove_empty_weeks(weeks)
        self._assert_invariants(weeks, total_before)
        return ReconciliationResult(
            weeks=self._freeze_weeks(weeks),
            transfers=tuple(self._transfers),
            passes_run=passes_run,
            flagged_unresolvable_week_ids=flagged_unresolvable,
            flagged_edge_weeks=flagged_edge,
        )

    def _apply_rule_d(self, weeks: list[_MutableWeek]) -> tuple[EdgeHorizonWeek, ...]:
        """Flag calendar-edge weeks (single neighbor) and freeze non-reconcilable lengths."""
        if not weeks:
            return ()
        flagged: list[EdgeHorizonWeek] = []
        for idx, side in ((0, "start"), (len(weeks) - 1, "end")):
            week = weeks[idx]
            week.horizon_edge = side
            entry = EdgeHorizonWeek(week_id=week.week_id, side=side, length=week.length)
            flagged.append(entry)
            frozen = _frozen_by_rule_d(week)
            logger.info(
                "SWAS v2 rule D edge=%s week_id=%s length=%s frozen=%s",
                side,
                week.week_id,
                week.length,
                frozen,
            )
        return tuple(flagged)

    def _transfer_cost(
        self,
        day: CalendarDayInstance,
        *,
        from_week: _MutableWeek,
        to_week: _MutableWeek,
    ) -> float:
        center = si_day_center(day)
        dist_current = abs(center - from_week.anchor_timestamp_mayan_atomic_s)
        dist_new = abs(center - to_week.anchor_timestamp_mayan_atomic_s)
        return dist_new - dist_current

    def _log_transfer(
        self,
        *,
        source: _MutableWeek,
        target: _MutableWeek,
        day: CalendarDayInstance,
        rule: RuleId,
        cost: float,
    ) -> None:
        entry = TransferLog(
            source_week_id=source.week_id,
            target_week_id=target.week_id,
            si_day_key=_day_key(day),
            rule=rule,
            cost=cost,
        )
        self._transfers.append(entry)
        logger.info(
            "SWAS v2 transfer rule=%s source=%s target=%s day=%s cost=%.4f",
            rule,
            source.week_id,
            target.week_id,
            entry.si_day_key,
            cost,
        )

    def _insert_chronologically(
        self, week: _MutableWeek, day: CalendarDayInstance
    ) -> None:
        ts = day.start_mayan_atomic_s
        insert_at = 0
        for idx, existing in enumerate(week.days):
            if existing.start_mayan_atomic_s > ts:
                break
            insert_at = idx + 1
        week.days.insert(insert_at, day)

    def _move_day(
        self,
        donor: _MutableWeek,
        recipient: _MutableWeek,
        day_index: int,
        *,
        rule: RuleId,
    ) -> bool:
        if donor.unresolvable or recipient.unresolvable:
            return False
        if _frozen_by_rule_d(donor) or _frozen_by_rule_d(recipient):
            return False
        if donor.is_anchor_day(day_index):
            return False
        day = donor.days.pop(day_index)
        cost = self._transfer_cost(day, from_week=donor, to_week=recipient)
        self._insert_chronologically(recipient, day)
        self._log_transfer(source=donor, target=recipient, day=day, rule=rule, cost=cost)
        return True

    def _furthest_edge_index(self, week: _MutableWeek, *, toward: str) -> int | None:
        candidates: list[int] = []
        if toward in ("left", "both") and week.length >= 2 and not week.is_anchor_day(0):
            candidates.append(0)
        if toward in ("right", "both") and week.length >= 2 and not week.is_anchor_day(
            week.length - 1
        ):
            candidates.append(week.length - 1)
        if not candidates:
            return None
        anchor_ts = week.anchor_timestamp_mayan_atomic_s
        return max(candidates, key=lambda i: abs(si_day_center(week.days[i]) - anchor_ts))

    def _apply_rule_b(self, weeks: list[_MutableWeek]) -> bool:
        """Donate from 9-day week to adjacent 6- or 7-day neighbor only."""
        for i, donor in enumerate(weeks):
            if donor.unresolvable or _frozen_by_rule_d(donor) or donor.length != 9:
                continue
            options: list[tuple[tuple[int, int], float, str, int, int, int]] = []
            for target_idx, side in ((i - 1, "left"), (i + 1, "right")):
                if target_idx < 0 or target_idx >= len(weeks):
                    continue
                target = weeks[target_idx]
                if target.unresolvable or _frozen_by_rule_d(target):
                    continue
                if target.length not in (6, 7):
                    continue
                toward = "left" if side == "left" else "right"
                idx = self._furthest_edge_index(donor, toward=toward)
                if idx is None:
                    continue
                cost = self._transfer_cost(
                    donor.days[idx], from_week=donor, to_week=target
                )
                pri = _length_priority(target.length, (6, 7))
                options.append((pri, cost, side, i, target_idx, idx))
            if not options:
                continue
            options.sort(key=lambda item: (item[0], item[1], item[3]))
            _, _, _, donor_idx, target_idx, day_idx = options[0]
            donor = weeks[donor_idx]
            target = weeks[target_idx]
            if self._move_day(donor, target, day_idx, rule="B"):
                return True
        return False

    def _collect_rule_c_options(
        self,
        weeks: list[_MutableWeek],
        recipient_idx: int,
    ) -> list[tuple[tuple[int, int], float, str, int, int, int]]:
        """Legal Rule C options for one 6-day recipient (unchanged legality)."""
        recipient = weeks[recipient_idx]
        options: list[tuple[tuple[int, int], float, str, int, int, int]] = []
        for donor_idx, side in ((recipient_idx - 1, "left"), (recipient_idx + 1, "right")):
            if donor_idx < 0 or donor_idx >= len(weeks):
                continue
            donor = weeks[donor_idx]
            if donor.unresolvable or _frozen_by_rule_d(donor):
                continue
            if donor.length not in (9, 8):
                continue
            toward = "right" if side == "left" else "left"
            idx = self._furthest_edge_index(donor, toward=toward)
            if idx is None:
                continue
            cost = self._transfer_cost(
                donor.days[idx], from_week=donor, to_week=recipient
            )
            pri = _length_priority(donor.length, (9, 8))
            options.append((pri, cost, side, donor_idx, recipient_idx, idx))
        options.sort(key=lambda item: (item[0], item[1], item[3]))
        return options

    def _select_best_rule_c_move(
        self,
        weeks: list[_MutableWeek],
    ) -> tuple[int, int, int] | None:
        """
        Globally best Rule C move across all 6-day weeks.

        Tie-break: donor length priority (9 before 8), lowest cost, lowest
        recipient index, lowest donor index.
        """
        best: tuple[tuple[int, int], float, int, int, int] | None = None
        for recipient_idx, recipient in enumerate(weeks):
            if recipient.unresolvable or _frozen_by_rule_d(recipient) or recipient.length != 6:
                continue
            options = self._collect_rule_c_options(weeks, recipient_idx)
            if not options:
                continue
            pri, cost, _, donor_idx, _, day_idx = options[0]
            candidate = (pri, cost, recipient_idx, donor_idx, day_idx)
            if best is None or candidate < (best[0], best[1], best[2], best[3], best[4]):
                best = candidate
        if best is None:
            return None
        _, _, recipient_idx, donor_idx, day_idx = best
        return donor_idx, recipient_idx, day_idx

    def _exhaust_rule_c(self, weeks: list[_MutableWeek]) -> int:
        """Apply Rule C until no legal transfers remain (deterministic global selection)."""
        applied = 0
        while True:
            move = self._select_best_rule_c_move(weeks)
            if move is None:
                break
            donor_idx, recipient_idx, day_idx = move
            if self._move_day(
                weeks[donor_idx], weeks[recipient_idx], day_idx, rule="C"
            ):
                applied += 1
            else:
                break
        return applied

    def _apply_rule_c(self, weeks: list[_MutableWeek]) -> bool:
        """Apply one globally best Rule C transfer (used by tests and tooling)."""
        move = self._select_best_rule_c_move(weeks)
        if move is None:
            return False
        donor_idx, recipient_idx, day_idx = move
        return self._move_day(
            weeks[donor_idx], weeks[recipient_idx], day_idx, rule="C"
        )

    def _remove_empty_weeks(self, weeks: list[_MutableWeek]) -> None:
        weeks[:] = [w for w in weeks if w.length > 0]

    def _assert_invariants(self, weeks: list[_MutableWeek], total_before: int) -> None:
        total_after = sum(w.length for w in weeks)
        assert total_before == total_after, "SI-day count changed during reconciliation"
        seen: set[tuple[int, int]] = set()
        for week in weeks:
            for day in week.days:
                key = _day_key(day)
                assert key not in seen, f"duplicate SI-day {key}"
                seen.add(key)
        for week in weeks:
            anchor_idx = week.anchor_day_index()
            if anchor_idx is not None:
                anchor_day = week.days[anchor_idx]
                assert (
                    anchor_day.start_mayan_atomic_s
                    <= week.anchor_timestamp_mayan_atomic_s
                    < anchor_day.end_mayan_atomic_s
                ), "anchor SI-day must remain in week"

    def _freeze_weeks(self, weeks: list[_MutableWeek]) -> tuple[LunarWeek, ...]:
        frozen: list[LunarWeek] = []
        for new_id, week in enumerate(weeks):
            members = tuple(week.days)
            frozen.append(
                LunarWeek(
                    week_id=new_id,
                    anchor_id=week.anchor_id,
                    anchor_boundary_id=week.anchor_boundary_id,
                    anchor_timestamp_mayan_atomic_s=week.anchor_timestamp_mayan_atomic_s,
                    si_day_members=members,
                    start_timestamp=members[0].start_mayan_atomic_s,
                    end_timestamp=members[-1].end_mayan_atomic_s,
                )
            )
        return tuple(frozen)


def apply_swas_v2_reconciliation(
    v1_model: SwasWeekModel,
) -> tuple[SwasWeekModel, ReconciliationResult]:
    """Run SWAS v2 reconciler and rebuild synthesizer week model."""
    reconciler = SWASV2Reconciler(v1_model.assignments)
    result = reconciler.reconcile_with_logs(list(v1_model.weeks))

    day_to_week_id: dict[tuple[int, int], int] = {}
    day_positions: dict[tuple[int, int], int] = {}
    for week in result.weeks:
        for position, day in enumerate(week.si_day_members, start=1):
            key = _day_key(day)
            day_to_week_id[key] = week.week_id
            day_positions[key] = position

    hist: dict[int, int] = {}
    for week in result.weeks:
        hist[week.length] = hist.get(week.length, 0) + 1

    model = SwasWeekModel(
        weeks=result.weeks,
        assignments=v1_model.assignments,
        diagnostics=SwasAssignmentDiagnostics(
            week_length_histogram=hist,
            assignment_distances_s=v1_model.diagnostics.assignment_distances_s,
            tie_break_count=v1_model.diagnostics.tie_break_count,
            total_si_days=v1_model.diagnostics.total_si_days,
        ),
        day_to_week_id=day_to_week_id,
        day_positions=day_positions,
    )
    return model, result
