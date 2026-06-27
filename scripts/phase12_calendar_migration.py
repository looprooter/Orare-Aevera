#!/usr/bin/env python3
"""Phase 12 CALENDAR folder reorganization — moves modules and rewrites imports."""

from __future__ import annotations

import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CAL = ROOT / "CALENDAR"

# Import path replacements — longest paths first.
REPLACEMENTS: list[tuple[str, str]] = [
    (
        "CALENDAR._archive.deprecated_reconcilers.swas_v2_boundary_optimizer",
        "CALENDAR._archive.deprecated_reconcilers.swas_v2_boundary_optimizer",
    ),
    (
        "CALENDAR._archive.shadow_audits.shadow_rule_c_exhaustion",
        "CALENDAR._archive.shadow_audits.shadow_rule_c_exhaustion",
    ),
    (
        "CALENDAR._archive.phase11_forensics.phase11_17_production_patch_equivalence_audit",
        "CALENDAR._archive.phase11_forensics.phase11_17_production_patch_equivalence_audit",
    ),
    (
        "CALENDAR._archive.phase11_forensics.phase11_16_rule_c_exhaustion_audit",
        "CALENDAR._archive.phase11_forensics.phase11_16_rule_c_exhaustion_audit",
    ),
    (
        "CALENDAR._archive.phase11_forensics.phase11_15_swas_reconciler_decision_trace",
        "CALENDAR._archive.phase11_forensics.phase11_15_swas_reconciler_decision_trace",
    ),
    (
        "CALENDAR._archive.phase11_forensics.phase11_14_swas_reconciliation_audit",
        "CALENDAR._archive.phase11_forensics.phase11_14_swas_reconciliation_audit",
    ),
    (
        "CALENDAR.swas_reconciler.v2_reconciler",
        "CALENDAR.swas_reconciler.v2_reconciler",
    ),
    (
        "CALENDAR.swas_reconciler.v3_ecl",
        "CALENDAR.swas_reconciler.v3_ecl",
    ),
    (
        "CALENDAR.swas_reconciler.lunar_week_assignment",
        "CALENDAR.swas_reconciler.lunar_week_assignment",
    ),
    (
        "CALENDAR.swas_reconciler.edge_fragment_builder",
        "CALENDAR.swas_reconciler.edge_fragment_builder",
    ),
    (
        "CALENDAR.swas_reconciler.week_builder",
        "CALENDAR.swas_reconciler.week_builder",
    ),
    (
        "CALENDAR.projection.panel_projection",
        "CALENDAR.projection.panel_projection",
    ),
    (
        "CALENDAR.projection.month_projection",
        "CALENDAR.projection.month_projection",
    ),
    (
        "CALENDAR.projection.dynamic_projector",
        "CALENDAR.projection.dynamic_projector",
    ),
    (
        "CALENDAR._archive.synthesizer_shims.partitioning",
        "CALENDAR._archive.synthesizer_shims.partitioning",
    ),
    ("CALENDAR.indexer.calendar", "CALENDAR.indexer.calendar"),
    ("CALENDAR.indexer.dynamic", "CALENDAR.indexer.dynamic"),
    ("CALENDAR.specifier", "CALENDAR.specifier"),
    ("CALENDAR.state", "CALENDAR.state"),
    ("CALENDAR.models", "CALENDAR.models"),
    ("CALENDAR.events.resolver", "CALENDAR.events.resolver"),
    ("CALENDAR.events.graphs", "CALENDAR.events.graphs"),
    ("CALENDAR.events.cycles", "CALENDAR.events.cycles"),
    ("CALENDAR.api", "CALENDAR.api"),
]

MOVES: list[tuple[str, str]] = [
    ("CYCLES", "events/cycles"),
    ("EVENT_RESOLVER", "events/resolver"),
    ("EVENT_GRAPHS", "events/graphs"),
    ("CALENDAR_SPECIFIER", "specifier"),
    ("DYNAMIC_CYCLE_INDEXER", "indexer/dynamic"),
    ("CALENDAR_INDEXER", "indexer/calendar"),
    ("CALENDAR_STATE", "state"),
    ("CALENDAR_MODELS", "models"),
    (
        "CALENDAR_SYNTHESIZER/lunar_week_assignment.py",
        "swas_reconciler/lunar_week_assignment.py",
    ),
    ("CALENDAR_SYNTHESIZER/week_builder.py", "swas_reconciler/week_builder.py"),
    (
        "CALENDAR_SYNTHESIZER/swas_v2_reconciler.py",
        "swas_reconciler/v2_reconciler.py",
    ),
    ("CALENDAR_SYNTHESIZER/swas_v3_ecl.py", "swas_reconciler/v3_ecl.py"),
    (
        "CALENDAR_SYNTHESIZER/edge_fragment_builder.py",
        "swas_reconciler/edge_fragment_builder.py",
    ),
    (
        "CALENDAR_SYNTHESIZER/panel_projection.py",
        "projection/panel_projection.py",
    ),
    (
        "CALENDAR_SYNTHESIZER/month_projection.py",
        "projection/month_projection.py",
    ),
    (
        "CALENDAR_SYNTHESIZER/projector.py",
        "projection/dynamic_projector.py",
    ),
    (
        "CALENDAR_SYNTHESIZER/swas_v2_boundary_optimizer.py",
        "_archive/deprecated_reconcilers/swas_v2_boundary_optimizer.py",
    ),
    (
        "CALENDAR_SYNTHESIZER/partitioning.py",
        "_archive/synthesizer_shims/partitioning.py",
    ),
    (
        "validation/shadow_rule_c_exhaustion.py",
        "_archive/shadow_audits/shadow_rule_c_exhaustion.py",
    ),
    (
        "validation/phase11_14_swas_reconciliation_audit.py",
        "_archive/phase11_forensics/phase11_14_swas_reconciliation_audit.py",
    ),
    (
        "validation/phase11_15_swas_reconciler_decision_trace.py",
        "_archive/phase11_forensics/phase11_15_swas_reconciler_decision_trace.py",
    ),
    (
        "validation/phase11_16_rule_c_exhaustion_audit.py",
        "_archive/phase11_forensics/phase11_16_rule_c_exhaustion_audit.py",
    ),
    (
        "validation/phase11_17_production_patch_equivalence_audit.py",
        "_archive/phase11_forensics/phase11_17_production_patch_equivalence_audit.py",
    ),
]

ARCHIVE_SHIMS = [
    (
        "validation/phase11_14_swas_reconciliation_audit.py",
        "CALENDAR._archive.phase11_forensics.phase11_14_swas_reconciliation_audit",
    ),
    (
        "validation/phase11_15_swas_reconciler_decision_trace.py",
        "CALENDAR._archive.phase11_forensics.phase11_15_swas_reconciler_decision_trace",
    ),
    (
        "validation/phase11_16_rule_c_exhaustion_audit.py",
        "CALENDAR._archive.phase11_forensics.phase11_16_rule_c_exhaustion_audit",
    ),
    (
        "validation/phase11_17_production_patch_equivalence_audit.py",
        "CALENDAR._archive.phase11_forensics.phase11_17_production_patch_equivalence_audit",
    ),
    (
        "validation/shadow_rule_c_exhaustion.py",
        "CALENDAR._archive.shadow_audits.shadow_rule_c_exhaustion",
    ),
]


def move_tree(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists():
        shutil.rmtree(dst)
    shutil.move(str(src), str(dst))


def move_tree_case_safe(src: Path, dst: Path) -> None:
    """Windows: API and api are the same path — use a temp hop."""
    if src.resolve() == dst.resolve():
        return
    if dst.exists() and src.exists() and src.is_dir() and dst.is_dir():
        # merge contents when case-only rename on case-insensitive FS
        for child in src.iterdir():
            target = dst / child.name
            if target.exists():
                if target.is_dir():
                    shutil.rmtree(target)
                else:
                    target.unlink()
            shutil.move(str(child), str(target))
        src.rmdir()
        return
    move_tree(src, dst)


def move_file(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists():
        dst.unlink()
    shutil.move(str(src), str(dst))


def apply_replacements(text: str) -> str:
    for old, new in REPLACEMENTS:
        text = text.replace(old, new)
    return text


def rewrite_py_files() -> None:
    targets = [
        ROOT / "CALENDAR",
        ROOT / "tests",
        ROOT / "scripts",
        ROOT / "AstroApp",
        ROOT / "api",
        ROOT / "CALENDAR_UI_GRID_ADAPTER",
        ROOT / "DIVINATION",
    ]
    for base in targets:
        if not base.exists():
            continue
        for path in base.rglob("*.py"):
            original = path.read_text(encoding="utf-8")
            updated = apply_replacements(original)
            if updated != original:
                path.write_text(updated, encoding="utf-8")


def write_panel_lookup() -> None:
    content = '''"""Panel visibility lookups — projection layer (Phase 12)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from CALENDAR.indexer.calendar.instances import CalendarDayInstance, CalendarRegistry
from CALENDAR.projection.panel_projection import (
    build_panel_projection,
    calendar_days_for_panel as _days_for_panel,
    panel_role_for_day as _role_for_day,
)

if TYPE_CHECKING:
    from collections.abc import Mapping

    from CALENDAR.events.resolver.event_definition import BoundaryEvent


def _zodiac_window_indices(calendar_registry: CalendarRegistry) -> tuple[int, ...]:
    return tuple(sorted({d.zodiac_window_index for d in calendar_registry.calendar_days}))


def calendar_days_for_panel(
    calendar_registry: CalendarRegistry,
    zodiac_window_index: int,
    event_graphs: Mapping[str, tuple[BoundaryEvent, ...]],
) -> tuple[CalendarDayInstance, ...]:
    """Panel visibility from SWAS week cohabitation (projection layer)."""
    projection = build_panel_projection(
        calendar_registry,
        _zodiac_window_indices(calendar_registry),
        event_graphs,
    )
    return _days_for_panel(calendar_registry, zodiac_window_index, projection)


def panel_role_for_day(
    day: CalendarDayInstance,
    zodiac_window_index: int,
    *,
    calendar_registry: CalendarRegistry | None = None,
    event_graphs: Mapping[str, tuple[BoundaryEvent, ...]] | None = None,
) -> str | None:
    """Panel role from SWAS projection (projection layer)."""
    if calendar_registry is None or event_graphs is None:
        return None
    projection = build_panel_projection(
        calendar_registry,
        _zodiac_window_indices(calendar_registry),
        event_graphs,
    )
    return _role_for_day(day, zodiac_window_index, projection)
'''
    path = CAL / "projection" / "panel_lookup.py"
    path.write_text(content, encoding="utf-8")


def write_indexer_lookup() -> None:
    content = '''"""Calendar registry lookups — indexer truth only (Phase 12)."""

from __future__ import annotations

from CALENDAR.indexer.calendar.instances import (
    CalendarDayInstance,
    CalendarRegistry,
    EpochSegmentInstance,
)


def epoch_segment_at(
    calendar_registry: CalendarRegistry,
    mayan_atomic_s: float,
) -> EpochSegmentInstance | None:
    seg = calendar_registry.epoch_segment
    if seg is None:
        return None
    if seg.start_mayan_atomic_s <= mayan_atomic_s < seg.end_mayan_atomic_s:
        return seg
    return None


def calendar_days_for_window(
    calendar_registry: CalendarRegistry,
    zodiac_window_index: int,
) -> tuple[CalendarDayInstance, ...]:
    return tuple(
        d
        for d in calendar_registry.calendar_days
        if d.zodiac_window_index == zodiac_window_index
    )


def calendar_day_containing(
    calendar_registry: CalendarRegistry,
    mayan_atomic_s: float,
) -> CalendarDayInstance | None:
    for day in calendar_registry.calendar_days:
        if day.start_mayan_atomic_s <= mayan_atomic_s < day.end_mayan_atomic_s:
            return day
    return None
'''
    (CAL / "indexer" / "calendar" / "lookup.py").write_text(content, encoding="utf-8")


def write_package_inits() -> None:
    packages = {
        "events": '''"""Event pipeline — cycle definitions → resolver → graphs."""

from CALENDAR.events import cycles, graphs, resolver

__all__ = ["cycles", "graphs", "resolver"]
''',
        "events/cycles": None,  # keep existing __init__ after move
        "indexer": '''"""Indexer truth layer — dynamic cycle registry + calendar structure."""

from CALENDAR.indexer.calendar.indexer import CalendarIndexer
from CALENDAR.indexer.dynamic.indexer import DynamicCycleIndexer

__all__ = ["CalendarIndexer", "DynamicCycleIndexer"]
''',
        "swas_reconciler": '''"""SWAS reconciler layer — v1 partition, v2 Rules B/C/D, v3 ECL."""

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
''',
        "projection": '''"""Projection layer — panel/month views and dynamic structure projector."""

from CALENDAR.projection.dynamic_projector import CalendarProjector, CalendarStructure
from CALENDAR.projection.month_projection import (
    LunarPanelRow,
    MonthProjection,
    build_lunar_panel_rows,
    build_month_projection,
)
from CALENDAR.projection.panel_lookup import calendar_days_for_panel, panel_role_for_day
from CALENDAR.projection.panel_projection import (
    DayPanelProjection,
    PanelProjectionMap,
    build_panel_projection,
)

__all__ = [
    "CalendarProjector",
    "CalendarStructure",
    "DayPanelProjection",
    "LunarPanelRow",
    "MonthProjection",
    "PanelProjectionMap",
    "build_lunar_panel_rows",
    "build_month_projection",
    "build_panel_projection",
    "calendar_days_for_panel",
    "panel_role_for_day",
]
''',
        "_archive": '"""Archived modules — forensic trace only, not production path."""\n',
    }
    for rel, content in packages.items():
        if content is None:
            continue
        path = CAL / rel.replace("/", "\\") if False else CAL / rel
        init = path / "__init__.py"
        init.parent.mkdir(parents=True, exist_ok=True)
        if not init.exists() or rel in ("events", "indexer", "swas_reconciler", "projection", "_archive"):
            init.write_text(content, encoding="utf-8")


def write_legacy_shims() -> None:
    """Thin compatibility shims at pre-Phase-12 import paths."""

    def shim_pkg(name: str, target: str, exports: str | None = None) -> None:
        pkg_dir = CAL / name
        pkg_dir.mkdir(parents=True, exist_ok=True)
        body = f'"""Compatibility shim — use {target} (Phase 12)."""\n'
        if exports:
            body += exports
        else:
            body += f"from {target} import *  # noqa: F403\n"
        (pkg_dir / "__init__.py").write_text(body, encoding="utf-8")

    # Directory shims — re-export entire packages
    dir_shims = [
        ("CYCLES", "CALENDAR.events.cycles"),
        ("EVENT_RESOLVER", "CALENDAR.events.resolver"),
        ("EVENT_GRAPHS", "CALENDAR.events.graphs"),
        ("CALENDAR_SPECIFIER", "CALENDAR.specifier"),
        ("DYNAMIC_CYCLE_INDEXER", "CALENDAR.indexer.dynamic"),
        ("CALENDAR_STATE", "CALENDAR.state"),
        ("CALENDAR_MODELS", "CALENDAR.models"),
        ("API", "CALENDAR.api"),
    ]
    for old, new in dir_shims:
        shim_pkg(old, new)

    # CALENDAR_INDEXER — preserve lazy __getattr__ pattern
    indexer_shim = CAL / "CALENDAR_INDEXER" / "__init__.py"
    indexer_shim.parent.mkdir(parents=True, exist_ok=True)
    indexer_shim.write_text(
        (CAL / "indexer" / "calendar" / "__init__.py").read_text(encoding="utf-8")
        if (CAL / "indexer" / "calendar" / "__init__.py").exists()
        else "",
        encoding="utf-8",
    )
    # Patch indexer shim to use new paths in lazy loader
    text = indexer_shim.read_text(encoding="utf-8")
    text = apply_replacements(text)
    # Panel lookups delegate to projection layer
    text = text.replace(
        'from CALENDAR.indexer.calendar.lookup import calendar_days_for_panel',
        'from CALENDAR.projection.panel_lookup import calendar_days_for_panel',
    )
    text = text.replace(
        'from CALENDAR.indexer.calendar.lookup import panel_role_for_day',
        'from CALENDAR.projection.panel_lookup import panel_role_for_day',
    )
    indexer_shim.write_text(text, encoding="utf-8")

    # Per-module shims for moved synthesizer files
    synth_shims = {
        "lunar_week_assignment.py": "CALENDAR.swas_reconciler.lunar_week_assignment",
        "week_builder.py": "CALENDAR.swas_reconciler.week_builder",
        "swas_v2_reconciler.py": "CALENDAR.swas_reconciler.v2_reconciler",
        "swas_v3_ecl.py": "CALENDAR.swas_reconciler.v3_ecl",
        "edge_fragment_builder.py": "CALENDAR.swas_reconciler.edge_fragment_builder",
        "panel_projection.py": "CALENDAR.projection.panel_projection",
        "month_projection.py": "CALENDAR.projection.month_projection",
        "projector.py": "CALENDAR.projection.dynamic_projector",
        "partitioning.py": "CALENDAR._archive.synthesizer_shims.partitioning",
        "swas_v2_boundary_optimizer.py": (
            "CALENDAR._archive.deprecated_reconcilers.swas_v2_boundary_optimizer"
        ),
    }
    synth_dir = CAL / "CALENDAR_SYNTHESIZER"
    synth_dir.mkdir(parents=True, exist_ok=True)
    for fname, target in synth_shims.items():
        (synth_dir / fname).write_text(
            f'"""Compatibility shim — use {target} (Phase 12)."""\n'
            f"from {target} import *  # noqa: F403\n",
            encoding="utf-8",
        )

    # CALENDAR_SYNTHESIZER __init__ — re-export from new layers
    synth_init = '''"""Compatibility shim — CALENDAR.swas_reconciler + CALENDAR.projection (Phase 12)."""

from CALENDAR._archive.deprecated_reconcilers.swas_v2_boundary_optimizer import (
    OptimizedWeek,
    SwasV2Diagnostics,
    apply_swas_v2_boundary_optimizer,
)
from CALENDAR._archive.synthesizer_shims.partitioning import EventInterval, partition_events
from CALENDAR.projection.dynamic_projector import CalendarProjector, CalendarStructure
from CALENDAR.projection.month_projection import (
    LunarPanelRow,
    MonthProjection,
    build_lunar_panel_rows,
    build_month_projection,
)
from CALENDAR.projection.panel_projection import (
    DayPanelProjection,
    PanelProjectionMap,
    build_panel_projection,
    calendar_days_for_panel,
    panel_role_for_day,
)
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
    "CalendarProjector",
    "CalendarStructure",
    "DayPanelProjection",
    "EventInterval",
    "LunarPanelRow",
    "LunarWeek",
    "OptimizedWeek",
    "MonthProjection",
    "PanelProjectionMap",
    "PhaseAnchor",
    "SiDayAssignment",
    "SwasAssignmentDiagnostics",
    "SwasV2Diagnostics",
    "SwasWeekModel",
    "EclDiagnostics",
    "EclProjectionModel",
    "EdgeFragmentLattice",
    "EdgeHorizonWeek",
    "ReconciliationResult",
    "WeekFragment",
    "SWASV2Reconciler",
    "TransferLog",
    "apply_swas_v2_boundary_optimizer",
    "apply_swas_v2_reconciliation",
    "apply_swas_v3_ecl",
    "build_edge_fragment_lattice",
    "build_swas_pipeline_model",
    "assign_si_days_nearest_anchor",
    "build_lunar_panel_rows",
    "build_month_projection",
    "build_panel_projection",
    "build_swas_week_model",
    "calendar_days_for_panel",
    "nearest_phase_anchor",
    "panel_role_for_day",
    "partition_events",
    "phase_anchors_from_event_graphs",
    "reconstruct_assignment_from_geometry",
    "si_day_center",
    "swas_position_for_day",
    "swas_week_for_day",
]
'''
    (synth_dir / "__init__.py").write_text(synth_init, encoding="utf-8")

    # lookup shim — canonical from indexer + panel from projection
    lookup_shim = '''"""Compatibility shim — indexer lookups + projection panel_lookup (Phase 12)."""

from CALENDAR.indexer.calendar.lookup import (
    calendar_day_containing,
    calendar_days_for_window,
    epoch_segment_at,
)
from CALENDAR.projection.panel_lookup import calendar_days_for_panel, panel_role_for_day

__all__ = [
    "calendar_day_containing",
    "calendar_days_for_panel",
    "calendar_days_for_window",
    "epoch_segment_at",
    "panel_role_for_day",
]
'''
    (CAL / "CALENDAR_INDEXER" / "lookup.py").write_text(lookup_shim, encoding="utf-8")

    # Copy remaining indexer modules as shims
    cal_indexer_src = CAL / "indexer" / "calendar"
    cal_indexer_shim = CAL / "CALENDAR_INDEXER"
    for py in cal_indexer_src.glob("*.py"):
        if py.name in ("__init__.py", "lookup.py"):
            continue
        target = f"CALENDAR.indexer.calendar.{py.stem}"
        (cal_indexer_shim / py.name).write_text(
            f'"""Compatibility shim — use {target} (Phase 12)."""\n'
            f"from {target} import *  # noqa: F403\n",
            encoding="utf-8",
        )

    # Archive validation shims
    for rel, target in ARCHIVE_SHIMS:
        path = CAL / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        mod = target.split(".")[-1]
        path.write_text(
            f'"""Compatibility shim — use {target} (Phase 12)."""\n'
            f"from {target} import *  # noqa: F403\n",
            encoding="utf-8",
        )

    # _archive package inits
    for sub in (
        "deprecated_reconcilers",
        "synthesizer_shims",
        "shadow_audits",
        "phase11_forensics",
    ):
        p = CAL / "_archive" / sub
        p.mkdir(parents=True, exist_ok=True)
        if not (p / "__init__.py").exists():
            (p / "__init__.py").write_text(
                f'"""CALENDAR._archive.{sub} — forensic / deprecated modules."""\n',
                encoding="utf-8",
            )


def update_indexer_calendar_init() -> None:
    """Point lazy panel exports at projection.panel_lookup."""
    init_path = CAL / "indexer" / "calendar" / "__init__.py"
    if not init_path.exists():
        return
    text = init_path.read_text(encoding="utf-8")
    text = text.replace(
        "from CALENDAR.indexer.calendar.lookup import calendar_days_for_panel",
        "from CALENDAR.projection.panel_lookup import calendar_days_for_panel",
    )
    text = text.replace(
        "from CALENDAR.indexer.calendar.lookup import panel_role_for_day",
        "from CALENDAR.projection.panel_lookup import panel_role_for_day",
    )
    init_path.write_text(text, encoding="utf-8")


def main() -> None:
    # 1. Move directories (whole trees)
    for src_rel, dst_rel in MOVES:
        src = CAL / src_rel
        dst = CAL / dst_rel
        if src.is_dir():
            move_tree_case_safe(src, dst)
            print(f"MOVED DIR {src_rel} -> {dst_rel}")
        else:
            move_file(src, dst)
            print(f"MOVED FILE {src_rel} -> {dst_rel}")

    # 2. Rewrite imports across codebase
    rewrite_py_files()
    print("REWRITTEN imports")

    # 3. Fix indexer lookup (canonical only) + panel_lookup
    write_indexer_lookup()
    write_panel_lookup()
    print("WROTE panel_lookup + indexer lookup")

    # 4. Package __init__ files
    write_package_inits()
    update_indexer_calendar_init()
    print("WROTE package inits")

    # 5. Legacy shims at old paths
    write_legacy_shims()
    print("WROTE legacy shims")


if __name__ == "__main__":
    main()
