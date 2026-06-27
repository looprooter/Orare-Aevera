"""SWAS reconciler layer — v1 partition, v2 Rules B/C/D, v3 ECL."""

from CALENDAR.swas_reconciler.edge_fragment_builder import (
    EdgeFragmentLattice,
    WeekFragment,
    build_edge_fragment_lattice,
)
from CALENDAR.swas_reconciler.lunar_week_assignment import (
    PhaseAnchor,
    SiDayAssignment,
    SwasAssignmentDiagnostics,
    assign_si_days_nearest_anchor,
    nearest_phase_anchor,
    phase_anchors_from_event_graphs,
    reconstruct_assignment_from_geometry,
    si_day_center,
)
from CALENDAR.swas_reconciler.v2_reconciler import (
    EdgeHorizonWeek,
    ReconciliationResult,
    SWASV2Reconciler,
    TransferLog,
    apply_swas_v2_reconciliation,
)
from CALENDAR.swas_reconciler.v3_ecl import (
    EclDiagnostics,
    EclProjectionModel,
    apply_swas_v3_ecl,
    build_swas_pipeline_model,
)
from CALENDAR.swas_reconciler.week_builder import (
    LunarWeek,
    SwasWeekModel,
    build_swas_week_model,
    swas_position_for_day,
    swas_week_for_day,
)

__all__ = [
    "EdgeFragmentLattice",
    "EdgeHorizonWeek",
    "EclDiagnostics",
    "EclProjectionModel",
    "LunarWeek",
    "PhaseAnchor",
    "ReconciliationResult",
    "SWASV2Reconciler",
    "SiDayAssignment",
    "SwasAssignmentDiagnostics",
    "SwasWeekModel",
    "TransferLog",
    "WeekFragment",
    "apply_swas_v2_reconciliation",
    "apply_swas_v3_ecl",
    "assign_si_days_nearest_anchor",
    "build_edge_fragment_lattice",
    "build_swas_pipeline_model",
    "build_swas_week_model",
    "nearest_phase_anchor",
    "phase_anchors_from_event_graphs",
    "reconstruct_assignment_from_geometry",
    "si_day_center",
    "swas_position_for_day",
    "swas_week_for_day",
]
