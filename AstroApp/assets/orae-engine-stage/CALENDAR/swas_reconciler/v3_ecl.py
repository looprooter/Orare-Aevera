"""
SWAS v3 ECL — Edge Fragment Lattice Correction (synthesizer projection only).

Runs after SWAS v1/v2 week grouping. Repartitions only calendar-edge weeks with
length > 9 into INNER (7-day canonical block) + OUTER remainder for projection.

Does not modify assignments, anchors, or SI-day truth.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

from CALENDAR.swas_reconciler.edge_fragment_builder import (
    EdgeFragmentLattice,
    EdgeSide,
    WeekFragment,
    build_edge_fragment_lattice,
    fragment_display_order,
)
from CALENDAR.swas_reconciler.week_builder import SwasWeekModel

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class EclDiagnostics:
    split_week_ids: tuple[int, ...]
    fragment_count: int
    head_splits: int
    tail_splits: int


@dataclass(frozen=True)
class EclProjectionModel:
    """Projection overlay on SWAS week model — truth layer unchanged."""

    source: SwasWeekModel
    lattice: EdgeFragmentLattice
    diagnostics: EclDiagnostics

    @property
    def assignments(self):
        return self.source.assignments

    @property
    def weeks(self):
        return self.source.weeks

    @property
    def diagnostics_swas(self):
        return self.source.diagnostics

    def is_split_week(self, week_id: int) -> bool:
        return week_id in self.lattice.split_week_ids

    def ordered_fragments(self, week_id: int) -> tuple[WeekFragment, ...]:
        fragments = self.lattice.fragments_for_week(week_id)
        if not fragments:
            return ()
        side: EdgeSide = fragments[0].side
        order = fragment_display_order(side)
        by_role = {f.role: f for f in fragments}
        return tuple(by_role[role] for role in order if role in by_role)


def apply_swas_v3_ecl(model: SwasWeekModel) -> EclProjectionModel:
    """Build edge fragment lattice over SWAS v1/v2 output without mutating truth."""
    lattice = build_edge_fragment_lattice(model)
    head_splits = sum(
        1 for wid in lattice.split_week_ids if lattice.fragments_for_week(wid)[0].side == "head"
    )
    tail_splits = len(lattice.split_week_ids) - head_splits
    fragment_count = sum(len(fs) for fs in lattice.fragments_by_week.values())

    for week_id in lattice.split_week_ids:
        fragments = lattice.fragments_for_week(week_id)
        lengths = {f.role: f.length for f in fragments}
        side = fragments[0].side
        logger.info(
            "SWAS v3 ECL split week_id=%s side=%s lengths=%s",
            week_id,
            side,
            lengths,
        )

    return EclProjectionModel(
        source=model,
        lattice=lattice,
        diagnostics=EclDiagnostics(
            split_week_ids=lattice.split_week_ids,
            fragment_count=fragment_count,
            head_splits=head_splits,
            tail_splits=tail_splits,
        ),
    )


def build_swas_pipeline_model(
    calendar_days,
    event_graphs,
    *,
    apply_boundary_optimizer: bool = True,
    apply_ecl: bool = True,
) -> EclProjectionModel | SwasWeekModel:
    """SWAS v1 → optional v2 → optional v3 ECL."""
    from CALENDAR.swas_reconciler.week_builder import build_swas_week_model

    model = build_swas_week_model(
        calendar_days,
        event_graphs,
        apply_boundary_optimizer=apply_boundary_optimizer,
    )
    if not apply_ecl:
        return model
    return apply_swas_v3_ecl(model)
