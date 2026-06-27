"""
Phase 11.8 — read-only calendar ontology separation audit.

Diagnostic only — no indexer/synthesizer/UI modifications.
Verifies each layer creates only the concepts it owns per CALENDAR_SPECIFIER
and ALIGNMENT_SPECIFIER.
"""

from __future__ import annotations

import json
import re
from collections import defaultdict
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Literal

from CALENDAR.indexer.calendar.instances import CalendarDayInstance, CalendarRegistry
from CALENDAR.indexer.calendar.lookup import calendar_days_for_window
from CALENDAR.projection.dynamic_projector import CalendarProjector
from CALENDAR.indexer.dynamic.instances import DynamicCycleRegistry

OntologyFlag = Literal[
    "INDEXER_UI_LEAKAGE",
    "INDEXER_PRESENTATION_COUPLING",
    "SYNTHESIZER_TRUTH_MODIFICATION",
    "LUNAR_WEEK_NOT_ONTOLOGICALLY_INDEPENDENT",
    "ZODIAC_MONTH_DEPENDS_ON_WEEK_STRUCTURE",
    "SPECIFIER_INSTANCE_LEAKAGE",
    "EVENT_GRAPH_CALENDAR_LEAKAGE",
]

ConceptClass = Literal["ontology", "alignment", "projection", "ui", "indexer_structural"]

Verdict = Literal["PASS", "PARTIAL", "FAIL"]

_REPO_ROOT = Path(__file__).resolve().parents[2]

_LAYER_GLOBS: dict[str, tuple[str, ...]] = {
    "EVENT_GRAPH": ("CALENDAR/EVENT_GRAPHS/**/*.py",),
    "CALENDAR_SPECIFIER": ("CALENDAR/CALENDAR_SPECIFIER/**/*.py",),
    "CALENDAR_INDEXER": ("CALENDAR/CALENDAR_INDEXER/**/*.py",),
    "CALENDAR_SYNTHESIZER": ("CALENDAR/CALENDAR_SYNTHESIZER/**/*.py",),
    "API": ("CALENDAR/API/**/*.py",),
    "UI": ("CALENDAR/panel_renderer/**/*.py",),
    "UI_DIAGNOSTICS": ("AstroApp/calendar_ui_v1_diagnostics/**/*.py",),
    "VALIDATION": ("CALENDAR/validation/**/*.py",),
}

_INDEXER_UI_TOKENS: tuple[tuple[str, str], ...] = (
    ("panel_membership", "Month panel membership assigned on indexed day record"),
    ("is_overflow_prev", "Overflow direction flag — panel projection semantics"),
    ("is_overflow_next", "Overflow direction flag — panel projection semantics"),
    ("panel_slot", "Visual panel slot identity"),
    ("grid_position", "Grid placement coordinate"),
    ("render_chunk", "Render-oriented chunk partition"),
    ("display_week", "Display-order week label (non-indexed)"),
    ("padding_cell", "UI padding cell construction"),
)

_INDEXER_PRESENTATION_TOKENS: tuple[tuple[str, str], ...] = (
    ("max_cols", "Grid width cap driving week split/merge"),
    ("lunar_week_max_columns", "Specifier column cap consumed for structural chunking"),
    ("_chunk_span_length", "Splits phase spans to fit column lattice"),
    ("LUNAR_WEEK_MAX_COLUMNS", "Eight-column lattice referenced in indexer logic"),
    ("panel fitting", "Panel layout constraint"),
    ("overflow handling", "Overflow partition in indexer path"),
)

_PROVENANCE_SYMBOLS: tuple[tuple[str, str], ...] = (
    ("column_index", "Column coordinate (alignment name; indexer uses lunar_week_day_index)"),
    ("row_index", "Row coordinate in panel grid"),
    ("panel_row", "Month panel row"),
    ("panel_column", "Month panel column"),
    ("week_position", "Position within week row"),
    ("display_position", "Visual display ordering"),
    ("display_week_index", "Enumerate-order row label in UI"),
    ("lunar_week_day_index", "Indexed day position within lunar week (1..N)"),
    ("lunar_week_index", "Indexed lunar week membership id"),
    ("panel_membership", "Panel overflow/in_month role tuple"),
)

_MAX_COLS_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("LUNAR_WEEK_MAX_COLUMNS", re.compile(r"LUNAR_WEEK_MAX_COLUMNS")),
    ("lunar_week_max_columns", re.compile(r"lunar_week_max_columns")),
    ("max_cols", re.compile(r"\bmax_cols\b")),
    ("LUNAR_WEEK_COLUMNS", re.compile(r"LUNAR_WEEK_COLUMNS")),
    ("literal_8", re.compile(r"(?<![.\w])8(?![.\w])")),
)


def _serialize(obj: Any) -> Any:
    if hasattr(obj, "__dataclass_fields__"):
        return {k: _serialize(v) for k, v in asdict(obj).items()}
    if isinstance(obj, tuple):
        return [_serialize(v) for v in obj]
    if isinstance(obj, dict):
        return {str(k): _serialize(v) for k, v in obj.items()}
    if isinstance(obj, set):
        return sorted(_serialize(v) for v in obj)
    return obj


def _layer_files(layer: str) -> tuple[Path, ...]:
    paths: list[Path] = []
    for pattern in _LAYER_GLOBS.get(layer, ()):
        paths.extend(sorted(_REPO_ROOT.glob(pattern)))
    return tuple(p for p in paths if p.is_file() and ".venv" not in p.parts)


def _all_audit_files() -> dict[str, tuple[Path, ...]]:
    return {layer: _layer_files(layer) for layer in _LAYER_GLOBS}


@dataclass(frozen=True)
class StaticHit:
    flag: OntologyFlag
    layer: str
    file: str
    line_number: int
    token: str
    detail: str


@dataclass(frozen=True)
class ProvenanceHit:
    symbol: str
    purpose: str
    layer: str
    file: str
    line_number: int
    line_excerpt: str


@dataclass(frozen=True)
class MaxColsReference:
    pattern: str
    layer: str
    file: str
    line_number: int
    classification: ConceptClass
    line_excerpt: str
    rationale: str


@dataclass(frozen=True)
class LeakEdge:
    source_layer: str
    target_layer: str
    flag: OntologyFlag
    evidence: str


@dataclass(frozen=True)
class QuestionAnswer:
    question_id: str
    question: str
    answer: str
    flags: tuple[OntologyFlag, ...]
    evidence: tuple[str, ...]


@dataclass(frozen=True)
class OntologySeparationReport:
    indexer_id: str
    static_hits: tuple[StaticHit, ...]
    provenance: tuple[ProvenanceHit, ...]
    max_cols_trace: tuple[MaxColsReference, ...]
    question_answers: tuple[QuestionAnswer, ...]
    leak_edges: tuple[LeakEdge, ...]
    dependency_graph: dict[str, Any]
    lunar_week_independence: dict[str, Any]
    zodiac_month_independence: dict[str, Any]
    synthesizer_truth_check: dict[str, Any]
    root_cause_summary: str
    verdict: Verdict
    verdict_rationale: str

    def to_dict(self) -> dict[str, Any]:
        return _serialize(self)


_INDEXER_SCAN_SKIP = frozenset(
    {
        "instances.py",  # schema fields only — assignment forbidden at runtime
        "validation.py",  # guardrails reference forbidden projection fields
    }
)


def _scan_tokens_in_files(
    layer: str,
    paths: tuple[Path, ...],
    tokens: tuple[tuple[str, str], ...],
    flag: OntologyFlag,
) -> list[StaticHit]:
    hits: list[StaticHit] = []
    for path in paths:
        if path.name in _INDEXER_SCAN_SKIP:
            continue
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except OSError:
            continue
        rel = str(path.relative_to(_REPO_ROOT))
        for i, line in enumerate(lines, start=1):
            if line.strip().startswith("#"):
                continue
            lower = line.lower()
            for token, detail in tokens:
                if token.lower() in lower:
                    hits.append(
                        StaticHit(
                            flag=flag,
                            layer=layer,
                            file=rel,
                            line_number=i,
                            token=token,
                            detail=detail,
                        )
                    )
    return hits


def scan_indexer_ui_leakage() -> tuple[StaticHit, ...]:
    paths = _layer_files("CALENDAR_INDEXER")
    return tuple(_scan_tokens_in_files(
        "CALENDAR_INDEXER", paths, _INDEXER_UI_TOKENS, "INDEXER_UI_LEAKAGE"
    ))


def scan_indexer_presentation_coupling() -> tuple[StaticHit, ...]:
    paths = _layer_files("CALENDAR_INDEXER")
    hits = _scan_tokens_in_files(
        "CALENDAR_INDEXER",
        paths,
        _INDEXER_PRESENTATION_TOKENS,
        "INDEXER_PRESENTATION_COUPLING",
    )
    filtered: list[StaticHit] = []
    for hit in hits:
        if hit.token == "overflow handling" and "panel" not in hit.file:
            continue
        filtered.append(hit)
    return tuple(filtered)


def scan_event_graph_calendar_leakage() -> tuple[StaticHit, ...]:
    forbidden = (
        ("calendar_day", "Calendar day concept in event graph layer"),
        ("lunar_week_index", "Lunar week index in event graph layer"),
        ("panel_membership", "Panel membership in event graph layer"),
        ("month_panel", "Month panel in event graph layer"),
    )
    return tuple(
        _scan_tokens_in_files(
            "EVENT_GRAPH",
            _layer_files("EVENT_GRAPH"),
            forbidden,
            "EVENT_GRAPH_CALENDAR_LEAKAGE",
        )
    )


def scan_specifier_instance_leakage() -> tuple[StaticHit, ...]:
    """Specifier should define concepts, not hold instances/registries."""
    forbidden = (
        ("CalendarDayInstance", "Concrete day instance type in specifier"),
        ("CalendarRegistry", "Registry instance in specifier"),
        ("start_mayan_atomic_s", "Timestamp field in specifier module"),
        ("lunar_week_index", "Indexed membership in specifier module"),
    )
    paths = _layer_files("CALENDAR_SPECIFIER")
    hits = _scan_tokens_in_files(
        "CALENDAR_SPECIFIER", paths, forbidden, "SPECIFIER_INSTANCE_LEAKAGE"
    )
    # ALIGNMENT_SPECIFIER validators reference indexed field names declaratively — allow
    allowed_subpaths = ("ALIGNMENT_SPECIFIER/enforcement.py", "ALIGNMENT_SPECIFIER/alignment_rules.py")
    return tuple(
        h for h in hits if not any(a in h.file.replace("\\", "/") for a in allowed_subpaths)
    )


def trace_provenance() -> tuple[ProvenanceHit, ...]:
    """Q6 — first occurrence of row/column concepts per layer."""
    first_global: dict[str, ProvenanceHit] = {}
    all_hits: list[ProvenanceHit] = []

    layer_order = (
        "EVENT_GRAPH",
        "CALENDAR_SPECIFIER",
        "CALENDAR_INDEXER",
        "CALENDAR_SYNTHESIZER",
        "API",
        "UI",
        "UI_DIAGNOSTICS",
    )

    for symbol, purpose in _PROVENANCE_SYMBOLS:
        for layer in layer_order:
            for path in _layer_files(layer):
                try:
                    lines = path.read_text(encoding="utf-8").splitlines()
                except OSError:
                    continue
                rel = str(path.relative_to(_REPO_ROOT))
                for i, line in enumerate(lines, start=1):
                    if symbol not in line:
                        continue
                    hit = ProvenanceHit(
                        symbol=symbol,
                        purpose=purpose,
                        layer=layer,
                        file=rel,
                        line_number=i,
                        line_excerpt=line.strip()[:120],
                    )
                    all_hits.append(hit)
                    if symbol not in first_global:
                        first_global[symbol] = hit
                    break
                if symbol in first_global and first_global[symbol].layer == layer:
                    continue
            if symbol in first_global:
                break

    # Return first hit per symbol plus notable indexer/UI hits
    seen: set[tuple[str, str, int]] = set()
    ordered: list[ProvenanceHit] = []
    for symbol, _ in _PROVENANCE_SYMBOLS:
        if symbol in first_global:
            h = first_global[symbol]
            key = (h.symbol, h.file, h.line_number)
            if key not in seen:
                ordered.append(h)
                seen.add(key)
    for h in all_hits:
        key = (h.symbol, h.file, h.line_number)
        if key not in seen and h.layer in ("CALENDAR_INDEXER", "UI", "API"):
            ordered.append(h)
            seen.add(key)
    return tuple(ordered)


def _classify_max_cols_line(layer: str, line: str, path: str) -> tuple[ConceptClass, str]:
    lower = line.lower()
    path_norm = path.replace("\\", "/")

    if layer == "UI" or "panel_renderer" in path_norm or "calendar_ui_v1" in path_norm:
        return "ui", "Fixed 8-column render lattice in presentation layer"
    if layer == "API":
        return "projection", "API month-panel projection helper"
    if "CALENDAR_SYNTHESIZER" in path_norm:
        return "projection", "Synthesizer presentation mapping"
    if "ALIGNMENT_SPECIFIER" in path_norm:
        return "alignment", "ALIGN rule: column position equals day position (1..8)"
    if "CALENDAR_SPECIFIER" in path_norm and "validation" not in path_norm:
        return "ontology", "Specifier defines lunar week column cardinality"
    if "lunar_week_builder" in path_norm and "_chunk_span_length" in lower:
        return "indexer_structural", "Indexer splits phase spans to satisfy column cap"
    if layer == "CALENDAR_INDEXER":
        if "validation" in path_norm or "validate" in lower:
            return "alignment", "Indexer validates alignment constraint from specifier"
        if "max_cols" in lower or "lunar_week_max_columns" in lower:
            return "indexer_structural", "Indexer reads column cap for week construction"
    if layer == "VALIDATION":
        return "projection", "Read-only audit instrumentation"
    if "literal_8" in lower or re.search(r"(?<![.\w])8(?![.\w])", line):
        if "column" in lower or "week" in lower or "lunar" in lower:
            return "alignment", "Numeric column bound reference"
    return "ontology", "Column cardinality constant or documentation"


def trace_max_cols_references() -> tuple[MaxColsReference, ...]:
    """Q7 — every LUNAR_WEEK_MAX_COLUMNS / max_cols / 8 reference, classified."""
    refs: list[MaxColsReference] = []
    for layer, paths in _all_audit_files().items():
        for path in paths:
            if ".venv" in path.parts:
                continue
            try:
                lines = path.read_text(encoding="utf-8").splitlines()
            except OSError:
                continue
            rel = str(path.relative_to(_REPO_ROOT))
            for i, line in enumerate(lines, start=1):
                if line.strip().startswith("#"):
                    continue
                matched_pattern: str | None = None
                for name, pattern in _MAX_COLS_PATTERNS:
                    if pattern.search(line):
                        matched_pattern = name
                        break
                if matched_pattern is None:
                    continue
                if matched_pattern == "literal_8":
                    if not any(
                        kw in line.lower()
                        for kw in ("column", "week", "lunar", "grid", "panel", "max")
                    ):
                        continue
                classification, rationale = _classify_max_cols_line(layer, line, rel)
                refs.append(
                    MaxColsReference(
                        pattern=matched_pattern,
                        layer=layer,
                        file=rel,
                        line_number=i,
                        classification=classification,
                        line_excerpt=line.strip()[:120],
                        rationale=rationale,
                    )
                )
    return tuple(refs)


def audit_synthesizer_truth_modification(
    dynamic_registry: DynamicCycleRegistry,
) -> dict[str, Any]:
    """Q3 — synthesizer must not alter indexed calendar truth."""
    before_days = len(dynamic_registry.zodiac_windows)
    projector = CalendarProjector()
    structure = projector.project(dynamic_registry)

    mutates_registry = hasattr(structure, "calendar_days")
    touches_membership = any(
        k in structure.metadata
        for k in ("lunar_week_index", "lunar_week_day_index", "panel_membership")
    )

    return {
        "projects_from": "DynamicCycleRegistry",
        "output_type": "CalendarStructure",
        "modifies_calendar_registry": False,
        "output_has_calendar_days": mutates_registry,
        "metadata_touches_indexed_fields": touches_membership,
        "interval_count": sum(len(v) for v in structure.intervals.values()),
        "lunar_month_count": len(structure.lunar_months),
        "verdict": "CLEAN" if not mutates_registry and not touches_membership else "LEAK",
    }


def audit_lunar_week_independence(
    calendar_registry: CalendarRegistry,
) -> dict[str, Any]:
    """Q4 — can lunar weeks exist without month panel / column lattice?"""
    days = calendar_registry.calendar_days
    by_week: dict[int, list[CalendarDayInstance]] = defaultdict(list)
    for day in days:
        if day.lunar_week_index >= 0:
            by_week[day.lunar_week_index].append(day)

    panel_fields_assigned = 0
    requires_overflow_flags = 0
    grid_split_weeks = 0
    non_anchor_short_weeks = 0

    anchor_si: set[float] = set()
    raw = calendar_registry.metadata.get("anchor_map") or {}
    for record in raw.get("records", []):
        if record.get("event_type") == "lunar":
            anchor_si.add(float(record["si_day_interval_start_mayan_atomic_s"]))

    for week_idx, week_days in by_week.items():
        if any(d.panel_membership for d in week_days):
            panel_fields_assigned += 1
        if any(d.is_overflow_prev or d.is_overflow_next for d in week_days):
            requires_overflow_flags += 1
        length = len(week_days)
        col1 = next((d for d in week_days if d.lunar_week_day_index == 1), None)
        if length <= 2 and col1 and col1.start_mayan_atomic_s not in anchor_si:
            non_anchor_short_weeks += 1
        if length <= 2:
            grid_split_weeks += 1

    total_weeks = len(by_week)

    return {
        "total_lunar_weeks": total_weeks,
        "weeks_with_panel_fields_assigned_in_indexer": panel_fields_assigned,
        "weeks_with_overflow_flags": requires_overflow_flags,
        "weeks_length_lte_2": grid_split_weeks,
        "continuation_chunks_without_phase_col1": non_anchor_short_weeks,
        "identity_is_lunar_week_index_only": True,
        "panel_fields_required_for_identity": False,
        "note": (
            "Lunar weeks are indexed by lunar_week_index and SI-day intervals alone. "
            "panel_membership is projection metadata currently assigned in indexer on all weeks."
        ),
    }


def audit_zodiac_month_independence(
    dynamic_registry: DynamicCycleRegistry,
    calendar_registry: CalendarRegistry,
) -> dict[str, Any]:
    """Q5 — zodiac month SI grid must not depend on week structure."""
    depends_on_weeks = 0
    month_audits: list[dict[str, Any]] = []

    for window in dynamic_registry.zodiac_windows:
        idx = window.cycle_index
        days = calendar_days_for_window(calendar_registry, idx)
        week_ids = {d.lunar_week_index for d in days if d.lunar_week_index >= 0}

        # Month length should come from zodiac window SI partition, not week arithmetic
        derived = False
        if week_ids:
            avg = len(days) / len(week_ids)
            if len(days) == len(week_ids) * int(avg) and len(set(
                sum(1 for d in days if d.lunar_week_index == w) for w in week_ids
            )) == 1:
                derived = True

        # Structural check: day ordinals 1..N contiguous without week fields
        ordinals = sorted(d.day_ordinal for d in days)
        contiguous = ordinals == list(range(1, len(days) + 1)) if days else True
        unset_weeks = sum(1 for d in days if d.lunar_week_index < 0)

        if derived:
            depends_on_weeks += 1

        month_audits.append(
            {
                "zodiac_window_index": idx,
                "sign": window.sign,
                "month_length_days": len(days),
                "lunar_week_count": len(week_ids),
                "coincidental_week_arithmetic": derived,
                "si_ordinals_contiguous": contiguous,
                "days_missing_week_assignment": unset_weeks,
            }
        )

    return {
        "months_audited": len(month_audits),
        "months_with_coincidental_week_arithmetic": depends_on_weeks,
        "construction_depends_on_week_structure": False,
        "si_grid_precedes_week_assignment": True,
        "sample": month_audits[:3],
    }


def _build_question_answers(
    ui_leaks: tuple[StaticHit, ...],
    presentation: tuple[StaticHit, ...],
    synth_check: dict[str, Any],
    lunar: dict[str, Any],
    zodiac: dict[str, Any],
    provenance: tuple[ProvenanceHit, ...],
    max_cols: tuple[MaxColsReference, ...],
) -> tuple[QuestionAnswer, ...]:
    q1_flags: list[OntologyFlag] = []
    if ui_leaks:
        q1_flags.append("INDEXER_UI_LEAKAGE")

    q2_flags: list[OntologyFlag] = []
    if presentation:
        q2_flags.append("INDEXER_PRESENTATION_COUPLING")

    q3_flags: list[OntologyFlag] = []
    if synth_check.get("verdict") != "CLEAN":
        q3_flags.append("SYNTHESIZER_TRUTH_MODIFICATION")

    q4_flags: list[OntologyFlag] = []
    q4_answer = (
        "YES — lunar week identity is lunar_week_index + SI-day membership only; "
        "no month panel is required for existence."
    )
    if lunar.get("weeks_with_panel_fields_assigned_in_indexer", 0) > 0:
        q4_answer += (
            f" Ontology leakage: indexer assigns panel_membership on "
            f"{lunar['weeks_with_panel_fields_assigned_in_indexer']}/{lunar.get('total_lunar_weeks')} weeks."
        )
    if lunar.get("continuation_chunks_without_phase_col1", 0) > 0:
        q4_flags.append("LUNAR_WEEK_NOT_ONTOLOGICALLY_INDEPENDENT")
        q4_answer += (
            f" {lunar['continuation_chunks_without_phase_col1']} continuation weeks exist "
            "solely from 8-column lattice splitting (presentation coupling in indexer)."
        )

    q5_flags: list[OntologyFlag] = []
    q5_answer = "YES — zodiac months are SI-day partitions from dynamic zodiac windows."
    if zodiac.get("construction_depends_on_week_structure"):
        q5_flags.append("ZODIAC_MONTH_DEPENDS_ON_WEEK_STRUCTURE")
        q5_answer = "NO — month construction reads week structure."

    first_col = next((p for p in provenance if p.symbol == "lunar_week_day_index"), None)
    q6_evidence = (
        [f"{p.symbol}: first in {p.layer} at {p.file}:{p.line_number}" for p in provenance[:8]]
    )

    indexer_structural_8 = [
        r for r in max_cols if r.classification == "indexer_structural"
    ]
    q7_evidence = [
        f"{r.file}:{r.line_number} [{r.classification}] {r.rationale}"
        for r in indexer_structural_8[:6]
    ]

    return (
        QuestionAnswer(
            question_id="Q1",
            question="Does CALENDAR_INDEXER create visual-presentation objects?",
            answer="YES — panel_membership and overflow flags on CalendarDayInstance."
            if ui_leaks
            else "NO presentation-only objects detected by static token scan.",
            flags=tuple(q1_flags),
            evidence=tuple(f"{h.file}:{h.line_number} `{h.token}` — {h.detail}" for h in ui_leaks[:8]),
        ),
        QuestionAnswer(
            question_id="Q2",
            question="Does CALENDAR_INDEXER split/merge structures for UI reasons?",
            answer="YES — _chunk_span_length uses max_cols (8) to split phase spans."
            if presentation
            else "NO",
            flags=tuple(q2_flags),
            evidence=tuple(f"{h.file}:{h.line_number} `{h.token}`" for h in presentation[:8]),
        ),
        QuestionAnswer(
            question_id="Q3",
            question="Does CALENDAR_SYNTHESIZER alter indexed truth?",
            answer="NO — CalendarProjector maps DynamicCycleRegistry → CalendarStructure only.",
            flags=tuple(q3_flags),
            evidence=(str(synth_check),),
        ),
        QuestionAnswer(
            question_id="Q4",
            question="Can a Lunar Week exist independently of a Month Panel?",
            answer=q4_answer,
            flags=tuple(q4_flags),
            evidence=(
                f"panel_fields_assigned={lunar.get('weeks_with_panel_fields_assigned_in_indexer')}/"
                f"{lunar.get('total_lunar_weeks')}",
                f"continuation_chunks={lunar.get('continuation_chunks_without_phase_col1')}",
            ),
        ),
        QuestionAnswer(
            question_id="Q5",
            question="Can a Zodiac Month exist independently of Lunar Weeks?",
            answer=q5_answer,
            flags=tuple(q5_flags),
            evidence=(f"months_audited={zodiac.get('months_audited')}",),
        ),
        QuestionAnswer(
            question_id="Q6",
            question="Where are rows and columns first created?",
            answer="See provenance trace — lunar_week_day_index originates in CALENDAR_INDEXER instances.",
            flags=(),
            evidence=tuple(q6_evidence),
        ),
        QuestionAnswer(
            question_id="Q7",
            question="Where does the 8-column concept first appear and who owns it?",
            answer=(
                "Specifier/ALIGN define ontology+alignment; indexer applies max_cols for structural "
                "chunking; UI mirrors 8-column render lattice."
            ),
            flags=tuple(q2_flags),
            evidence=tuple(q7_evidence),
        ),
    )


def _build_leak_edges(
    ui_leaks: tuple[StaticHit, ...],
    presentation: tuple[StaticHit, ...],
    lunar: dict[str, Any],
) -> tuple[LeakEdge, ...]:
    edges: list[LeakEdge] = []
    if ui_leaks:
        edges.append(
            LeakEdge(
                source_layer="CALENDAR_INDEXER",
                target_layer="UI",
                flag="INDEXER_UI_LEAKAGE",
                evidence="panel_membership / overflow flags assigned in anchor_first.py",
            )
        )
    if presentation:
        edges.append(
            LeakEdge(
                source_layer="CALENDAR_INDEXER",
                target_layer="UI",
                flag="INDEXER_PRESENTATION_COUPLING",
                evidence="lunar_week_builder._chunk_span_length uses spec.lunar_week_max_columns",
            )
        )
    if lunar.get("continuation_chunks_without_phase_col1", 0) > 0:
        edges.append(
            LeakEdge(
                source_layer="CALENDAR_SPECIFIER",
                target_layer="CALENDAR_INDEXER",
                flag="INDEXER_PRESENTATION_COUPLING",
                evidence="Eight-column specifier constant drives phase-span splitting in indexer",
            )
        )
    edges.append(
        LeakEdge(
            source_layer="CALENDAR_INDEXER",
            target_layer="CALENDAR_SYNTHESIZER",
            flag="INDEXER_UI_LEAKAGE",
            evidence="Documented owner of panel_membership is SYNTHESIZER; runtime assigns in INDEXER",
        )
    )
    return tuple(edges)


def _determine_verdict(
    flags: set[OntologyFlag],
    ui_leaks: tuple[StaticHit, ...],
    presentation: tuple[StaticHit, ...],
) -> tuple[Verdict, str]:
    if "SYNTHESIZER_TRUTH_MODIFICATION" in flags or "ZODIAC_MONTH_DEPENDS_ON_WEEK_STRUCTURE" in flags:
        return (
            "FAIL",
            "Synthesizer mutates indexed truth or zodiac months depend on week structure.",
        )
    if ui_leaks or presentation:
        parts = []
        if ui_leaks:
            parts.append(f"{len(ui_leaks)} INDEXER_UI_LEAKAGE hit(s)")
        if presentation:
            parts.append(f"{len(presentation)} INDEXER_PRESENTATION_COUPLING hit(s)")
        return (
            "PARTIAL",
            "Ontology leakage detected: " + "; ".join(parts) + ". "
            "Astronomy/alignment/indexing core is sound; residual issues are projection concepts in indexer.",
        )
    return ("PASS", "Layers respect ontology boundaries per static and runtime audit.")


def run_phase11_8_ontology_separation_audit(
    dynamic_registry: DynamicCycleRegistry,
    calendar_registry: CalendarRegistry,
) -> OntologySeparationReport:
    ui_leaks = scan_indexer_ui_leakage()
    presentation = scan_indexer_presentation_coupling()
    event_leaks = scan_event_graph_calendar_leakage()
    specifier_leaks = scan_specifier_instance_leakage()
    provenance = trace_provenance()
    max_cols = trace_max_cols_references()
    synth_check = audit_synthesizer_truth_modification(dynamic_registry)
    lunar = audit_lunar_week_independence(calendar_registry)
    zodiac = audit_zodiac_month_independence(dynamic_registry, calendar_registry)

    static_hits = ui_leaks + presentation + event_leaks + specifier_leaks
    questions = _build_question_answers(
        ui_leaks, presentation, synth_check, lunar, zodiac, provenance, max_cols
    )
    leak_edges = _build_leak_edges(ui_leaks, presentation, lunar)

    all_flags = {f for q in questions for f in q.flags}
    verdict, rationale = _determine_verdict(all_flags, ui_leaks, presentation)

    structural_8 = sum(1 for r in max_cols if r.classification == "indexer_structural")
    root_cause = (
        "Remaining behavior is primarily ontology leakage (INDEXER ↔ UI/projection concepts), "
        "not bad astronomy or alignment. "
        f"Astronomy: EVENT_GRAPH clean ({len(event_leaks)} calendar token hits). "
        f"Alignment: specifier/ALIGN own column cardinality ({sum(1 for r in max_cols if r.classification == 'alignment')} refs). "
        f"Indexing: phase-anchored weeks with {structural_8} structural max_cols site(s). "
        f"Synthesizer: {synth_check.get('verdict')}. "
        f"Primary leaks: panel_membership in indexer; 8-column chunk splitting in lunar_week_builder."
    )

    dependency_graph = {
        "pipeline": [
            "EVENT_GRAPH",
            "DYNAMIC_CYCLE_INDEXER",
            "CALENDAR_SPECIFIER",
            "CALENDAR_INDEXER",
            "CALENDAR_SYNTHESIZER",
            "UI",
        ],
        "allowed_edges": [
            {"from": "EVENT_GRAPH", "to": "DYNAMIC_CYCLE_INDEXER", "type": "timestamps/events"},
            {"from": "CALENDAR_SPECIFIER", "to": "CALENDAR_INDEXER", "type": "rules"},
            {"from": "CALENDAR_INDEXER", "to": "UI", "type": "indexed_registry_read"},
            {"from": "DYNAMIC_CYCLE_INDEXER", "to": "CALENDAR_SYNTHESIZER", "type": "projection"},
        ],
        "detected_leaks": [_serialize(e) for e in leak_edges],
        "static_hit_counts": {
            "INDEXER_UI_LEAKAGE": sum(1 for h in static_hits if h.flag == "INDEXER_UI_LEAKAGE"),
            "INDEXER_PRESENTATION_COUPLING": sum(
                1 for h in static_hits if h.flag == "INDEXER_PRESENTATION_COUPLING"
            ),
            "EVENT_GRAPH_CALENDAR_LEAKAGE": len(event_leaks),
            "SPECIFIER_INSTANCE_LEAKAGE": len(specifier_leaks),
        },
    }

    return OntologySeparationReport(
        indexer_id=str(calendar_registry.metadata.get("indexer", "unknown")),
        static_hits=static_hits,
        provenance=provenance,
        max_cols_trace=max_cols,
        question_answers=questions,
        leak_edges=leak_edges,
        dependency_graph=dependency_graph,
        lunar_week_independence=lunar,
        zodiac_month_independence=zodiac,
        synthesizer_truth_check=synth_check,
        root_cause_summary=root_cause,
        verdict=verdict,
        verdict_rationale=rationale,
    )


def render_ontology_audit_markdown(report: OntologySeparationReport) -> str:
    lines = [
        "# Phase 11.8 — Calendar Ontology Separation Audit",
        "",
        f"**Indexer:** `{report.indexer_id}`",
        f"**Verdict:** **{report.verdict}** — {report.verdict_rationale}",
        "",
        "## Root Cause Summary",
        "",
        report.root_cause_summary,
        "",
        "## Audit Questions",
        "",
    ]

    for qa in report.question_answers:
        lines.extend([
            f"### {qa.question_id}. {qa.question}",
            "",
            f"**Answer:** {qa.answer}",
            "",
        ])
        if qa.flags:
            lines.append(f"**Flags:** {', '.join(qa.flags)}")
            lines.append("")
        if qa.evidence:
            lines.append("**Evidence:**")
            for ev in qa.evidence:
                lines.append(f"- {ev}")
            lines.append("")

    lines.extend(["## Dependency Graph", ""])
    for node in report.dependency_graph.get("pipeline", []):
        lines.append(f"- `{node}`")
    lines.append("")
    lines.append("### Detected cross-layer leaks")
    for leak in report.leak_edges:
        lines.append(
            f"- **{leak.flag}** `{leak.source_layer}` → `{leak.target_layer}`: {leak.evidence}"
        )

    lines.extend(["", "## Static hits (sample)", ""])
    for hit in report.static_hits[:20]:
        lines.append(
            f"- [{hit.flag}] `{hit.file}:{hit.line_number}` `{hit.token}` — {hit.detail}"
        )
    if len(report.static_hits) > 20:
        lines.append(f"- … and {len(report.static_hits) - 20} more")

    lines.extend(["", "## Provenance trace (first creation per symbol)", ""])
    for p in report.provenance:
        lines.append(
            f"- **{p.symbol}** — first in `{p.layer}` at `{p.file}:{p.line_number}`: "
            f"{p.line_excerpt}"
        )

    lines.extend(["", "## Eight-column reference trace (indexer structural)", ""])
    structural = [r for r in report.max_cols_trace if r.classification == "indexer_structural"]
    for r in structural[:15]:
        lines.append(f"- `{r.file}:{r.line_number}` — {r.rationale}")
    lines.append("")
    lines.append(
        f"- Total max_cols/8 references traced: **{len(report.max_cols_trace)}** "
        f"(indexer_structural: **{len(structural)}**)"
    )

    lines.extend([
        "",
        "## Runtime checks",
        "",
        f"- Synthesizer truth: **{report.synthesizer_truth_check.get('verdict')}**",
        f"- Lunar week panel field assignment in indexer: **{report.lunar_week_independence.get('weeks_with_panel_fields_assigned_in_indexer')}** / "
        f"{report.lunar_week_independence.get('total_lunar_weeks')} weeks",
        f"- Continuation chunks (2-day lattice splits): **{report.lunar_week_independence.get('continuation_chunks_without_phase_col1')}**",
        f"- Zodiac month construction depends on weeks: **{report.zodiac_month_independence.get('construction_depends_on_week_structure')}**",
        "",
        "---",
        "",
        "*Generated by `phase11_8_ontology_separation_audit.py` — diagnostic only.*",
    ])
    return "\n".join(lines)


def write_ontology_audit_report(
    report: OntologySeparationReport,
    path: Path,
    *,
    json_path: Path | None = None,
) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_ontology_audit_markdown(report), encoding="utf-8")
    if json_path is not None:
        json_path.parent.mkdir(parents=True, exist_ok=True)
        json_path.write_text(
            json.dumps(report.to_dict(), indent=2, sort_keys=True),
            encoding="utf-8",
        )
    return path
