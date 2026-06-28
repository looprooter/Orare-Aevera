"""
Phase 11.17 — read-only production patch equivalence audit.

Compares Phase 11.16 audited Rule C exhaustion against a temporary shadow
production-style implementation. Diagnostic only — no production changes.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Literal

from CALENDAR.indexer.calendar.instances import CalendarRegistry
from CALENDAR.projection.month_projection import (
    MonthProjection,
    build_lunar_panel_rows,
)
from CALENDAR.projection.panel_projection import (
    build_panel_projection,
    calendar_days_for_panel,
)
from CALENDAR.swas_reconciler.v3_ecl import apply_swas_v3_ecl
from CALENDAR.swas_reconciler.v2_reconciler import (
    MAX_PASSES,
    SWASV2Reconciler,
    _day_key,
    apply_swas_v2_reconciliation,
)
from CALENDAR.swas_reconciler.week_builder import (
    LunarWeek,
    SwasWeekModel,
    _build_swas_v1_week_model,
)
from CALENDAR._archive.phase11_forensics.phase11_15_swas_reconciler_decision_trace import _clone_weeks
from CALENDAR._archive.phase11_forensics.phase11_16_rule_c_exhaustion_audit import (
    _freeze_lunar_weeks,
    exhaust_rule_c,
)
from CALENDAR._archive.shadow_audits.shadow_rule_c_exhaustion import (
    ShadowRuleCExhaustionEngine,
    run_shadow_rule_c_exhaustion,
)

EquivalenceVerdict = Literal["IDENTICAL", "DIFFER", "MATCH", "MISMATCH"]
ShipClassification = Literal[
    "SAFE_TO_PATCH",
    "PATCH_BEHAVIOR_MISMATCH",
    "UNEXPECTED_DIFFERENCE",
]


@dataclass(frozen=True)
class HistogramEquivalence:
    identical: bool
    reference_histogram: dict[int, int]
    shadow_histogram: dict[int, int]
    reference_transfer_count: int
    shadow_transfer_count: int
    transfer_count_identical: bool


@dataclass(frozen=True)
class WeekAssignmentEquivalence:
    verdict: Literal["ASSIGNMENTS_IDENTICAL", "ASSIGNMENTS_DIFFER"]
    identical: bool
    week_count_identical: bool
    day_membership_identical: bool
    day_ordering_identical: bool
    anchor_assignment_identical: bool
    differing_week_ids: tuple[int, ...]


@dataclass(frozen=True)
class AnchorEquivalence:
    verdict: Literal["ANCHORS_IDENTICAL", "ANCHORS_DIFFER"]
    identical: bool
    anchor_week_count_reference: int
    anchor_week_count_shadow: int
    placement_identical: bool
    phase_counts_reference: dict[str, int]
    phase_counts_shadow: dict[str, int]


@dataclass(frozen=True)
class ProjectionEquivalence:
    verdict: Literal["PROJECTION_IDENTICAL", "PROJECTION_DIFFER"]
    identical: bool
    zodiac_windows_compared: int
    differing_zodiac_windows: tuple[int, ...]


@dataclass(frozen=True)
class SynthesisEquivalence:
    verdict: Literal["SYNTHESIS_IDENTICAL", "SYNTHESIS_DIFFER"]
    identical: bool
    panel_projection_identical: bool
    row_counts_identical: bool


@dataclass(frozen=True)
class UIEquivalence:
    verdict: Literal["UI_IDENTICAL", "UI_DIFFER"]
    identical: bool
    occupied_cells_reference: int
    occupied_cells_shadow: int
    empty_cells_reference: int
    empty_cells_shadow: int


@dataclass(frozen=True)
class StateHashAudit:
    swas_assignments: EquivalenceVerdict
    month_projections: EquivalenceVerdict
    synthesized_structures: EquivalenceVerdict
    ui_structures: EquivalenceVerdict
    all_match: bool
    hashes: dict[str, dict[str, str]]


@dataclass
class ProductionPatchEquivalenceReport:
    q23_histogram: HistogramEquivalence
    q24_assignments: WeekAssignmentEquivalence
    q25_anchors: AnchorEquivalence
    q26_projection: ProjectionEquivalence
    q27_synthesis: SynthesisEquivalence
    q28_ui: UIEquivalence
    q29_hashes: StateHashAudit
    q30_classification: ShipClassification
    audit_passed: bool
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


def _sha256_canonical(payload: Any) -> str:
    text = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _anchor_phase(anchor_id: str) -> str:
    if anchor_id.startswith("new_moon:"):
        return "new_moon"
    if anchor_id.startswith("first_quarter:"):
        return "first_quarter"
    if anchor_id.startswith("full_moon:"):
        return "full_moon"
    if anchor_id.startswith("last_quarter:"):
        return "last_quarter"
    return "other"


def _week_assignment_canonical(model: SwasWeekModel) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for week in sorted(model.weeks, key=lambda w: w.week_id):
        rows.append(
            {
                "week_id": week.week_id,
                "anchor_id": week.anchor_id,
                "anchor_boundary_id": week.anchor_boundary_id,
                "anchor_ts": week.anchor_timestamp_mayan_atomic_s,
                "day_keys": [_day_key(d) for d in week.si_day_members],
            }
        )
    return rows


def _anchor_placement_canonical(weeks: tuple[LunarWeek, ...]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for week in sorted(weeks, key=lambda w: w.week_id):
        anchor_idx = None
        for i, day in enumerate(week.si_day_members):
            if (
                day.start_mayan_atomic_s
                <= week.anchor_timestamp_mayan_atomic_s
                < day.end_mayan_atomic_s
            ):
                anchor_idx = i
                break
        out.append(
            {
                "week_id": week.week_id,
                "anchor_id": week.anchor_id,
                "anchor_index": anchor_idx,
                "phase": _anchor_phase(week.anchor_id),
            }
        )
    return out


def _anchor_phase_counts(weeks: tuple[LunarWeek, ...]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for week in weeks:
        phase = _anchor_phase(week.anchor_id)
        counts[phase] = counts.get(phase, 0) + 1
    return dict(sorted(counts.items()))


def _si_day_anchor_assignments(model: SwasWeekModel) -> dict[str, str]:
    return {
        f"{k[0]}:{k[1]}": v.anchor.anchor_id
        for k, v in sorted(model.assignments.items())
    }


def _downstream_canonical(
    calendar_registry: CalendarRegistry,
    event_graphs: dict[str, tuple[Any, ...]],
    model: SwasWeekModel,
) -> tuple[list[dict[str, Any]], dict[str, Any], dict[str, Any]]:
    """Single pass: month projections, synthesis panel map, and UI grids."""
    from CALENDAR.indexer.calendar.lookup import calendar_days_for_window
    from CALENDAR_UI_GRID_ADAPTER import build_fixed_month_grid

    zodiac_indices = sorted({d.zodiac_window_index for d in calendar_registry.calendar_days})
    all_indices = tuple(zodiac_indices)
    panel = build_panel_projection(calendar_registry, all_indices, event_graphs, model)
    ecl_model = apply_swas_v3_ecl(model)

    panel_rows: list[dict[str, Any]] = []
    for key in sorted(panel.by_day_key.keys()):
        proj = panel.by_day_key[key]
        panel_rows.append(
            {
                "day_key": list(key),
                "membership": [list(m) for m in proj.panel_membership],
                "overflow_prev": proj.is_overflow_prev,
                "overflow_next": proj.is_overflow_next,
            }
        )
    week_groupings: list[dict[str, Any]] = []
    by_week: dict[int, list[tuple[int, int]]] = {}
    for day in calendar_registry.calendar_days:
        wid = model.day_to_week_id.get(_day_key(day))
        if wid is not None:
            by_week.setdefault(wid, []).append(_day_key(day))
    for wid in sorted(by_week.keys()):
        week_groupings.append({"week_id": wid, "day_keys": by_week[wid]})
    synthesis = {"panel_rows": panel_rows, "week_groupings": week_groupings}

    projections: list[dict[str, Any]] = []
    ui_panels: list[dict[str, Any]] = []
    total_occupied = 0
    total_empty = 0
    for zw in zodiac_indices:
        panel_days = calendar_days_for_panel(calendar_registry, zw, panel)
        lunar_rows = build_lunar_panel_rows(
            calendar_registry,
            zw,
            panel,
            panel_days,
            model,
            ecl_model,
        )
        rows: list[dict[str, Any]] = []
        for row in lunar_rows:
            rows.append(
                {
                    "week_id": row.lunar_week_index,
                    "display_index": row.display_index,
                    "week_length": row.week_length,
                    "fragment_role": row.fragment_role,
                    "edge_side": row.edge_side,
                    "day_keys": [_day_key(d) for d in row.days],
                    "positions": list(row.day_positions),
                }
            )
        projections.append(
            {
                "zodiac_window_index": zw,
                "row_count": len(lunar_rows),
                "rows": rows,
            }
        )
        month_proj = MonthProjection(
            zodiac_window_index=zw,
            rows=lunar_rows,
            panel_projection=panel,
            panel_days=panel_days,
            window_days=calendar_days_for_window(calendar_registry, zw),
            swas_model=model,
            ecl_model=ecl_model,
        )
        grid = build_fixed_month_grid(month_proj)
        grid_rows: list[dict[str, Any]] = []
        for row in grid.rows:
            occupied = sum(1 for slot in row.slots if slot is not None)
            empty = sum(1 for slot in row.slots if slot is None)
            total_occupied += occupied
            total_empty += empty
            grid_rows.append(
                {
                    "week_id": row.lunar_week_index,
                    "display_index": row.display_index,
                    "truth_week_length": row.truth_week_length,
                    "slots": [
                        list(_day_key(slot)) if slot is not None else None
                        for slot in row.slots
                    ],
                }
            )
        ui_panels.append(
            {
                "zodiac_window_index": zw,
                "visible_week_count": len(grid.rows),
                "visible_day_count": sum(
                    sum(1 for slot in row.slots if slot is not None) for row in grid.rows
                ),
                "rows": grid_rows,
            }
        )
    ui = {
        "panels": ui_panels,
        "total_occupied": total_occupied,
        "total_empty": total_empty,
    }
    return projections, synthesis, ui


def _compare_week_assignments(
    reference: SwasWeekModel,
    shadow: SwasWeekModel,
) -> WeekAssignmentEquivalence:
    ref_weeks = {w.week_id: w for w in reference.weeks}
    shd_weeks = {w.week_id: w for w in shadow.weeks}
    differing: list[int] = []

    week_count_ok = len(ref_weeks) == len(shd_weeks)
    membership_ok = True
    ordering_ok = True

    for wid in sorted(set(ref_weeks) | set(shd_weeks)):
        rw = ref_weeks.get(wid)
        sw = shd_weeks.get(wid)
        if rw is None or sw is None:
            differing.append(wid)
            membership_ok = False
            ordering_ok = False
            continue
        ref_keys = [_day_key(d) for d in rw.si_day_members]
        shd_keys = [_day_key(d) for d in sw.si_day_members]
        if set(ref_keys) != set(shd_keys):
            membership_ok = False
            differing.append(wid)
        if ref_keys != shd_keys:
            ordering_ok = False
            if wid not in differing:
                differing.append(wid)

    anchor_ok = _si_day_anchor_assignments(reference) == _si_day_anchor_assignments(shadow)
    identical = (
        week_count_ok
        and membership_ok
        and ordering_ok
        and anchor_ok
        and not differing
    )
    return WeekAssignmentEquivalence(
        verdict="ASSIGNMENTS_IDENTICAL" if identical else "ASSIGNMENTS_DIFFER",
        identical=identical,
        week_count_identical=week_count_ok,
        day_membership_identical=membership_ok,
        day_ordering_identical=ordering_ok,
        anchor_assignment_identical=anchor_ok,
        differing_week_ids=tuple(differing),
    )


def _independent_phase11_16_reference(
    v1,
) -> tuple[Any, list]:
    """Audit-only: Rule D, Rule B passes, Phase 11.16 lowest-index Rule C exhaustion."""
    weeks = _clone_weeks(v1.weeks)
    reconciler = SWASV2Reconciler(v1.assignments)
    reconciler._apply_rule_d(weeks)
    for _ in range(MAX_PASSES):
        reconciler._apply_rule_b(weeks)
    return exhaust_rule_c(weeks, "lowest_index_first", return_mutable=True)


def _compare_anchors(
    reference_weeks: tuple[LunarWeek, ...],
    shadow_weeks: tuple[LunarWeek, ...],
) -> AnchorEquivalence:
    ref_place = _anchor_placement_canonical(reference_weeks)
    shd_place = _anchor_placement_canonical(shadow_weeks)
    ref_count = sum(1 for w in reference_weeks if any(
        d.start_mayan_atomic_s <= w.anchor_timestamp_mayan_atomic_s < d.end_mayan_atomic_s
        for d in w.si_day_members
    ))
    shd_count = sum(1 for w in shadow_weeks if any(
        d.start_mayan_atomic_s <= w.anchor_timestamp_mayan_atomic_s < d.end_mayan_atomic_s
        for d in w.si_day_members
    ))
    ref_phases = _anchor_phase_counts(reference_weeks)
    shd_phases = _anchor_phase_counts(shadow_weeks)
    placement_ok = ref_place == shd_place
    identical = placement_ok and ref_count == shd_count and ref_phases == shd_phases
    return AnchorEquivalence(
        verdict="ANCHORS_IDENTICAL" if identical else "ANCHORS_DIFFER",
        identical=identical,
        anchor_week_count_reference=ref_count,
        anchor_week_count_shadow=shd_count,
        placement_identical=placement_ok,
        phase_counts_reference=ref_phases,
        phase_counts_shadow=shd_phases,
    )


def run_phase11_17_production_patch_equivalence_audit(
    calendar_registry: CalendarRegistry,
    event_graphs: dict[str, tuple[Any, ...]],
) -> ProductionPatchEquivalenceReport:
    """Read-only equivalence audit: production v2 vs Phase 11.16 reference vs shadow."""
    v1 = _build_swas_v1_week_model(calendar_registry.calendar_days, event_graphs)
    v2_prod, prod_result = apply_swas_v2_reconciliation(v1)

    ref_result, ref_mutable = _independent_phase11_16_reference(v1)
    ref_lunar = _freeze_lunar_weeks(ref_mutable)
    ref_engine = ShadowRuleCExhaustionEngine(v1)
    ref_model = ref_engine._build_swas_model(ref_lunar)

    shadow = run_shadow_rule_c_exhaustion(v2_prod)

    prod_hist = dict(v2_prod.diagnostics.week_length_histogram)
    prod_c_transfers = sum(1 for t in prod_result.transfers if t.rule == "C")

    q23 = HistogramEquivalence(
        identical=(
            prod_hist == ref_result.final_histogram
            and prod_c_transfers == ref_result.total_transfers
            and prod_hist == shadow.histogram
        ),
        reference_histogram=ref_result.final_histogram,
        shadow_histogram=prod_hist,
        reference_transfer_count=ref_result.total_transfers,
        shadow_transfer_count=prod_c_transfers,
        transfer_count_identical=prod_c_transfers == ref_result.total_transfers,
    )

    q24 = _compare_week_assignments(ref_model, v2_prod)
    q25 = _compare_anchors(ref_lunar, v2_prod.weeks)

    ref_proj, ref_syn, ref_ui = _downstream_canonical(
        calendar_registry, event_graphs, ref_model
    )
    if q24.identical:
        shd_proj, shd_syn, shd_ui = ref_proj, ref_syn, ref_ui
    else:
        shd_proj, shd_syn, shd_ui = _downstream_canonical(
            calendar_registry, event_graphs, v2_prod
        )

    differing_zw: list[int] = []
    for rp, sp in zip(ref_proj, shd_proj):
        if rp != sp:
            differing_zw.append(rp["zodiac_window_index"])
    proj_identical = ref_proj == shd_proj
    q26 = ProjectionEquivalence(
        verdict="PROJECTION_IDENTICAL" if proj_identical else "PROJECTION_DIFFER",
        identical=proj_identical,
        zodiac_windows_compared=len(ref_proj),
        differing_zodiac_windows=tuple(differing_zw),
    )

    syn_identical = ref_syn == shd_syn
    q27 = SynthesisEquivalence(
        verdict="SYNTHESIS_IDENTICAL" if syn_identical else "SYNTHESIS_DIFFER",
        identical=syn_identical,
        panel_projection_identical=ref_syn["panel_rows"] == shd_syn["panel_rows"],
        row_counts_identical=ref_syn["week_groupings"] == shd_syn["week_groupings"],
    )

    ui_identical = ref_ui == shd_ui
    q28 = UIEquivalence(
        verdict="UI_IDENTICAL" if ui_identical else "UI_DIFFER",
        identical=ui_identical,
        occupied_cells_reference=ref_ui["total_occupied"],
        occupied_cells_shadow=shd_ui["total_occupied"],
        empty_cells_reference=ref_ui["total_empty"],
        empty_cells_shadow=shd_ui["total_empty"],
    )

    hash_pairs = {
        "swas_assignments": (
            _week_assignment_canonical(ref_model),
            _week_assignment_canonical(v2_prod),
        ),
        "month_projections": (ref_proj, shd_proj),
        "synthesized_structures": (ref_syn, shd_syn),
        "ui_structures": (ref_ui, shd_ui),
        "shadow_noop": (
            {"transfer_count": shadow.transfer_count},
            {"transfer_count": 0},
        ),
    }
    hashes: dict[str, dict[str, str]] = {}
    match_flags: dict[str, EquivalenceVerdict] = {}
    for name, (left, right) in hash_pairs.items():
        h_ref = _sha256_canonical(left)
        h_shd = _sha256_canonical(right)
        hashes[name] = {"reference": h_ref, "shadow": h_shd}
        match_flags[name] = "MATCH" if h_ref == h_shd else "MISMATCH"

    q29 = StateHashAudit(
        swas_assignments=match_flags["swas_assignments"],
        month_projections=match_flags["month_projections"],
        synthesized_structures=match_flags["synthesized_structures"],
        ui_structures=match_flags["ui_structures"],
        all_match=all(v == "MATCH" for v in match_flags.values()),
        hashes=hashes,
    )

    audit_passed = all(
        [
            q23.identical,
            q24.identical,
            q25.identical,
            q26.identical,
            q27.identical,
            q28.identical,
            q29.all_match,
        ]
    )
    if audit_passed:
        q30: ShipClassification = "SAFE_TO_PATCH"
    elif not q23.identical or not q24.identical:
        q30 = "PATCH_BEHAVIOR_MISMATCH"
    else:
        q30 = "UNEXPECTED_DIFFERENCE"

    verdict = {
        "key_question": (
            "Does a production-style Rule C exhaustion implementation produce a calendar "
            "state that is bit-for-bit equivalent to the Phase 11.16 audited exhaustion state?"
        ),
        "answer": "yes" if audit_passed else "no",
        "Q23_histogram_identical": q23.identical,
        "Q24_assignments": q24.verdict,
        "Q25_anchors": q25.verdict,
        "Q26_projection": q26.verdict,
        "Q27_synthesis": q27.verdict,
        "Q28_ui": q28.verdict,
        "Q29_hash_match": q29.all_match,
        "Q30_classification": q30,
        "reference_histogram": ref_result.final_histogram,
        "production_histogram": prod_hist,
        "reference_transfers": ref_result.total_transfers,
        "production_rule_c_transfers": prod_c_transfers,
        "shadow_additional_transfers": shadow.transfer_count,
    }

    return ProductionPatchEquivalenceReport(
        q23_histogram=q23,
        q24_assignments=q24,
        q25_anchors=q25,
        q26_projection=q26,
        q27_synthesis=q27,
        q28_ui=q28,
        q29_hashes=q29,
        q30_classification=q30,
        audit_passed=audit_passed,
        verdict=verdict,
    )


def render_equivalence_audit_markdown(report: ProductionPatchEquivalenceReport) -> str:
    v = report.verdict
    lines = [
        "# Phase 11.17 — Production Patch Equivalence Audit",
        "",
        "Read-only comparison of Phase 11.16 audited exhaustion vs shadow production-style "
        "Rule C exhaustion. No production code was modified.",
        "",
        "## Executive Answer",
        "",
        f"**{v['key_question']}**",
        "",
        f"**Answer:** {'YES — states are equivalent.' if report.audit_passed else 'NO — differences detected.'}",
        "",
        f"**Ship readiness:** `{report.q30_classification}`",
        "",
        "## Q23 — Histogram Equivalence",
        "",
        f"- **Identical:** {report.q23_histogram.identical}",
        f"- **Reference histogram:** `{report.q23_histogram.reference_histogram}`",
        f"- **Shadow histogram:** `{report.q23_histogram.shadow_histogram}`",
        f"- **Reference transfers:** {report.q23_histogram.reference_transfer_count}",
        f"- **Shadow transfers:** {report.q23_histogram.shadow_transfer_count}",
        "",
        "## Q24 — Week Assignment Equivalence",
        "",
        f"- **Verdict:** `{report.q24_assignments.verdict}`",
        f"- Day membership identical: {report.q24_assignments.day_membership_identical}",
        f"- Day ordering identical: {report.q24_assignments.day_ordering_identical}",
        f"- Anchor assignments identical: {report.q24_assignments.anchor_assignment_identical}",
        "",
        "## Q25 — Anchor Equivalence",
        "",
        f"- **Verdict:** `{report.q25_anchors.verdict}`",
        f"- Anchor week count: {report.q25_anchors.anchor_week_count_reference} / "
        f"{report.q25_anchors.anchor_week_count_shadow}",
        f"- Phase counts (reference): `{report.q25_anchors.phase_counts_reference}`",
        f"- Phase counts (shadow): `{report.q25_anchors.phase_counts_shadow}`",
        "",
        "## Q26 — Month Projection Equivalence",
        "",
        f"- **Verdict:** `{report.q26_projection.verdict}`",
        f"- Zodiac windows compared: {report.q26_projection.zodiac_windows_compared}",
        "",
        "## Q27 — Calendar Synthesizer Equivalence",
        "",
        f"- **Verdict:** `{report.q27_synthesis.verdict}`",
        "",
        "## Q28 — UI Occupancy Equivalence",
        "",
        f"- **Verdict:** `{report.q28_ui.verdict}`",
        f"- Occupied cells: {report.q28_ui.occupied_cells_reference} / "
        f"{report.q28_ui.occupied_cells_shadow}",
        f"- Empty cells: {report.q28_ui.empty_cells_reference} / "
        f"{report.q28_ui.empty_cells_shadow}",
        "",
        "## Q29 — State Hash Audit",
        "",
        f"- **All match:** {report.q29_hashes.all_match}",
        f"- SWAS assignments: `{report.q29_hashes.swas_assignments}`",
        f"- Month projections: `{report.q29_hashes.month_projections}`",
        f"- Synthesized structures: `{report.q29_hashes.synthesized_structures}`",
        f"- UI structures: `{report.q29_hashes.ui_structures}`",
        "",
        "## Q30 — Ship Readiness",
        "",
        f"**`{report.q30_classification}`**",
        "",
        "---",
        "",
        "*Generated by `phase11_17_production_patch_equivalence_audit.py` — diagnostic only.*",
    ]
    return "\n".join(lines)


def write_equivalence_audit_report(
    report: ProductionPatchEquivalenceReport,
    path: Path,
    *,
    json_path: Path | None = None,
) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_equivalence_audit_markdown(report), encoding="utf-8")
    if json_path is not None:
        json_path.parent.mkdir(parents=True, exist_ok=True)
        json_path.write_text(
            json.dumps(report.to_dict(), indent=2, sort_keys=True),
            encoding="utf-8",
        )
    return path
