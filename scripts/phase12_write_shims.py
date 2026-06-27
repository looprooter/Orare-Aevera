#!/usr/bin/env python3
"""Write Phase 12 compatibility shims at legacy import paths."""

from __future__ import annotations

from pathlib import Path

CAL = Path(__file__).resolve().parents[1] / "CALENDAR"

DIR_SHIMS = [
    ("CYCLES", "CALENDAR.events.cycles"),
    ("EVENT_RESOLVER", "CALENDAR.events.resolver"),
    ("EVENT_GRAPHS", "CALENDAR.events.graphs"),
    ("CALENDAR_SPECIFIER", "CALENDAR.specifier"),
    ("DYNAMIC_CYCLE_INDEXER", "CALENDAR.indexer.dynamic"),
    ("CALENDAR_STATE", "CALENDAR.state"),
    ("CALENDAR_MODELS", "CALENDAR.models"),
]

SYNTH_SHIMS = {
    "lunar_week_assignment.py": "CALENDAR.swas_reconciler.lunar_week_assignment",
    "week_builder.py": "CALENDAR.swas_reconciler.week_builder",
    "swas_v2_reconciler.py": "CALENDAR.swas_reconciler.v2_reconciler",
    "swas_v3_ecl.py": "CALENDAR.swas_reconciler.v3_ecl",
    "edge_fragment_builder.py": "CALENDAR.swas_reconciler.edge_fragment_builder",
    "panel_projection.py": "CALENDAR.projection.panel_projection",
    "month_projection.py": "CALENDAR.projection.month_projection",
    "projector.py": "CALENDAR.projection.dynamic_projector",
    "partitioning.py": "CALENDAR._archive.synthesizer_shims.partitioning",
    "swas_v2_boundary_optimizer.py": "CALENDAR._archive.deprecated_reconcilers.swas_v2_boundary_optimizer",
}

ARCHIVE_SHIMS = [
    ("validation/phase11_14_swas_reconciliation_audit.py", "CALENDAR._archive.phase11_forensics.phase11_14_swas_reconciliation_audit"),
    ("validation/phase11_15_swas_reconciler_decision_trace.py", "CALENDAR._archive.phase11_forensics.phase11_15_swas_reconciler_decision_trace"),
    ("validation/phase11_16_rule_c_exhaustion_audit.py", "CALENDAR._archive.phase11_forensics.phase11_16_rule_c_exhaustion_audit"),
    ("validation/phase11_17_production_patch_equivalence_audit.py", "CALENDAR._archive.phase11_forensics.phase11_17_production_patch_equivalence_audit"),
    ("validation/shadow_rule_c_exhaustion.py", "CALENDAR._archive.shadow_audits.shadow_rule_c_exhaustion"),
]


def shim_module(target: str) -> str:
    return (
        f'"""Compatibility shim — use {target} (Phase 12)."""\n'
        f"from {target} import *  # noqa: F403\n"
    )


def main() -> None:
    for old, new in DIR_SHIMS:
        pkg = CAL / old
        pkg.mkdir(parents=True, exist_ok=True)
        (pkg / "__init__.py").write_text(
            f'"""Compatibility shim — use {new} (Phase 12)."""\n'
            f"from {new} import *  # noqa: F403\n",
            encoding="utf-8",
        )

    # CALENDAR_INDEXER shim package
    ci = CAL / "CALENDAR_INDEXER"
    ci.mkdir(parents=True, exist_ok=True)
    (ci / "__init__.py").write_text(
        (CAL / "indexer" / "calendar" / "__init__.py").read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    (ci / "lookup.py").write_text(
        '''"""Compatibility shim — indexer lookups + projection panel_lookup (Phase 12)."""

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
''',
        encoding="utf-8",
    )
    for py in (CAL / "indexer" / "calendar").glob("*.py"):
        if py.name in ("__init__.py", "lookup.py"):
            continue
        target = f"CALENDAR.indexer.calendar.{py.stem}"
        (ci / py.name).write_text(shim_module(target), encoding="utf-8")

    synth = CAL / "CALENDAR_SYNTHESIZER"
    synth.mkdir(parents=True, exist_ok=True)
    for fname, target in SYNTH_SHIMS.items():
        (synth / fname).write_text(shim_module(target), encoding="utf-8")

    models_init = CAL / "models" / "__init__.py"
    if not models_init.exists():
        models_init.parent.mkdir(parents=True, exist_ok=True)
        models_init.write_text(
            '''"""Calendar model orchestrators."""

from CALENDAR.models.calendar_live import CALENDAR_MODEL_ID, COSMOLOGY_VERSION, CalendarV1Builder

__all__ = ["CALENDAR_MODEL_ID", "COSMOLOGY_VERSION", "CalendarV1Builder"]
''',
            encoding="utf-8",
        )

    synth_init = CAL / "CALENDAR_SYNTHESIZER" / "__init__.py"
    if synth_init.exists():
        pass  # preserve hand-maintained barrel; per-file shims above are regenerated
    else:
        synth_init.write_text(
            (CAL / "swas_reconciler" / "__init__.py").read_text(encoding="utf-8"),
            encoding="utf-8",
        )

    for rel, target in ARCHIVE_SHIMS:
        path = CAL / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(shim_module(target), encoding="utf-8")

    for sub in ("deprecated_reconcilers", "synthesizer_shims", "shadow_audits", "phase11_forensics"):
        p = CAL / "_archive" / sub
        p.mkdir(parents=True, exist_ok=True)
        if not (p / "__init__.py").exists():
            (p / "__init__.py").write_text(
                f'"""CALENDAR._archive.{sub}"""\n',
                encoding="utf-8",
            )

    print("Shims written")


if __name__ == "__main__":
    main()
